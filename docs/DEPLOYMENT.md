# Deployment Guide

## Production Deployment

### Prerequisites
- Docker & Docker Compose installed
- Domain name configured
- SSL certificate (for HTTPS)
- PostgreSQL database (managed or containerized)

### 1. Environment Setup

Create `.env` file:

```bash
cp docker/.env.example .env
```

Edit `.env` with production values:

```env
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=<generate with: openssl rand -hex 32>
DATABASE_URL=postgresql://user:pass@host:5432/legal_rag_db
CORS_ORIGINS=https://your-domain.com
```

### 2. SSL/TLS Setup

Place certificates in `docker/certs/`:
```
docker/certs/
├── cert.pem      # SSL certificate
└── key.pem       # Private key
```

Uncomment HTTPS section in `docker/nginx.conf`

### 3. Deploy

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Initialize database
docker-compose exec backend python scripts/init_db.py --seed

# Check logs
docker-compose logs -f
```

### 4. Health Check

```bash
curl https://your-domain.com/health
```

---

## Scaling

### Load Balancing
Update `docker-compose.yml` to run multiple backend instances:

```yaml
backend:
  deploy:
    replicas: 3
```

### Caching
Enable Redis in `docker-compose.yml` for session caching and query caching

### Database
Use managed PostgreSQL (AWS RDS, Google Cloud SQL) for better reliability

---

## Monitoring

### Logs
```bash
docker-compose logs -f backend
```

### Metrics
Access Prometheus metrics at `/metrics` (if enabled)

### Alerts
Set up monitoring with:
- Datadog
- New Relic
- Prometheus + Grafana

---

## Backup & Recovery

### Database Backup
```bash
docker-compose exec postgres pg_dump -U user legal_rag_db > backup.sql
```

### Restore
```bash
docker-compose exec -T postgres psql -U user legal_rag_db < backup.sql
```

### Vector Store
Backup FAISS indices:
```bash
docker cp lexai_backend:/app/vector_db ./backup/
```

---

## Troubleshooting

### Container won't start
```bash
docker-compose logs backend
```

### Port already in use
```bash
# Find process
lsof -i :8000

# Or change port in docker-compose.yml
```

### Database connection error
```bash
# Check PostgreSQL
docker-compose exec postgres psql -U user -d legal_rag_db -c "SELECT 1"
```

---

## Updates

Update application:
```bash
git pull origin main
docker-compose build
docker-compose up -d
```

---

See README.md for more information
