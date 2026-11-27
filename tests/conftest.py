import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    """Return a TestClient for the FastAPI application."""
    return TestClient(create_app())
