import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="shopkart-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_tmp / "uploads")
os.environ["AUTH_RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["CHAT_RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["GEMINI_API_KEY"] = ""  # never call the real AI service from tests
os.environ["INITIAL_WALLET_BALANCE"] = "10000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def signup(client, email, role="customer", **extra):
    body = {"email": email, "password": "Secret@123", "full_name": "Test User", "role": role, **extra}
    if role == "seller":
        body.setdefault("store_name", "Test Store")
    res = client.post("/api/auth/signup", json=body)
    assert res.status_code == 201, res.text
    data = res.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]


@pytest.fixture
def seller(client):
    return signup(client, "seller@test.com", "seller")


@pytest.fixture
def customer(client):
    return signup(client, "buyer@test.com", "customer")


@pytest.fixture
def admin(client):
    from app.database import SessionLocal
    from app.models import User, UserRole
    from app.security import hash_password

    with SessionLocal() as db:
        db.add(User(email="admin@test.com", password_hash=hash_password("Admin@1234"), full_name="Admin", role=UserRole.ADMIN))
        db.commit()
    res = client.post("/api/auth/login", json={"email": "admin@test.com", "password": "Admin@1234", "role": "admin"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
def product(client, seller):
    headers, _ = seller
    res = client.post(
        "/api/seller/products",
        json={"name": "Test Phone", "description": "A phone", "category": "Electronics", "price": 2500.50, "stock": 5},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()
