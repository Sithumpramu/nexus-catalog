"""Shared test setup.

Everything here runs before the app is imported, so the app only ever sees the TEST database
and dummy keys. The real database and the real Gemini key are never used.
"""

import os

from dotenv import dotenv_values
from sqlalchemy.engine import make_url


def _test_database_url() -> str:
    """Use TEST_DATABASE_URL (CI sets it), or the local .env URL pointed at nexus_test."""
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        return explicit
    local = dotenv_values(".env").get("DATABASE_URL")
    if not local:
        raise RuntimeError("Set TEST_DATABASE_URL, or run pytest from the backend folder with a .env file.")
    return make_url(local).set(database="nexus_test").render_as_string(hide_password=False)


TEST_DATABASE_URL = _test_database_url()

# Safety guard: refuse to run against anything that is not clearly a test database
if not (make_url(TEST_DATABASE_URL).database or "").endswith("test"):
    raise RuntimeError("Refusing to run tests: the database name must end with 'test'.")

# Environment variables take priority over .env, so the app picks these up
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["GEMINI_API_KEY"] = "test-gemini-key"
os.environ["GOOGLE_CLIENT_ID"] = "test-google-client-id"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["CLIENT_IP_HEADER"] = ""
# Tests must never send traces, even if the local .env turns tracing on
os.environ["LANGSMITH_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

# These imports must come after the environment variables above
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core import rate_limit  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.db.session import SessionLocal, base, engine  # noqa: E402
from app.main import app  # noqa: E402  (also creates the tables in the test database)
from app.models.user import User  # noqa: E402


@pytest.fixture(autouse=True)
def clean_state():
    """Before every test: empty all tables and forget earlier chat messages."""
    with engine.begin() as connection:
        table_names = ", ".join(f'"{table.name}"' for table in base.metadata.sorted_tables)
        connection.execute(text(f"TRUNCATE {table_names} RESTART IDENTITY CASCADE"))
    rate_limit._accepted.clear()
    yield


@pytest.fixture
def client():
    """A test client that calls the API in-process, without starting a server."""
    with TestClient(app) as test_client:
        yield test_client


def _headers_for(email: str, role: str) -> dict:
    """Create a user in the test database and return a login header for them."""
    with SessionLocal() as db:
        user = User(email=email, role=role)
        db.add(user)
        db.commit()
        token = create_access_token({"sub": user.email, "user_id": user.id, "role": user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers():
    return _headers_for("boss@example.com", "admin")


@pytest.fixture
def customer_headers():
    return _headers_for("shopper@example.com", "customer")
