"""Сервис коротких ссылок: FastAPI + Redis."""
import os, secrets
import redis
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="URL Shortener")
client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)

def get_redis() -> redis.Redis:
    return client

class Link(BaseModel):
    url: HttpUrl

@app.post("/links", status_code=201)
def create(link: Link, r: redis.Redis = Depends(get_redis)):
    for _ in range(5):
        code = secrets.token_urlsafe(5)
        # nx=True: не перезаписывать уже занятый код
        if r.set(f"url:{code}", str(link.url), nx=True):
            return {"code": code}
    raise HTTPException(503, "Could not generate a code")

@app.get("/{code}")
def follow(code: str, r: redis.Redis = Depends(get_redis)):
    url = r.get(f"url:{code}")
    if url is None:
        raise HTTPException(404, "Link not found")
    r.incr(f"clicks:{code}")
    return RedirectResponse(url, status_code=307)

@app.get("/links/{code}/stats")
def stats(code: str, r: redis.Redis = Depends(get_redis)):
    url = r.get(f"url:{code}")
    if url is None:
        raise HTTPException(404, "Link not found")
    return {"url": url, "clicks": int(r.get(f"clicks:{code}") or 0)}
