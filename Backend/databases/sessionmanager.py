# Predator System - Database Session Manager
# Version 1.0.0

import os
from typing import Optional

# Default SQLite database path
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "databases", "predator.db")
DB_URL = f"sqlite:///{DEFAULT_DB_PATH}"

# Initialize database
def init_db():
    """Initialize database engine and create tables"""
    global engine, Base, SessionLocal
    
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker, declarative_base
    
    # Use static database path
    static_db_path = os.path.join(os.path.dirname(__file__), "..", "..", "databases", "predator.db")
    DB_PATH = static_db_path
    DB_URL = f"sqlite:///{DB_PATH}"
    
    # Create engine with minimal pool settings
    engine = create_engine(DB_URL, pool_pre_ping=True)
    
    # Create session factory
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create base model
    Base = declarative_base()
    
    # Register all models with Base
    from Backend.databases.models import Device, DeviceLog, DeviceConfig, DeviceStatus, DeviceGroup, DeviceUser
    Device.__table__.add_to_base(Base)
    DeviceLog.__table__.add_to_base(Base)
    DeviceConfig.__table__.add_to_base(Base)
    DeviceStatus.__table__.add_to_base(Base)
    DeviceGroup.__table__.add_to_base(Base)
    DeviceUser.__table__.add_to_base(Base)
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    print(f"[DB] Initialized: {DB_URL}")
    print(f"[DB] Tables created: {len(Base.__table__.names)}")
    
    return engine, SessionLocal, Base

# Global database instance
engine = None
Base = None
SessionLocal = None

# Get database session
def get_db():
    """Get a database session (use in dependency)"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_session():
    """Get a database session (for scripts)"""
    return SessionLocal()

# Database statistics
def get_db_stats():
    """Get database statistics"""
    if engine:
        return {
            "url": DB_URL,
            "pool_size": engine.pool.size() if hasattr(engine.pool, 'size') else 0,
            "pool_pre_ping": engine.pool.size() if hasattr(engine.pool, 'size') else 0,
            "pool_size_limit": engine.pool.size() if hasattr(engine.pool, 'size') else 10
        }
    return {"url": DB_URL, "pool_size": 0, "pool_pre_ping": 0, "pool_size_limit": 0}
