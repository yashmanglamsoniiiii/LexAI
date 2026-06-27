"""
Query endpoints for RAG system
"""

from fastapi import APIRouter, Depends, HTTPException, Query as QueryParam, status
from sqlalchemy.orm import Session
import time
from db.database import get_db
from db.models import Query, Document
from db.schemas import QueryRequest, QueryResponse, QueryHistory
from api.auth import get_current_user
from rag.rag_pipeline import LegalRAG

router = APIRouter(prefix="/queries", tags=["Queries"])
rag = LegalRAG()


@router.post("", response_model=QueryResponse)
def ask_question(
    request: QueryRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Query the legal RAG system"""
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    
    start_time = time.time()
    
    try:
        result = rag.query(request.query, top_k=request.top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG pipeline error: {str(e)}")
    
    execution_time = (time.time() - start_time) * 1000  # Convert to ms
    
    # Store query in database
    query_record = Query(
        user_id=user_id,
        query_text=request.query,
        answer_text=result["answer"],
        top_k=request.top_k,
        execution_time_ms=execution_time,
        sources_count=len(result["sources"]),
    )
    
    db.add(query_record)
    db.commit()
    
    # Format sources
    sources = []
    for s in result["sources"]:
        sources.append({
            "doc": s.get("doc", "Unknown"),
            "page": s.get("page", 0),
            "text": s.get("text", "")[:600],
            "score": round(s.get("score", 0.0), 4),
            "chunk_id": s.get("id"),
        })
    
    return QueryResponse(
        query_id=query_record.id,
        query_text=request.query,
        answer=result["answer"],
        sources=sources,
        total_vectors=result["total_vectors"],
        execution_time_ms=execution_time,
        model_used="Mistral-7B (via Ollama)",
    )


@router.get("/history", response_model=list[QueryHistory])
def get_query_history(
    skip: int = QueryParam(0, ge=0),
    limit: int = QueryParam(20, ge=1, le=100),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get user's query history"""
    queries = db.query(Query).filter(
        Query.user_id == user_id
    ).order_by(Query.created_at.desc()).offset(skip).limit(limit).all()
    return queries


@router.post("/{query_id}/bookmark")
def toggle_bookmark(
    query_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bookmark/unbookmark a query"""
    query = db.query(Query).filter(
        Query.id == query_id,
        Query.user_id == user_id,
    ).first()
    
    if not query:
        raise HTTPException(status_code=404, detail="Query not found")
    
    query.is_bookmarked = not query.is_bookmarked
    db.commit()
    
    return {"bookmarked": query.is_bookmarked}


@router.post("/{query_id}/feedback")
def submit_feedback(
    query_id: str,
    is_helpful: bool,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit feedback on query result"""
    query = db.query(Query).filter(
        Query.id == query_id,
        Query.user_id == user_id,
    ).first()
    
    if not query:
        raise HTTPException(status_code=404, detail="Query not found")
    
    query.is_helpful = is_helpful
    db.commit()
    
    return {"feedback": "recorded"}
