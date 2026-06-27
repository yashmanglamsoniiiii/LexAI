"""
Admin endpoints for system management
"""

from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from db.database import get_db
from db.models import User, Document, Query, AuditLog
from db.schemas import SystemStats, DocumentStats, UserStats, QueryStats
from api.auth import get_current_admin

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats", response_model=SystemStats)
def get_system_stats(
    admin_id: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Get system statistics"""
    # Document stats
    total_docs = db.query(func.count(Document.id)).scalar() or 0
    indexed_docs = db.query(func.count(Document.id)).filter(
        Document.is_indexed == True
    ).scalar() or 0
    total_chunks = db.query(func.sum(Document.chunks_count)).scalar() or 0
    total_tokens = db.query(func.sum(Document.total_tokens)).scalar() or 0
    avg_chunks = total_chunks / total_docs if total_docs > 0 else 0
    
    # User stats
    total_users = db.query(func.count(User.id)).scalar() or 0
    active_users = db.query(func.count(User.id)).filter(
        User.is_active == True
    ).scalar() or 0
    admin_users = db.query(func.count(User.id)).filter(
        User.is_admin == True
    ).scalar() or 0
    
    # Query stats
    total_queries = db.query(func.count(Query.id)).scalar() or 0
    avg_exec_time = db.query(func.avg(Query.execution_time_ms)).scalar() or 0
    
    from datetime import datetime, timedelta
    today = datetime.utcnow().date()
    queries_today = db.query(func.count(Query.id)).filter(
        func.date(Query.created_at) == today
    ).scalar() or 0
    
    most_common = db.query(Query.query_text).group_by(
        Query.query_text
    ).order_by(func.count(Query.id).desc()).first()
    
    return SystemStats(
        documents=DocumentStats(
            total_documents=total_docs,
            total_indexed=indexed_docs,
            total_chunks=total_chunks,
            total_tokens=total_tokens,
            avg_chunks_per_doc=avg_chunks,
        ),
        users=UserStats(
            total_users=total_users,
            active_users=active_users,
            admin_users=admin_users,
        ),
        queries=QueryStats(
            total_queries=total_queries,
            avg_execution_time_ms=float(avg_exec_time) if avg_exec_time else 0,
            queries_today=queries_today,
            most_common_query=most_common[0] if most_common else None,
        ),
        vector_store_size=0,  # Would fetch from FAISS
        uptime_seconds=0,  # Would track from startup
    )


@router.get("/users", response_model=list[dict])
def list_users(
    skip: int = 0,
    limit: int = 50,
    admin_id: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List all users"""
    users = db.query(User).offset(skip).limit(limit).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "is_active": u.is_active,
            "is_admin": u.is_admin,
            "created_at": u.created_at,
        }
        for u in users
    ]


@router.post("/users/{user_id}/toggle-admin", status_code=status.HTTP_200_OK)
def toggle_admin_status(
    user_id: str,
    admin_id: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Toggle admin status for a user"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_admin = not user.is_admin
    db.commit()
    
    return {"user_id": user_id, "is_admin": user.is_admin}


@router.get("/documents", response_model=list[dict])
def list_all_documents(
    skip: int = 0,
    limit: int = 50,
    admin_id: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List all documents in system"""
    docs = db.query(Document).offset(skip).limit(limit).all()
    return [
        {
            "id": d.id,
            "title": d.title,
            "filename": d.filename,
            "owner": d.owner.username if d.owner else "Unknown",
            "status": d.status,
            "chunks_count": d.chunks_count,
            "created_at": d.created_at,
        }
        for d in docs
    ]


@router.get("/audit-logs", response_model=list[dict])
def get_audit_logs(
    skip: int = 0,
    limit: int = 100,
    admin_id: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Get system audit logs"""
    logs = db.query(AuditLog).order_by(
        AuditLog.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return [
        {
            "id": log.id,
            "action": log.action,
            "resource": log.resource,
            "user": log.user.username if log.user else "system",
            "ip_address": log.ip_address,
            "created_at": log.created_at,
        }
        for log in logs
    ]
