"""
Test script to verify RAG pipeline functionality
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from rag.rag_pipeline import LegalRAG
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_rag_pipeline():
    """Test RAG pipeline without API"""
    
    logger.info("Initializing RAG pipeline...")
    rag = LegalRAG()
    
    # Test query
    test_queries = [
        "What are fundamental rights under Indian Constitution?",
        "When can police arrest without warrant?",
        "What is Article 370?",
    ]
    
    if not rag.is_ready:
        logger.warning("⚠️  No indexed documents. Ingest documents first:")
        logger.warning("  1. Place PDFs in backend/data/ directory")
        logger.warning("  2. Run: rag_pipeline.py to index them")
        return
    
    logger.info(f"✅ RAG system ready with {rag.store.total_vectors} vectors")
    
    for query in test_queries:
        logger.info(f"\n📝 Query: {query}")
        
        result = rag.query(query, top_k=2)
        
        logger.info(f"📄 Answer:\n{result['answer']}\n")
        
        logger.info("📌 Sources:")
        for i, src in enumerate(result['sources']):
            logger.info(f"  {i+1}. {src['doc']} (p.{src['page']}) - {src['score']:.2%}")


if __name__ == "__main__":
    test_rag_pipeline()
