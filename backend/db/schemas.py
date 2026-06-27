"""
Pydantic schemas for request/response validation
"""

from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List


# ──── USER SCHEMAS ────

class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(UserBase):
    id: str
    is_active: bool
    is_admin: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserProfile(UserResponse):
    documents_count: int = 0
    queries_count: int = 0


# ──── DOCUMENT SCHEMAS ────

class DocumentBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    document_type: Optional[str] = None


class DocumentCreate(DocumentBase):
    pass


class DocumentResponse(DocumentBase):
    id: str
    filename: str
    chunks_count: int
    status: str
    is_indexed: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class DocumentDetail(DocumentResponse):
    owner: UserResponse
    total_tokens: int
    updated_at: datetime


# ──── QUERY SCHEMAS ────

class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(3, ge=1, le=10)
    document_ids: Optional[List[str]] = None


class SourceItem(BaseModel):
    doc: str
    page: int
    text: str
    score: float
    chunk_id: Optional[str] = None


class QueryResponse(BaseModel):
    query_id: str
    query_text: str
    answer: str
    sources: List[SourceItem]
    total_vectors: int
    execution_time_ms: float
    model_used: str


class QueryHistory(BaseModel):
    id: str
    query_text: str
    answer_text: Optional[str]
    is_bookmarked: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ──── AUTH SCHEMAS ────

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: int


class RefreshTokenRequest(BaseModel):
    refresh_token: str


# ──── ADMIN SCHEMAS ────

class DocumentStats(BaseModel):
    total_documents: int
    total_indexed: int
    total_chunks: int
    total_tokens: int
    avg_chunks_per_doc: float


class UserStats(BaseModel):
    total_users: int
    active_users: int
    admin_users: int


class QueryStats(BaseModel):
    total_queries: int
    avg_execution_time_ms: float
    queries_today: int
    most_common_query: Optional[str] = None


class SystemStats(BaseModel):
    documents: DocumentStats
    users: UserStats
    queries: QueryStats
    vector_store_size: int
    uptime_seconds: int
