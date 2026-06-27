"""
Database initialization script
Run this once to set up the database schema and optionally seed demo data
"""

import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from db.database import init_db, SessionLocal, engine
from db.models import User, Document, Query, AuditLog, Base
from api.auth import hash_password
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_database():
    """Initialize database tables"""
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created successfully")


def seed_demo_data():
    """Seed demo data for testing"""
    db = SessionLocal()
    
    try:
        # Check if demo data already exists
        if db.query(User).filter(User.username == "demo").first():
            logger.info("Demo data already exists, skipping...")
            return
        
        # Create demo user
        demo_user = User(
            username="demo",
            email="demo@lexai.local",
            password_hash=hash_password("Demo@12345"),
            full_name="Demo User",
            is_active=True,
        )
        
        # Create admin user
        admin_user = User(
            username="admin",
            email="admin@lexai.local",
            password_hash=hash_password("Admin@12345"),
            full_name="Administrator",
            is_active=True,
            is_admin=True,
        )
        
        db.add(demo_user)
        db.add(admin_user)
        db.flush()
        
        # Create demo document
        demo_doc = Document(
            title="Indian Constitution",
            filename="indian_constitution.pdf",
            file_path="data/indian_constitution.pdf",
            owner_id=demo_user.id,
            document_type="pdf",
            chunks_count=0,
            is_indexed=False,
            status="pending",
        )
        
        db.add(demo_doc)
        db.commit()
        
        logger.info("✅ Demo data seeded successfully")
        logger.info("Demo credentials: demo / Demo@12345")
        logger.info("Admin credentials: admin / Admin@12345")
        
    except Exception as e:
        logger.error(f"❌ Failed to seed data: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Initialize database")
    parser.add_argument("--seed", action="store_true", help="Seed demo data")
    args = parser.parse_args()
    
    init_database()
    
    if args.seed:
        seed_demo_data()
