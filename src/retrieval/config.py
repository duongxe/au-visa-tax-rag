"""Retrieval settings, read from the environment (.env) with project defaults."""
from __future__ import annotations

import os

from dotenv import load_dotenv

from ..ingest.common import ROOT

load_dotenv(ROOT / ".env")

# local   = bge-m3 run on this machine (GPU/CPU; needs torch, ~3 GB RAM)
# mistral = Mistral embedding API, mistral-embed (no model to load: the free serverless deploy)
# gemini  = Gemini embedding API (free tier: only 1000 texts/day, too few to index the corpus)
# Each backend has its own index: the vectors of one model mean nothing to the other.
# Vercel sets VERCEL=1: the serverless deploy has no torch, so its defaults are
# the Mistral embeddings, no reranker and request caps (see api/index.py).
ON_SERVERLESS = bool(os.getenv("VERCEL"))
EMBEDDING_BACKEND = os.getenv("EMBEDDING_BACKEND", "mistral" if ON_SERVERLESS else "local")
if EMBEDDING_BACKEND not in ("local", "mistral", "gemini"):
    raise ValueError(f"EMBEDDING_BACKEND must be local, mistral or gemini, not {EMBEDDING_BACKEND!r}")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
GEMINI_EMBEDDING_DIM = int(os.getenv("GEMINI_EMBEDDING_DIM", "768"))
MISTRAL_EMBEDDING_MODEL = os.getenv("MISTRAL_EMBEDDING_MODEL", "mistral-embed")
# Separate settings so one backend can never write into the other's index.
if EMBEDDING_BACKEND == "gemini":
    INDEX_DIR = ROOT / os.getenv("GEMINI_INDEX_DIR", "data/index_gemini")
elif EMBEDDING_BACKEND == "mistral":
    INDEX_DIR = ROOT / os.getenv("MISTRAL_INDEX_DIR", "data/index_mistral")
else:
    INDEX_DIR = ROOT / os.getenv("INDEX_DIR", "data/index")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
