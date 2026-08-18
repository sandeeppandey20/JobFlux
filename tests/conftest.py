import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database.models import Base
import app.database.connection as conn
from app.main import app

@pytest.fixture
def test_engine():
    # Use StaticPool so all threads/connections share the exact same in-memory SQLite instance
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    return engine

@pytest.fixture
def db_session(test_engine):
    """Provides a fresh in-memory SQLite database session for each test."""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    
    # Override global connection engine and SessionLocal so repository/pipelines use test DB
    conn.engine = test_engine
    conn.SessionLocal = TestingSessionLocal

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()

@pytest.fixture
def client(test_engine, db_session):
    """Provides FastAPI TestClient connected to the in-memory test database."""
    conn.engine = test_engine
    conn.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[conn.get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
