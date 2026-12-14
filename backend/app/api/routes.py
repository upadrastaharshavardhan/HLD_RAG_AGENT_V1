import shutil
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from backend.app.db.database import get_db
from backend.app.core.config import settings
from backend.app.models.schemas import (
    ChatRequest, ChatResponse, DocumentOut, DocumentListResponse,
    HealthResponse, StatsResponse, LocalSearchResponse, ChunkHit,
)
from backend.app.models.document import Document, DocumentChunk, QueryLog
from backend.app.services.chat_service import handle_chat
from backend.app.services.document_service import (
    register_document, list_documents, get_document_by_doc_id,
    get_stats, hybrid_search, rebuild_bm25,
)
from backend.app.services.m365_agent import get_agent_client

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health(db: AsyncSession = Depends(get_db)):
    agent = get_agent_client()
    docs = (await db.execute(select(func.count(Document.id)))).scalar() or 0
    chunks = (await db.execute(select(func.count(DocumentChunk.id)))).scalar() or 0
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        agent_configured=agent.is_configured,
        documents_count=docs,
        chunks_count=chunks,
        database="connected",
    )


@router.get("/stats", response_model=StatsResponse)
async def stats(db: AsyncSession = Depends(get_db)):
    s = await get_stats(db)
    queries = (await db.execute(select(func.count(QueryLog.id)))).scalar() or 0
    return StatsResponse(
        documents=s["documents"],
        chunks=s["chunks"],
        queries=queries,
        systems=s["systems"],
        components=s["components"],
        versions=s["versions"],
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    return await handle_chat(db, req)


@router.get("/search", response_model=LocalSearchResponse)
async def local_search(
    q: str = Query(..., min_length=2),
    top_k: int = Query(8, ge=1, le=30),
    system: Optional[str] = None,
    component: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    hits = await hybrid_search(db, q, top_k=top_k, system=system, component=component)
    return LocalSearchResponse(
        query=q,
        total_hits=len(hits),
        hits=[ChunkHit(**h) for h in hits],
    )


@router.get("/documents", response_model=DocumentListResponse)
async def get_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    system: Optional[str] = None,
    component: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    items, total = await list_documents(
        db, skip=skip, limit=limit, system=system, component=component, search=search
    )
    return DocumentListResponse(total=total, items=[DocumentOut.model_validate(i) for i in items])


@router.get("/documents/{doc_id}", response_model=DocumentOut)
async def get_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    doc = await get_document_by_doc_id(db, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return DocumentOut.model_validate(doc)


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    version: Optional[str] = None,
    system: Optional[str] = None,
    component: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    dest = settings.documents_dir / file.filename
    with open(dest, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    doc = await register_document(
        db,
        filename=file.filename,
        file_path=dest,
        title=title,
        version=version,
        system=system,
        component=component,
    )
    return {
        "message": "Document registered and indexed",
        "doc_id": doc.doc_id,
        "filename": doc.filename,
        "version": doc.version,
        "system": doc.system,
        "component": doc.component,
        "chunk_count": doc.chunk_count,
    }


@router.post("/documents/reindex")
async def reindex(db: AsyncSession = Depends(get_db)):
    await rebuild_bm25(db)
    return {"message": "BM25 index rebuilt"}


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    doc = await get_document_by_doc_id(db, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    try:
        p = Path(doc.file_path)
        if p.exists():
            p.unlink()
    except Exception:
        pass
    await db.delete(doc)
    await db.commit()
    await rebuild_bm25(db)
    return {"message": "Deleted", "doc_id": doc_id}


@router.get("/")
async def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "note": "Set M365_DIRECT_LINE_SECRET in .env",
    }