"""
database.py
-----------
Sets up the connection to Postgres. Every other file that needs
to read or write data imports `get_db` from here.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from config import settings

# The "engine" manages a pool of real database connections.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# A "session" is your working conversation with the database
# for a single request -- open it, do work, close it.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# All ORM models (in models.py) inherit from this.
Base = declarative_base()


def get_db():
    """
    FastAPI dependency: gives each request its own DB session,
    and guarantees it gets closed afterward, even if an error
    happens. Usage in a route:

        @app.get("/something")
        def handler(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
