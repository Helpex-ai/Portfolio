import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/t.db"
from fastapi.testclient import TestClient
from app import app

c = TestClient(app)

def auth(name):
    body = {"name": name, "password": "password123"}
    c.post("/register", json=body)
    return {"Authorization": "Bearer " + c.post("/login", json=body).json()["token"]}

def test_users_see_only_own_tasks():
    a, b = auth("alice"), auth("bob")
    tid = c.post("/tasks", json={"title": "x"}, headers=a).json()["id"]
    assert c.get("/tasks", headers=b).json() == []
    assert c.delete(f"/tasks/{tid}", headers=b).status_code == 404
    assert c.delete(f"/tasks/{tid}", headers=a).status_code == 204

def test_requires_token():
    assert c.get("/tasks").status_code == 401
