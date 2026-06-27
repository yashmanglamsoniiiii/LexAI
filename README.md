# LexAI — Legal Knowledge RAG System

> *Ask Indian law anything. Get cited answers in seconds.*

---

## What is LexAI?

Most people can't afford a lawyer for every legal question. LexAI bridges that gap — a production-grade AI system that lets anyone query Indian law in plain English and receive accurate, clause-level answers grounded in real legal text.

Ask *"Can my landlord evict me without notice?"* and LexAI retrieves the relevant section of the Transfer of Property Act, synthesizes a clear answer, and cites the exact source — no hallucinations, no guessing.

---

## Features

- **Natural Language Legal Queries** — Ask questions the way you'd ask a lawyer
- **Hybrid Retrieval** — BM25 keyword search + FAISS semantic search combined for maximum recall
- **Cross-Encoder Reranking** — Results reranked for relevance before answer generation
- **Source Citations** — Every answer traces back to a real legal clause or section
- **JWT Authentication** — Secure multi-user access with access + refresh tokens
- **Admin Dashboard** — User management, audit logs, and system statistics
- **Query History & Bookmarks** — Save and revisit important legal queries
- **Docker Deployment** — Containerized with Nginx reverse proxy, PostgreSQL, and Redis
- **Responsive Dark UI** — Works across desktop and mobile

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Backend | FastAPI + Python 3.11 | Async, auto-docs, production-ready |
| Embeddings | BAAI/bge-small-en-v1.5 | 384-dim, fast, no GPU needed |
| Vector Store | FAISS | Blazing nearest-neighbor search |
| Keyword Search | BM25 | Exact match for legal citations |
| Reranking | Cross-Encoder | Improves relevance over raw retrieval |
| Database | PostgreSQL 14+ | Persistent users, documents, query history |
| Caching | Redis | Session management, query caching |
| Auth | JWT (access + refresh) | Secure stateless authentication |
| Deployment | Docker Compose + Nginx | Production containerization |
| Frontend | HTML + CSS + JavaScript | Lightweight, no framework overhead |

---

## How It Works

```
User Query (natural language)
        │
        ▼
  Embed Query
  (BAAI/bge-small-en-v1.5)
        │
        ▼
┌───────────────────────┐
│   Hybrid Retrieval    │
│  BM25 + FAISS Search  │
│  Top-K chunks fetched │
└───────────────────────┘
        │
        ▼
  Cross-Encoder Reranking
  (score + rerank results)
        │
        ▼
  LLM Answer Synthesis
  (grounded in retrieved chunks)
        │
        ▼
  Cited Answer → User
```

### Pipeline Breakdown

**1. Document Ingestion**
Legal PDFs and text files are loaded, cleaned, and split into overlapping chunks (512 chars, 128 char overlap) preserving clause boundaries.

**2. Embedding**
Each chunk is embedded using `BAAI/bge-small-en-v1.5` — a lightweight but powerful model that captures semantic meaning without requiring GPU infrastructure.

**3. Hybrid Retrieval**
Queries are matched against the corpus using both BM25 (for exact legal citations like *"Section 302"* or *"Article 21"*) and FAISS semantic search (for conceptual queries like *"can police arrest without warrant?"*). The two scores are combined for better coverage.

**4. Reranking**
A cross-encoder model rescores the retrieved chunks, filtering noise and surfacing the most relevant legal context.

**5. Answer Synthesis**
The LLM receives the query + retrieved chunks with strict grounding instructions — it reads and summarizes the legal text, never inventing information. Every answer includes the source section.

---

## Supported Legal Corpora

- Indian Constitution — Full text with articles and schedules
- IPC / CrPC — Indian Penal Code and Criminal Procedure Code
- CUAD Dataset — 13K+ contract clauses (via HuggingFace)
- ContractNLI — Contract clause entailment dataset
- IndianKanoon — Indian legal case corpus
- Custom PDFs / TXTs — Upload your own legal documents

---

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- PostgreSQL 14+ (or use Docker)

### Option 1 — Local Development

```bash
# Clone the repo
git clone https://github.com/yashmanglamsoniiiii/LexAI.git
cd LexAI

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your DATABASE_URL and SECRET_KEY

# Initialize database
cd ..
python scripts/init_db.py --seed

# Start backend
cd backend
uvicorn app:app --reload --host 0.0.0.0 --port 8000

# Frontend (separate terminal)
cd frontend
python -m http.server 8080
```

API docs available at `http://localhost:8000/docs`

