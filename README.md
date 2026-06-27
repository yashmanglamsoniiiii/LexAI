# LexAI - Legal Document RAG Pro (v2.0)

## 🏛️ Overview

LexAI is a production-ready **Retrieval-Augmented Generation (RAG)** system for querying legal documents. It combines modern NLP with enterprise features to provide accurate, sourced answers from legal corpora.

**Key Features:**
- 🔐 User authentication with JWT tokens
- 📚 Multi-document RAG with FAISS vector store
- 🎯 Hybrid retrieval (BM25 + semantic search)
- 🔄 Cross-encoder reranking for better results
- 📊 Admin dashboard with system statistics
- 📱 Responsive web UI with dark theme
- 🐳 Docker containerization
- 🚀 Production-ready with PostgreSQL, Redis, Nginx

---

## 📋 Prerequisites

- **Python 3.11+**
- **Node.js** (optional, for frontend)
- **Docker & Docker Compose** (for containerized deployment)
- **PostgreSQL 14+** (or use Docker)
- **Redis** (optional, for caching)

---

## 🚀 Quick Start

### Option 1: Local Development

#### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file from template
cp .env.example .env

# Configure database connection in .env
# DATABASE_URL=postgresql://user:password@localhost:5432/legal_rag_db

# Initialize database
cd ..
python scripts/init_db.py --seed

# Start backend server
cd backend
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

#### 2. Frontend Setup

```bash
cd frontend

# For development, use any HTTP server:
python -m http.server 8080
# Or with Node:
npm install -g http-server
http-server -p 8080

# Open browser to http://localhost:8080
```

#### 3. Ingest Documents

Place your legal documents in `backend/data/` directory (PDF, TXT, or MD files):

```bash
cd backend
python rag_pipeline.py  # Will ingest all files in data/ directory
```

---

### Option 2: Docker Deployment

```bash
# Create .env file
cp docker/.env.example .env

# Configure environment variables in .env

# Build and start containers
cd docker
docker-compose up -d

# Initialize database
docker-compose exec backend python scripts/init_db.py --seed

# Access application
# Frontend: http://localhost:80
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

---

## 📦 Project Structure

```
legal-rag-pro/
├── backend/
│   ├── api/              # FastAPI routes (auth, queries, documents, admin)
│   ├── db/               # Database models, schemas, connection
│   ├── rag/              # RAG pipeline (retriever, reranker, embeddings)
│   ├── utils/            # Utilities (logger, validators, config)
│   ├── app.py            # Main FastAPI application
│   ├── rag_pipeline.py   # Legacy RAG pipeline (backward compatibility)
│   ├── requirements.txt   # Python dependencies
│   └── .env.example       # Environment configuration template
├── frontend/
│   ├── index.html        # Main page with Ask Law, Upload, Datasets tabs
│   ├── pages/            # Authentication pages (login, register)
│   ├── app.js            # Main application logic
│   ├── api.js            # API client with auth
│   ├── style.css         # Styling (dark theme)
│   └── utils.js          # Frontend utilities
├── docker/
│   ├── Dockerfile        # Backend container image
│   ├── docker-compose.yml # Multi-container orchestration
│   ├── nginx.conf        # Reverse proxy configuration
│   └── .env.example       # Environment variables
├── scripts/
│   ├── init_db.py        # Database initialization
│   └── test_rag.py       # RAG pipeline testing
├── tests/                # Unit and integration tests
├── docs/                 # Documentation
└── README.md             # This file
```

---

## 🔐 Authentication

### Register New User

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe",
    "email": "john@example.com",
    "password": "SecurePass@123",
    "full_name": "John Doe"
  }'
```

### Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "password": "SecurePass@123"
  }'

# Response includes access_token and refresh_token
```

### Use Access Token

```bash
curl -X POST http://localhost:8000/queries \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are fundamental rights?",
    "top_k": 3
  }'
