"""
Document management endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from pathlib import Path
import shutil
import logging
from db.database import get_db
from db.models import Document
from db.schemas import DocumentResponse, DocumentDetail
from api.auth import get_current_user
from rag.rag_pipeline import LegalRAG

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
rag = LegalRAG()


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    skip: int = 0,
    limit: int = 20,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List user's documents"""
    documents = db.query(Document).filter(
        Document.owner_id == user_id
    ).offset(skip).limit(limit).all()
    return documents


@router.get("/{doc_id}", response_model=DocumentDetail)
def get_document(
    doc_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get document details"""
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.owner_id == user_id,
    ).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload and ingest a document"""
    # Validate file type
    allowed_exts = {".pdf", ".txt", ".md"}
    suffix = Path(file.filename).suffix.lower()
    if suffix not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Allowed: {allowed_exts}"
        )
    
    # Save file
    save_path = UPLOAD_DIR / file.filename
    try:
        with open(save_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        logger.info(f"Saved uploaded file: {save_path}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
    
    # Create document record
    doc = Document(
        title=file.filename,
        filename=file.filename,
        file_path=str(save_path),
        owner_id=user_id,
        document_type=suffix[1:],  # Remove the dot
        status="indexing",
    )
    
    db.add(doc)
    db.commit()
    db.refresh(doc)
    
    # Index document asynchronously (in production, use Celery)
    try:
        chunks = rag.ingest_file(str(save_path))
        doc.chunks_count = chunks
        doc.is_indexed = True
        doc.status = "indexed"
    except Exception as e:
        logger.error(f"Indexing failed for {file.filename}: {e}")
        doc.status = "failed"
        doc.error_message = str(e)
    
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a document"""
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.owner_id == user_id,
    ).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete file if exists
    if doc.file_path and Path(doc.file_path).exists():
        try:
            Path(doc.file_path).unlink()
        except Exception as e:
            logger.error(f"Failed to delete file {doc.file_path}: {e}")
    
    db.delete(doc)
    db.commit()
    return None
