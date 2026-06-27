"""
rag/rag_pipeline.py
────────────────────────────────────────────────────────────────
LexAI — Legal Document RAG Pipeline
Handles:
  • Document ingestion (PDF / TXT)
  • Chunking with overlap
  • Embedding via sentence-transformers (BAAI/bge-small-en)
  • Vector storage via FAISS
  • Retrieval + answer generation via LLM (Mistral or OpenAI)
────────────────────────────────────────────────────────────────
"""

import os
import pickle
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

# ── Optional LLM imports (falls back to retrieval-only if not installed) ──
try:
    from langchain_community.llms import Ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")


# ══════════════════════════════════════════════════════════════
#  CONFIGURATION
# ══════════════════════════════════════════════════════════════

class Config:
    """Central config — edit these values to tweak behaviour."""

    # Embedding model (free, downloads from HuggingFace automatically)
    EMBED_MODEL   = "BAAI/bge-small-en-v1.5"   # 33M params — fast & accurate
    EMBED_DIM     = 384                          # output dimension for bge-small-en

    # FAISS index storage
    INDEX_PATH    = "vector_db/legal.index"
    METADATA_PATH = "vector_db/legal_meta.pkl"

    # Chunking
    CHUNK_SIZE    = 512    # characters
    CHUNK_OVERLAP = 128    # overlap between chunks

    # Retrieval
    TOP_K         = 3

    # LLM (set to "ollama", "openai", or "none")
    LLM_BACKEND   = os.getenv("LLM_BACKEND", "none")
    OLLAMA_MODEL  = "mistral"                   # run: ollama pull mistral
    OPENAI_MODEL  = "gpt-3.5-turbo"
    OPENAI_KEY    = os.getenv("OPENAI_API_KEY", "")


# ══════════════════════════════════════════════════════════════
#  TEXT UTILITIES
# ══════════════════════════════════════════════════════════════

