# API Documentation

## Base URL
```
http://localhost:8000
```

## Authentication

All protected endpoints require:
```
Authorization: Bearer <access_token>
```

### Register User
**POST** `/auth/register`

Request:
```json
{
  "username": "johndoe",
  "email": "john@example.com",
  "password": "SecurePass@123",
  "full_name": "John Doe"
}
```

Response:
```json
{
  "id": "uuid",
  "username": "johndoe",
  "email": "john@example.com",
  "full_name": "John Doe",
  "is_active": true,
  "is_admin": false,
  "created_at": "2026-06-11T18:54:51.304"
}
```

### Login
**POST** `/auth/login`

Request:
```json
{
  "email": "john@example.com",
  "password": "SecurePass@123"
}
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

---

## Query Endpoints

### Ask Question
**POST** `/queries`

Request:
```json
{
  "query": "What are fundamental rights?",
  "top_k": 3
}
```

Response:
```json
{
  "query_id": "uuid",
  "query_text": "What are fundamental rights?",
  "answer": "Fundamental Rights are...",
  "sources": [
    {
      "doc": "Constitution of India",
      "page": 12,
      "text": "Article 14...",
      "score": 0.96
    }
  ],
  "execution_time_ms": 245.5
}
```

---

## Document Endpoints

### Upload Document
**POST** `/documents`

Body: `form-data` with `file` field

### List Documents
**GET** `/documents?skip=0&limit=20`

---

## Admin Endpoints

### System Statistics
**GET** `/admin/stats`

---

See full documentation in the frontend at `/docs`
