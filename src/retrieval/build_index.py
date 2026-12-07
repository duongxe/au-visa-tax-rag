"""Embed every chunk (bge-m3, or Gemini with EMBEDDING_BACKEND=gemini) and save a FAISS index.

Outputs (data/index/):
    chunks.jsonl     chunk text + metadata (row i = vector i)
    faiss.index      IndexFlatIP over normalised vectors (= cosine similarity)
    meta.json        model name, dimension, chunk count, build date

Usage:
    python -m src.retrieval.build_index            # chunk + embed
    python -m src.retrieval.build_index --skip-chunk
    EMBEDDING_BACKEND=mistral python -m src.retrieval.build_index --skip-chunk   # -> data/index_mistral
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from datetime import date

import faiss

from ..ingest.common import ROOT
from . import chunk
from .config import EMBEDDING_BACKEND, INDEX_DIR
from .embed import encode, model_name

INDEX_FILE = INDEX_DIR / "faiss.index"
META_FILE = INDEX_DIR / "meta.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-chunk", action="store_true", help="reuse existing chunks.jsonl")
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--force", action="store_true", help="overwrite an index built with another model")
    args = ap.parse_args()

    if META_FILE.exists() and not args.force:
        old = json.loads(META_FILE.read_text(encoding="utf-8")).get("embedding_model")
        if old != model_name():
            raise SystemExit(f"{INDEX_DIR} holds a {old} index, not {model_name()}: "
                             "check EMBEDDING_BACKEND / INDEX_DIR, or pass --force")

    if not args.skip_chunk:
        chunk.main()
    if EMBEDDING_BACKEND != "local" and not chunk.CHUNKS_FILE.exists():
        # Same chunks as the bge-m3 index (chunking needs the bge-m3 tokenizer).
        INDEX_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "data/index/chunks.jsonl", chunk.CHUNKS_FILE)
    chunks = [json.loads(line) for line in chunk.CHUNKS_FILE.open(encoding="utf-8")]
    texts = [chunk.embed_text(c) for c in chunks]

    # Longest first: batches of similar length waste less padding.
    order = sorted(range(len(texts)), key=lambda i: -len(texts[i]))
    t0 = time.time()
    vecs_sorted = encode([texts[i] for i in order], batch_size=args.batch_size, progress=True,
                         task="document", max_wait_s=900)
    vecs = vecs_sorted.copy()
    vecs[order] = vecs_sorted
    secs = time.time() - t0

    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    faiss.write_index(index, str(INDEX_FILE))
    META_FILE.write_text(json.dumps({
        "embedding_model": model_name(),
        "dim": int(vecs.shape[1]),
        "chunks": len(chunks),
        "built_at": date.today().isoformat(),
    }, indent=2), encoding="utf-8")
    print(f"embedded {len(chunks)} chunks in {secs:.0f}s -> {INDEX_FILE} ({INDEX_FILE.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