def load_pdf(path: str) -> List[Dict]:
    """
    Load a PDF and return list of {page_num, text} dicts.
    Uses pypdf (lightweight).
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError("Install pypdf: pip install pypdf")

    reader = PdfReader(path)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            pages.append({"page": i + 1, "text": text.strip()})
    logger.info(f"Loaded PDF '{path}' — {len(pages)} pages")
    return pages


def load_txt(path: str) -> List[Dict]:
    """Load a plain-text file as a single page."""
    text = Path(path).read_text(encoding="utf-8", errors="ignore").strip()
    return [{"page": 1, "text": text}]


def load_document(path: str) -> List[Dict]:
    """Auto-detect file type and load."""
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        return load_pdf(path)
    elif ext in (".txt", ".md"):
        return load_txt(path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def chunk_text(text: str, size: int = Config.CHUNK_SIZE,
               overlap: int = Config.CHUNK_OVERLAP) -> List[str]:
    """
    Split text into overlapping chunks.
    Tries to break at paragraph/sentence boundaries first.
    """
    # Try paragraph splits first
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= size:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(current)
            # Paragraph itself might be too long — slice it
            if len(para) > size:
                for start in range(0, len(para), size - overlap):
                    chunk = para[start: start + size]
                    if chunk.strip():
                        chunks.append(chunk.strip())
                current = ""
            else:
                current = para

    if current:
        chunks.append(current)

    return chunks


def chunk_documents(pages: List[Dict], doc_name: str) -> List[Dict]:
    """
    Convert loaded pages → list of chunk metadata records.
    Each record: {id, text, doc, page, chunk_index}
    """
    records = []
    chunk_id = 0
    for page in pages:
        chunks = chunk_text(page["text"])
        for idx, chunk in enumerate(chunks):
            records.append({
                "id":          chunk_id,
                "text":        chunk,
                "doc":         doc_name,
                "page":        page["page"],
                "chunk_index": idx,
            })
            chunk_id += 1

    logger.info(f"Created {len(records)} chunks from '{doc_name}'")
    return records


# ══════════════════════════════════════════════════════════════
#  EMBEDDINGS
# ══════════════════════════════════════════════════════════════

class EmbeddingModel:
    """Wrapper around sentence-transformers."""

    def __init__(self, model_name: str = Config.EMBED_MODEL):
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)

    def embed(self, texts: List[str], batch_size: int = 64) -> np.ndarray:
        """Return float32 numpy array of shape (N, dim)."""
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            normalize_embeddings=True,   # cosine similarity ready
        )
        return embeddings.astype(np.float32)


# ══════════════════════════════════════════════════════════════
#  VECTOR STORE  (FAISS)
# ══════════════════════════════════════════════════════════════

class VectorStore:
    """
    FAISS-based vector store.
    Stores embeddings + metadata on disk.
    """

    def __init__(self, dim: int = Config.EMBED_DIM,
                 index_path: str = Config.INDEX_PATH,
                 meta_path: str  = Config.METADATA_PATH):
        self.dim        = dim
        self.index_path = index_path
        self.meta_path  = meta_path
        self.index      = None
        self.metadata: List[Dict] = []

        # Create directory if needed
        Path(index_path).parent.mkdir(parents=True, exist_ok=True)

        # Load existing index if present
        if os.path.exists(index_path) and os.path.exists(meta_path):
            self._load()

    def _load(self):
        logger.info("Loading existing FAISS index…")
        self.index    = faiss.read_index(self.index_path)
        with open(self.meta_path, "rb") as f:
            self.metadata = pickle.load(f)
        logger.info(f"Loaded {self.index.ntotal} vectors, {len(self.metadata)} metadata records")

    def _save(self):
        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "wb") as f:
            pickle.dump(self.metadata, f)
        logger.info(f"Saved index ({self.index.ntotal} vectors) to {self.index_path}")

    def add(self, embeddings: np.ndarray, records: List[Dict]):
        """Add embeddings + metadata to the store."""
        if self.index is None:
            # Inner Product index (cosine, since vectors are normalised)
            self.index = faiss.IndexFlatIP(self.dim)

        self.index.add(embeddings)
        self.metadata.extend(records)
        self._save()
        logger.info(f"Added {len(records)} vectors. Total: {self.index.ntotal}")

    def search(self, query_vec: np.ndarray, top_k: int = Config.TOP_K) -> List[Dict]:
        """
        Return top_k closest records.
        Each result has original metadata + 'score' key.
        """
        if self.index is None or self.index.ntotal == 0:
            return []

        query_vec = query_vec.reshape(1, -1).astype(np.float32)
        scores, indices = self.index.search(query_vec, top_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            record = dict(self.metadata[idx])
            record["score"] = float(score)
            results.append(record)

        return results

    @property
    def total_vectors(self) -> int:
        return self.index.ntotal if self.index else 0


# ══════════════════════════════════════════════════════════════
#  LLM ANSWER GENERATOR
# ══════════════════════════════════════════════════════════════

LEGAL_SYSTEM_PROMPT = """You are LexAI, an expert legal assistant specialising in Indian law,
constitutional law, contract law and general legal reasoning.

Rules:
- Answer ONLY from the provided context. Do not hallucinate facts.
- Cite the clause, article or section number when available.
- Be precise and structured. Use numbered lists for multi-part answers.
- If the context is insufficient, say: "The provided documents do not cover this fully."
- Never give personal legal advice; always recommend consulting a qualified lawyer.
"""

def build_prompt(query: str, retrieved: List[Dict]) -> str:
    """Combine retrieved chunks + user query into a prompt."""
    context_parts = []
    for i, r in enumerate(retrieved):
        header = f"[Source {i+1}: {r.get('doc','?')} — Page {r.get('page','?')}]"
        context_parts.append(f"{header}\n{r['text']}")

    context = "\n\n---\n\n".join(context_parts)

    return f"""Context (retrieved legal clauses):
{context}

---
Question: {query}

