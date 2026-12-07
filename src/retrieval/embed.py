"""Dense embeddings, normalised for cosine / inner product.

Backends (EMBEDDING_BACKEND, see config.py):
  local    bge-m3 through sentence-transformers (the original setup)
  mistral  mistral-embed API: nothing to load, so the API fits in a small
           serverless function (the free Vercel deploy)
  gemini   Gemini embedding API (task types for queries vs documents); its free
           tier allows only 1000 texts a day, so it is kept as an option only
"""
from __future__ import annotations

import logging
import os
import time
from functools import lru_cache

import numpy as np

from .config import (EMBEDDING_BACKEND, EMBEDDING_MODEL, GEMINI_EMBEDDING_DIM, GEMINI_EMBEDDING_MODEL,
                     MISTRAL_EMBEDDING_MODEL)

log = logging.getLogger(__name__)
MAX_SEQ_LENGTH = 1024  # chunks are <= ~600 tokens; caps memory on a 4 GB GPU
GEMINI_BATCH = 100     # texts per embed_content call (API maximum)
# The free tier also caps tokens per minute, so a batch of 100 long chunks is
# refused outright; batches are cut at about this many tokens (~3.5 chars/token).
EMBED_BATCH_TOKENS = int(os.getenv("EMBED_BATCH_TOKENS", "15000"))


def _batches(texts: list[str]):
    batch, tokens = [], 0
    for t in texts:
        n = len(t) // 3 + 1
        if batch and (len(batch) == GEMINI_BATCH or tokens + n > EMBED_BATCH_TOKENS):
            yield batch
            batch, tokens = [], 0
        batch.append(t)
        tokens += n
    if batch:
        yield batch


def model_name() -> str:
    if EMBEDDING_BACKEND == "gemini":
        return f"{GEMINI_EMBEDDING_MODEL} ({GEMINI_EMBEDDING_DIM}d)"
    if EMBEDDING_BACKEND == "mistral":
        return MISTRAL_EMBEDDING_MODEL
    return EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_model():
    import torch
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    kwargs = {"torch_dtype": torch.float16} if device == "cuda" else {}
    model = SentenceTransformer(EMBEDDING_MODEL, device=device, model_kwargs=kwargs)
    model.max_seq_length = MAX_SEQ_LENGTH
    return model


@lru_cache(maxsize=1)
def _gemini_client():
    from google import genai
    from google.genai import types

    from ..generation import llm  # loads .env / APP_SECRETS

    key = llm.api_key("gemini")
    if not key:
        raise RuntimeError("EMBEDDING_BACKEND=gemini needs GEMINI_API_KEY")
    return genai.Client(api_key=key, http_options=types.HttpOptions(timeout=30_000))


def _gemini_encode(texts: list[str], task: str, progress: bool, max_wait_s: float) -> np.ndarray:
    from google.genai import types

    client = _gemini_client()
    config = types.EmbedContentConfig(
        task_type="RETRIEVAL_QUERY" if task == "query" else "RETRIEVAL_DOCUMENT",
        output_dimensionality=GEMINI_EMBEDDING_DIM)
    out = []
    for batch in _batches(texts):
        waited = 0.0
        while True:
            try:
                res = client.models.embed_content(model=GEMINI_EMBEDDING_MODEL, contents=batch, config=config)
                break
            except Exception as e:  # 429 on the free tier: wait and retry (index build)
                if "429" not in str(e) or waited >= max_wait_s:
                    raise
                log.warning("embedding rate limited, waiting 30 s")
                time.sleep(30)
                waited += 30
        out.extend(e.values for e in res.embeddings)
        if progress:
            print(f"  embedded {len(out)}/{len(texts)}", flush=True)
    vecs = np.asarray(out, dtype="float32")
    # Truncated (768 of 3072) Gemini vectors are not unit length: normalise for cosine.
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12
    return vecs


def _with_retry(call, max_wait_s: float):
    """Retries rate limits (429) every 30 s for up to max_wait_s (index builds)."""
    waited = 0.0
    while True:
        try:
            return call()
        except Exception as e:
            if "429" not in str(e) or waited >= max_wait_s:
                raise
            log.warning("embedding rate limited, waiting 30 s")
            time.sleep(30)
            waited += 30


def _mistral_encode(texts: list[str], progress: bool, max_wait_s: float) -> np.ndarray:
    from ..generation import llm  # loads .env / APP_SECRETS; same client as the LLM chain

    if not llm.api_key("mistral"):
        raise RuntimeError("EMBEDDING_BACKEND=mistral needs MISTRAL_API_KEY")
    client = llm._client("mistral")
    out = []
    for batch in _batches(texts):
        res = _with_retry(lambda: client.embeddings.create(model=MISTRAL_EMBEDDING_MODEL, input=batch),
                          max_wait_s)
        out.extend(d.embedding for d in sorted(res.data, key=lambda d: d.index))
        if progress:
            print(f"  embedded {len(out)}/{len(texts)}", flush=True)
    vecs = np.asarray(out, dtype="float32")
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12
    return vecs


def encode(texts: list[str], batch_size: int = 16, progress: bool = False, task: str = "query",
           max_wait_s: float = 0) -> np.ndarray:
    """task: "query" (search text) or "document" (indexed chunk); only Gemini uses it.
    max_wait_s: how long to keep retrying Gemini rate limits (0 for live requests)."""
    if EMBEDDING_BACKEND == "gemini":
        return _gemini_encode(texts, task, progress, max_wait_s)
    if EMBEDDING_BACKEND == "mistral":
        return _mistral_encode(texts, progress, max_wait_s)
    vecs = get_model().encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=progress,
    )
    return vecs.astype("float32")
