# Changelog – v2

## Added
- Section-aware chunker
- PDF / DOCX / MD / TXT text extraction on upload
- BM25 local hybrid search (`/api/search`)
- Local hits injected into M365 agent prompt
- `local_hits` returned in chat response
- `embedding` + `embedding_norm` columns reserved on chunks
- `/api/documents/reindex` endpoint
- Richer stats (versions facet)

## Improved
- More robust Direct Line client (timeouts, retries)
- Frontend shows local hybrid hits and latency
- Cleaner metadata extraction from filenames
- Better error messages when agent is not configured

## Unchanged
- Single required config: `M365_DIRECT_LINE_SECRET`
- Generic support for any Copilot Studio agent with Direct Line