Answer (cite sources):"""


def generate_answer(query: str, retrieved: List[Dict],
                    backend: str = Config.LLM_BACKEND) -> str:
    """
    Generate an answer using the configured LLM backend.
    Falls back to extraction-based answer if LLM is unavailable.
    """
    if not retrieved:
        return "No relevant legal clauses found for your query. Try rephrasing."

    prompt = build_prompt(query, retrieved)

    # ── OpenAI ──
    if backend == "openai" and OPENAI_AVAILABLE and Config.OPENAI_KEY:
        client = openai.OpenAI(api_key=Config.OPENAI_KEY)
        response = client.chat.completions.create(
            model=Config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": LEGAL_SYSTEM_PROMPT},
                {"role": "user",   "content": prompt}
            ],
            temperature=0.2,
            max_tokens=600,
        )
        return response.choices[0].message.content.strip()

    # ── Ollama (local Mistral / Llama) ──
    if backend == "ollama" and OLLAMA_AVAILABLE:
        llm = Ollama(model=Config.OLLAMA_MODEL)
        full_prompt = LEGAL_SYSTEM_PROMPT + "\n\n" + prompt
        return llm.invoke(full_prompt).strip()

    # ── Fallback: extraction-based (no LLM needed) ──
    return _extraction_answer(query, retrieved)


def _extraction_answer(query: str, retrieved: List[Dict]) -> str:
    """Simple extraction-based answer — just returns formatted chunks."""
    lines = [f"Based on the retrieved legal documents:\n"]
    for i, r in enumerate(retrieved):
        lines.append(
            f"{i+1}. [{r.get('doc','?')} — Page {r.get('page','?')}]\n"
            f"   {r['text'][:400]}{'…' if len(r['text'])>400 else ''}"
        )
    lines.append(
        "\n—\nNote: Install Ollama (ollama pull mistral) or set OPENAI_API_KEY "
        "to get synthesised answers instead of raw extracts."
    )
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════
#  MAIN RAG CLASS  (entry point for the API)
# ══════════════════════════════════════════════════════════════

class LegalRAG:
    """
    All-in-one RAG system.

    Usage:
        rag = LegalRAG()
        rag.ingest_file("data/constitution.pdf")
        result = rag.query("What are fundamental rights?")
        print(result["answer"])
    """

    def __init__(self):
        self.embedder = EmbeddingModel()
        self.store    = VectorStore()

    # ── Ingestion ──────────────────────────────────────────────

    def ingest_file(self, file_path: str) -> int:
        """
        Load → chunk → embed → store one document.
        Returns number of chunks added.
        """
        doc_name = Path(file_path).stem
        pages    = load_document(file_path)
        records  = chunk_documents(pages, doc_name)

        texts      = [r["text"] for r in records]
        embeddings = self.embedder.embed(texts)

        self.store.add(embeddings, records)
        return len(records)

    def ingest_directory(self, dir_path: str) -> int:
        """Ingest all PDFs and TXTs in a directory."""
        total = 0
        for f in Path(dir_path).rglob("*"):
            if f.suffix.lower() in (".pdf", ".txt", ".md"):
                try:
                    total += self.ingest_file(str(f))
                except Exception as e:
                    logger.error(f"Failed to ingest {f}: {e}")
        return total

    # ── Query ──────────────────────────────────────────────────

    def query(self, question: str, top_k: int = Config.TOP_K) -> Dict[str, Any]:
        """
        Full RAG pipeline: embed query → retrieve → generate.
        Returns dict with 'answer', 'sources', 'total_vectors'.
        """
        # 1. Embed the query
        query_vec = self.embedder.embed([question])[0]

        # 2. Retrieve top-k chunks
        retrieved = self.store.search(query_vec, top_k=top_k)

        # 3. Generate answer
        answer = generate_answer(question, retrieved)

        return {
            "answer":        answer,
            "sources":       retrieved,
            "total_vectors": self.store.total_vectors,
        }

    @property
    def is_ready(self) -> bool:
        return self.store.total_vectors > 0


# ══════════════════════════════════════════════════════════════
#  QUICK TEST
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    rag = LegalRAG()

    # Ingest sample documents
    sample_dir = "data"
    if Path(sample_dir).exists():
        n = rag.ingest_directory(sample_dir)
        print(f"\n✅ Ingested {n} chunks from {sample_dir}/\n")
    else:
        print("ℹ️  No data/ directory found. Add PDFs to data/ and re-run.\n")

    # Test query
    if rag.is_ready:
        result = rag.query("What are the fundamental rights in India?")
        print("Answer:", result["answer"])
        print("\nSources:")
        for s in result["sources"]:
            print(f"  • {s['doc']} p.{s['page']}  score={s['score']:.3f}")
