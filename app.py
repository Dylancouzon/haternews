from ranking import retrieve
import os, random, time, threading, hashlib
from fastapi import Request
import orjson, requests
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from pathlib import Path

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
if not os.getenv("VERCEL"):
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )
examples = orjson.loads(Path(__file__).with_name("pitches.json").read_bytes())


@app.get("/api/random")
def sample():
    return random.choice(examples)


class Pitch(BaseModel):
    text: str = Field(min_length=1, max_length=240)
    until: int = Field(default=2026, ge=2007, le=2026)


@app.get("/api/stats")
def stats():
    return dict(months=237, items=49485205, comments=42755050, candidates=6272465)


# Per-instance burst protection. Provider spend limits remain the hard budget.
_lock = threading.Lock()
_buckets = {}
_salt = os.urandom(16)


def throttle(request):
    if not os.getenv("VERCEL"):
        return
    ip = (
        request.headers.get("x-vercel-forwarded-for")
        or request.headers.get("x-forwarded-for", "").split(",")[0]
    )
    subject = hashlib.blake2s(ip.encode(), key=_salt, digest_size=12).digest()
    now = time.monotonic()
    with _lock:
        if len(_buckets) >= 4096:
            _buckets.clear()
        start, n = _buckets.get(subject, (now, 0))
        if now - start >= 60:
            start, n = now, 0
        if n >= 24:
            raise HTTPException(
                429,
                "Too many ideas at once. Try again in a minute.",
                headers={"Retry-After": "60"},
            )
        _buckets[subject] = (start, n + 1)


@app.post("/api/pitch")
def pitch(q: Pitch, request: Request):
    throttle(request)
    try:
        return retrieve(q.text, q.until)
    except ValueError:
        raise HTTPException(
            422,
            "Give me something specific. A product, a technology, even a kitchen appliance.",
        )
    except (requests.RequestException, RuntimeError):
        raise HTTPException(503, "The search engine is offline.")


app.mount(
    "/", StaticFiles(directory=Path(__file__).parent / "web", html=True), name="web"
)
