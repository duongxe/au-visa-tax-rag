"""Vercel entry point: the FastAPI app as the "api" service (see vercel.json).

Vercel Services sends /api/* to this service without stripping the prefix, so
/api/health arrives as /api/health. Setting root_path="/api" for those requests
makes FastAPI route it to /health (and /api/docs serves the docs with the right
OpenAPI URL), while direct calls without the prefix (local uvicorn) still work.
On Vercel (VERCEL=1) the app defaults to Mistral embeddings, no reranker and
request caps.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # project root, for `src`

from src.api.main import app  # noqa: E402

PREFIX = "/api"


class ApiPrefix:
    """Pure ASGI middleware: mark /api/... requests as mounted under /api."""

    def __init__(self, asgi_app):
        self.app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and (scope["path"] == PREFIX or scope["path"].startswith(PREFIX + "/")):
            scope = {**scope, "root_path": scope.get("root_path", "") + PREFIX}
        await self.app(scope, receive, send)


app.add_middleware(ApiPrefix)
