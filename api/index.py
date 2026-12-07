"""Vercel entry point: the whole FastAPI app as one Python function.

vercel.json rewrites every path to this function; FastAPI still sees the original
path (/health, /ask, /docs). On Vercel (VERCEL=1) the app defaults to Mistral
embeddings, no reranker, request caps and CORS for *.vercel.app.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # project root, for `src`

from src.api.main import app  # noqa: E402,F401
