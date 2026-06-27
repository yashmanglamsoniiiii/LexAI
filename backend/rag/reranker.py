"""
Cross-encoder based reranking for improved relevance
"""

from typing import List, Dict
import numpy as np
from sentence_transformers import CrossEncoder
import logging

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """Rerank retrieved documents using cross-encoder"""
    
    def __init__(self, model_name: str = "cross-encoder/qnli-distilroberta-base"):
        """Initialize cross-encoder model"""
        logger.info(f"Loading cross-encoder: {model_name}")
        self.model = CrossEncoder(model_name, max_length=512)
    
    def rerank(
        self,
        query: str,
        texts: List[str],
        scores: List[float] = None,
        top_k: int = 3,
    ) -> List[Dict]:
        """
        Rerank documents using cross-encoder.
        
        Args:
            query: Original query
            texts: Retrieved text chunks
            scores: Original retrieval scores
            top_k: Number of results to return
            
        Returns:
            List of reranked results with scores
        """
        if not texts:
            return []
        
        # Prepare query-document pairs
        pairs = [[query, text] for text in texts]
        
        # Get cross-encoder scores
        ce_scores = self.model.predict(pairs)
        
        # Combine with original scores if provided
        if scores:
            combined_scores = 0.6 * np.array(ce_scores) + 0.4 * np.array(scores)
        else:
            combined_scores = ce_scores
        
        # Sort by combined score
        sorted_indices = np.argsort(combined_scores)[::-1][:top_k]
        
        results = []
        for idx in sorted_indices:
            results.append({
                "index": int(idx),
                "text": texts[idx],
                "original_score": float(scores[idx]) if scores else 0.0,
                "rerank_score": float(ce_scores[idx]),
                "combined_score": float(combined_scores[idx]),
            })
        
        logger.debug(f"Reranked {len(texts)} documents, returned top-{top_k}")
        return results
