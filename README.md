# M365 HLD Agent Platform **v2**

Corporate HLD Knowledge platform with:

- **Microsoft 365 Copilot Studio Agent** as the intelligence layer
- **Local hybrid document registry** (section-aware chunks + BM25 + metadata filters)
- Modern chat UI
- Vector-DB style data model (ready for future dense embeddings)

**Only configuration required:** `M365_DIRECT_LINE_SECRET`

---

## What’s New in v2

| Area | Improvement |
|------|-------------|
| Chunking | Section-aware (`##` / headings) |
| Text extraction | PDF, DOCX, MD, TXT on upload |
| Local search | BM25 hybrid + metadata filters (`/api/search`) |
| Chat | Local hits injected as context to the M365 agent |
| Schema | Richer document + chunk model, embedding column reserved |
| Frontend | Shows local hybrid hits + latency |
| Robustness | Better Direct Line client, reindex endpoint |

---

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

cp .env.example .env
# Set M365_DIRECT_LINE_SECRET=your-secret

python run.py
```

Open http://localhost:8000

---

## API

| Endpoint | Description |
|----------|-------------|
| `POST /api/chat` | Ask the M365 agent (optionally with local context) |
| `GET  /api/search?q=` | Local BM25 hybrid search |
| `GET  /api/documents` | Document registry |
| `POST /api/documents/upload` | Upload + index HLD |
| `POST /api/documents/reindex` | Rebuild BM25 |
| `GET  /api/stats` | Counts + facets |
| `GET  /api/health` | Health + agent status |

---

## Design Summary

- All semantic reasoning stays with your **M365 Copilot Agent** (SharePoint-grounded).
- Local registry gives inventory, filtering, and hybrid keyword context.
- Chunk table is ready to store dense embeddings later (Azure OpenAI / local models) without schema change.
- Direct Line secret never leaves the backend.

See `/docs` for architecture, estimation, and setup details.