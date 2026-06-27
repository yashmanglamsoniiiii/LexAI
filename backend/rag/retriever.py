"""
Hybrid retrieval combining BM25 (keyword) and semantic search
"""

from typing import List, Dict
import numpy as np
from rank_bm25 import BM25Okapi
import logging

logger = logging.getLogger(__name__)


class HybridRetriever:
    """Combines BM25 keyword search with semantic search"""
    
    def __init__(self, semantic_weight: float = 0.7):
        """
        Initialize hybrid retriever.
        
        Args:
            semantic_weight: Weight for semantic search (0.0-1.0)
                            Keyword weight = 1 - semantic_weight
        """
        self.semantic_weight = semantic_weight
        self.keyword_weight = 1.0 - semantic_weight
        self.bm25 = None
        self.corpus = []
    
    def fit(self, texts: List[str]):
        """Build BM25 index from corpus"""
        tokenized_corpus = [text.split() for text in texts]
        self.bm25 = BM25Okapi(tokenized_corpus)
        self.corpus = texts
        logger.info(f"BM25 index built with {len(texts)} documents")
    
    def search(
        self,
        query: str,
        semantic_scores: List[float],
        top_k: int = 5,
    ) -> List[Dict]:
        """
        Hybrid search combining keyword and semantic relevance.
        
        Args:
            query: Search query
            semantic_scores: Semantic similarity scores from FAISS
            top_k: Number of results to return
            
        Returns:
            List of (index, combined_score) tuples
        """
        if self.bm25 is None:
            logger.warning("BM25 not fitted, using semantic scores only")
            return sorted(
                enumerate(semantic_scores),
                key=lambda x: x[1],
                reverse=True,
            )[:top_k]
        
        # BM25 keyword search
        tokenized_query = query.split()
        bm25_scores = self.bm25.get_scores(tokenized_query)
        
        # Normalize scores to 0-1 range
        semantic_norm = np.array(semantic_scores)
        semantic_norm = (semantic_norm - semantic_norm.min()) / (
            semantic_norm.max() - semantic_norm.min() + 1e-10
        )
        
        bm25_norm = np.array(bm25_scores)
        bm25_norm = (bm25_norm - bm25_norm.min()) / (
            bm25_norm.max() - bm25_norm.min() + 1e-10
        )
        
        # Combine scores
        combined_scores = (
            self.semantic_weight * semantic_norm +
            self.keyword_weight * bm25_norm
        )
        
        # Get top-k results
        top_indices = np.argsort(combined_scores)[::-1][:top_k]
        
        return [
            {
                "index": int(idx),
                "semantic_score": float(semantic_norm[idx]),
                "keyword_score": float(bm25_norm[idx]),
                "combined_score": float(combined_scores[idx]),
            }
            for idx in top_indices
        ]
