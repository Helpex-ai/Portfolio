import fakeredis
from fastapi.testclient import TestClient
from app import app, get_redis

fake = fakeredis.FakeRedis(decode_responses=True)
app.dependency_overrides[get_redis] = lambda: fake
c = TestClient(app)

def test_redirect_and_stats():
    code = c.post("/links", json={"url": "https://example.com/"}).json()["code"]
    r = c.get(f"/{code}", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "https://example.com/"
    assert c.get(f"/links/{code}/stats").json()["clicks"] == 1

def test_errors():
    assert c.get("/nope").status_code == 404
    assert c.post("/links", json={"url": "javascript:alert(1)"}).status_code == 422