### Option 2 — Docker (Recommended)

```bash
cp docker/.env.example .env
# Configure your environment variables

cd docker
docker-compose up -d

# Initialize database
docker-compose exec backend python scripts/init_db.py --seed
```

| Service | URL |
|---|---|
| Frontend | http://localhost:80 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

### Ingest Legal Documents

Place PDF, TXT, or MD files in `backend/data/` then run:

```bash
cd backend
python rag_pipeline.py
```

---

## API Reference

### Authentication

```bash
# Register
POST /auth/register
{ "username": "johndoe", "email": "john@example.com", "password": "SecurePass@123" }

# Login
POST /auth/login
{ "email": "john@example.com", "password": "SecurePass@123" }
# Returns: access_token, refresh_token
```

### Query

```bash
# Ask a legal question
POST /queries
Authorization: Bearer <access_token>
{ "query": "What are fundamental rights?", "top_k": 3 }

# Query history
GET /queries/history

# Bookmark a query
POST /queries/{query_id}/bookmark
```

### Documents

```bash
GET    /documents              # List documents
POST   /documents              # Upload document (form-data)
GET    /documents/{doc_id}     # Document details
DELETE /documents/{doc_id}     # Delete document
```

### Admin

```bash
GET /admin/stats        # System statistics
GET /admin/users        # All users
GET /admin/audit-logs   # Audit trail
```

---

## Project Structure

```
LexAI/
├── backend/
│   ├── api/            # Route handlers (auth, queries, documents, admin)
│   ├── db/             # Models, schemas, database connection
│   ├── rag/            # RAG pipeline (retriever, reranker, embeddings)
│   ├── utils/          # Logger, validators, config
│   ├── app.py          # FastAPI application entry point
│   ├── rag_pipeline.py # Document ingestion pipeline
│   └── requirements.txt
├── frontend/
│   ├── index.html      # Main UI (Ask Law, Upload, Datasets tabs)
│   ├── pages/          # Login, Register pages
│   ├── app.js          # Application logic
│   ├── api.js          # API client with auth
│   └── style.css       # Dark theme styling
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── nginx.conf
├── scripts/
│   ├── init_db.py      # Database initialization + seeding
│   └── test_rag.py     # RAG pipeline testing
├── tests/              # Unit and integration tests
└── docs/               # Architecture, API, deployment guides
```

---

## Configuration

Key environment variables in `backend/.env`:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/legal_rag_db

# Auth
SECRET_KEY=your-32-character-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# RAG
EMBED_MODEL=BAAI/bge-small-en-v1.5
LLM_BACKEND=ollama        # ollama | openai | none

# Upload
MAX_UPLOAD_SIZE_MB=50
UPLOAD_DIR=uploads

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

---

## Testing

```bash
# Unit tests
cd backend
pytest tests/ -v

# Integration tests
pytest tests/test_api.py -v

# Manual RAG test
python scripts/test_rag.py

# Health check
curl http://localhost:8000/health
```

---

## Production Checklist

- [ ] Set a random 32-char `SECRET_KEY`
- [ ] Point `DATABASE_URL` to production PostgreSQL
- [ ] Set `ENVIRONMENT=production` and `DEBUG=false`
- [ ] Configure `CORS_ORIGINS` for your domain
- [ ] Add SSL/TLS certs in `docker/certs/`
- [ ] Enable Redis for session management
- [ ] Set up monitoring and log aggregation
- [ ] Enable rate limiting
- [ ] Schedule regular database backups

---

## Roadmap

- [ ] Multi-language support (Hindi legal queries)
- [ ] Document versioning and diff tracking
- [ ] Speech-to-text query input
- [ ] Document summarization endpoint
- [ ] Visualization of document clause relationships
- [ ] Mobile app (React Native)
- [ ] Real-time collaboration on document sets
- [ ] Advanced query filters (by Act, year, court)

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'Add your feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## License

MIT License — see `LICENSE` for details.

---

## Acknowledgements

- [BAAI/BGE](https://huggingface.co/BAAI/bge-small-en-v1.5) — Embedding model
- [FAISS](https://github.com/facebookresearch/faiss) — Vector similarity search
- [LangChain](https://github.com/langchain-ai/langchain) — RAG orchestration
- [FastAPI](https://fastapi.tiangolo.com) — Backend framework
- [HuggingFace](https://huggingface.co) — Model hub and datasets
- [IndianKanoon](https://indiankanoon.org) — Indian legal corpus

---

*Built to make Indian law accessible to everyone — not just lawyers.*
