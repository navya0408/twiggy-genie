import os
import tempfile

# Set before importing the app, so tests never touch the real database.
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-123456"

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
PROFILE = {"diet": "veg", "allergens": ["Peanuts"], "city": "bangalore", "budget": 500}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_eval_token_creates_separate_users():
    a, b = [client.post("/api/eval/token", json=PROFILE).json()["token"] for _ in range(2)]
    first = client.get("/api/profile", headers=auth(a)).json()
    second = client.get("/api/profile", headers=auth(b)).json()
    assert first["id"] != second["id"]
    assert first["allergens"] == ["peanut"] and first["city"] == "Bengaluru"


def test_signup_and_login():
    body = {**PROFILE, "email": "a@b.com", "password": "password123"}
    assert client.post("/api/auth/signup", json=body).status_code == 200
    assert client.post("/api/auth/signup", json=body).status_code == 409
    assert client.post("/api/auth/login", json=body).status_code == 200
    bad = {**body, "password": "wrong-password"}
    assert client.post("/api/auth/login", json=bad).status_code == 401


def test_rejects_bad_input():
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/profile", headers=auth("junk")).status_code == 401
    typo = {**PROFILE, "allergens": ["penut"]}
    assert client.post("/api/eval/token", json=typo).status_code == 422