```

---

## 🔍 API Endpoints

### Query Endpoints

**POST /queries** - Ask a question
```json
{
  "query": "What are fundamental rights?",
  "top_k": 3,
  "document_ids": []
}
```

**GET /queries/history** - Get query history
**POST /queries/{query_id}/bookmark** - Bookmark query
**POST /queries/{query_id}/feedback** - Submit feedback

### Document Endpoints

**GET /documents** - List user's documents
**POST /documents** - Upload document (form-data with file)
**GET /documents/{doc_id}** - Get document details
**DELETE /documents/{doc_id}** - Delete document

### Admin Endpoints

**GET /admin/stats** - System statistics
**GET /admin/users** - List users
**GET /admin/documents** - List all documents
**GET /admin/audit-logs** - System audit logs

---

## ⚙️ Configuration

Edit `backend/.env` to customize:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/legal_rag_db

# Authentication
SECRET_KEY=your-super-secret-key  # Change in production!
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# RAG Configuration
EMBED_MODEL=BAAI/bge-small-en-v1.5
LLM_BACKEND=ollama  # ollama, openai, or none

# File Upload
MAX_UPLOAD_SIZE_MB=50
UPLOAD_DIR=uploads

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

---

## 🧠 RAG Pipeline Details

### 1. **Document Ingestion**
   - Loads PDF/TXT/MD files
   - Chunks text with overlap (512 chars, 128 char overlap)
   - Stores metadata (doc name, page, chunk index)

### 2. **Embedding**
   - Uses `BAAI/bge-small-en-v1.5` (384-dim embeddings)
   - Normalizes for cosine similarity
   - Stores in FAISS vector database

### 3. **Retrieval**
   - **Semantic Search**: FAISS nearest neighbor search
   - **Keyword Search**: BM25 ranking
   - **Hybrid**: Combines both with configurable weights
   - Returns top-K most relevant chunks

### 4. **Reranking**
   - Uses cross-encoder for improved relevance
   - Combines reranking score with original scores
   - Returns top-K reranked results

### 5. **Answer Generation**
   - Sends query + retrieved chunks to LLM
   - Formats prompt with legal system instructions
   - Returns sourced answer with citations

---

## 📊 Supported Datasets

LexAI can ingest from:

- **Indian Constitution** - Full text with articles and schedules
- **CUAD Dataset** - 13K+ contract clauses (HuggingFace)
- **ContractNLI** - Contract clause entailment dataset
- **Harvard CaseLaw** - 6.9M US court cases
- **IndianKanoon** - Indian legal case corpus
- **SEC EDGAR** - Corporate filings and documents
- **Custom PDFs/TXTs** - Your own legal documents

---

## 🧪 Testing

### Unit Tests

```bash
cd backend
pytest tests/ -v
```

### Integration Tests

```bash
pytest tests/test_api.py -v
```

### Manual Testing

```bash
# Test RAG pipeline
python scripts/test_rag.py

# Test API endpoints
curl -X GET http://localhost:8000/health
curl -X GET http://localhost:8000/status
```

---

## 🚢 Deployment

### Production Checklist

- [ ] Change `SECRET_KEY` to a random 32-character string
- [ ] Update `DATABASE_URL` to production PostgreSQL
- [ ] Set `ENVIRONMENT=production`
- [ ] Disable `DEBUG=false`
- [ ] Configure `CORS_ORIGINS` for your domain
- [ ] Set up SSL/TLS certificates in `docker/certs/`
- [ ] Configure Redis for sessions
- [ ] Set up monitoring and logging
- [ ] Enable rate limiting
- [ ] Backup database regularly

### Deploy with Docker Compose

```bash
# Update environment variables
nano .env

# Build and start
docker-compose up -d

# Check logs
docker-compose logs -f backend

# Database migrations (if using Alembic)
docker-compose exec backend alembic upgrade head
```

### Health Check

```bash
curl http://localhost:8000/health
# Response: {"status": "healthy", "rag_ready": true, ...}
```

---

## 🐛 Troubleshooting

### Database Connection Failed
```
Check DATABASE_URL in .env
Ensure PostgreSQL is running
Verify credentials
```

### CORS Errors
```
Add your frontend URL to CORS_ORIGINS in .env
Restart backend
```

### RAG System Not Ready
```
Ingest documents: python scripts/init_db.py
Place documents in backend/data/
Run: cd backend && python rag_pipeline.py
```

### Out of Memory
```
Reduce chunk size or use GPU embeddings
Enable Redis caching
Use smaller embedding model
```

---

## 📝 API Examples

### Query Example

```javascript
// JavaScript
const response = await fetch('http://localhost:8000/queries', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer ACCESS_TOKEN'
  },
  body: JSON.stringify({
    query: 'What are the fundamental rights?',
    top_k: 3
  })
});

const data = await response.json();
console.log(data.answer);
```

---

## 📚 Documentation

- **[API Documentation](./docs/API.md)** - Detailed endpoint reference
- **[Deployment Guide](./docs/DEPLOYMENT.md)** - Production deployment
- **[Architecture](./docs/ARCHITECTURE.md)** - System design and components
- **[Contributing](./docs/CONTRIBUTING.md)** - Development guidelines

---

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push branch: `git push origin feature/amazing-feature`
5. Open Pull Request

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 👥 Authors

- **Copilot** - Full-stack implementation
- Community contributors welcome!

---

## 🙏 Acknowledgments

- BAAI/BGE for embedding model
- Sentence Transformers for semantic search
- FAISS for vector storage
- FastAPI for backend framework
- HuggingFace for datasets

---

## 📞 Support

- 📧 Email: support@lexai.local
- 💬 GitHub Issues: Create an issue for bugs/features
- 📖 Documentation: See `/docs` directory

---

## 🗺️ Roadmap

- [ ] Multi-language support
- [ ] Advanced query filters
- [ ] Document versioning
- [ ] Real-time collaboration
- [ ] Mobile app
- [ ] Speech-to-text queries
- [ ] Document summarization
- [ ] Visualization of document relationships

---

**Last Updated:** June 2026  
**Version:** 2.0.0
#   L e x A I  
 