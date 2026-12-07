"""Publish the API to a Hugging Face Docker Space (free CPU: 2 vCPU, 16 GB RAM).

Hugging Face builds the image itself, so no local Docker is needed. The script
stages only what the API image needs (Dockerfile, requirements-api.txt, src/,
data/index/ and a Space README) and uploads it as one commit.

Usage (log in once with `hf auth login`, paste a *write* token in the terminal):
    python -X utf8 -m deploy.hf_space --space <hf-user>/au-visa-tax-rag
    python -X utf8 -m deploy.hf_space --space <hf-user>/au-visa-tax-rag --dry-run

The LLM keys are NOT uploaded: add them in the Space settings (Settings >
Variables and secrets > New secret), e.g. GEMINI_API_KEY, GROQ_API_KEY.
"""
from __future__ import annotations

import argparse
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX_FILES = ("faiss.index", "chunks.jsonl", "meta.json")

SPACE_README = """---
title: AU Visa & Tax RAG API
emoji: 🇦🇺
colorFrom: blue
colorTo: yellow
sdk: docker
app_port: 8000
pinned: false
short_description: Bilingual (VI/EN) RAG API over Australian visa & tax pages
---

API of [au-visa-tax-rag](https://github.com/duongxe/au-visa-tax-rag): questions in
Vietnamese or English about Australian visas, tax, super and work rights, answered
from immi.homeaffairs.gov.au, ato.gov.au and fairwork.gov.au with [n] citations.
Not legal or tax advice.

- `GET /health`, `POST /ask` (see `/docs`)
- This Space is built from the GitHub repo by `deploy/hf_space.py`; edit the code there.
"""

# Settings for the public demo, baked into the image. Space "Variables" with the
# same names override them at runtime (e.g. CORS_ORIGINS once the Vercel URL is known).
SPACE_ENV = """
# --- Hugging Face Space settings (added by deploy/hf_space.py) ---
ENV RETRIEVAL_MODE=hybrid \\
    MAX_ASKS_PER_DAY=300 \\
    MAX_ASKS_PER_MINUTE=10 \\
    CORS_ORIGIN_REGEX=https://[a-z0-9-]+[.]vercel[.]app
"""


def space_dockerfile(with_reranker: bool) -> str:
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8").replace("\r\n", "\n")
    text, n = re.subn(r"^ARG WITH_RERANKER=\d$", f"ARG WITH_RERANKER={int(with_reranker)}", text,
                      flags=re.M)
    assert n == 1, "Dockerfile: ARG WITH_RERANKER line not found"
    env = SPACE_ENV.replace("RETRIEVAL_MODE=hybrid", "RETRIEVAL_MODE=hybrid_rerank") if with_reranker \
        else SPACE_ENV
    return text.replace("\nCOPY src/ src/\n", env + "\nCOPY src/ src/\n", 1)


def stage(dest: Path, with_reranker: bool) -> list[str]:
    missing = [f for f in INDEX_FILES if not (ROOT / "data/index" / f).exists()]
    if missing:
        raise SystemExit(f"data/index is missing {missing}: build it first (python -m src.retrieval.build_index)")
    (dest / "Dockerfile").write_text(space_dockerfile(with_reranker), encoding="utf-8", newline="\n")
    (dest / "README.md").write_text(SPACE_README, encoding="utf-8", newline="\n")
    shutil.copy2(ROOT / "requirements-api.txt", dest)
    shutil.copytree(ROOT / "src", dest / "src", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (dest / "data/index").mkdir(parents=True)
    for f in INDEX_FILES:
        shutil.copy2(ROOT / "data/index" / f, dest / "data/index" / f)
    return sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())


def api_url(space: str) -> str:
    # https://huggingface.co/docs/hub/spaces-embed: <owner>-<name>.hf.space, lower case,
    # with "_" and "." turned into "-".
    return "https://" + re.sub(r"[_.]", "-", space.replace("/", "-")).lower() + ".hf.space"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--space", required=True, help="<hf-user>/<space-name>")
    ap.add_argument("--with-reranker", action="store_true",
                    help="include bge-reranker-v2-m3 (+2.2 GB, much slower answers on CPU)")
    ap.add_argument("--private", action="store_true", help="create the Space as private "
                    "(the Vercel frontend can then not call it)")
    ap.add_argument("--dry-run", action="store_true", help="only list the files that would be uploaded")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        files = stage(Path(tmp), args.with_reranker)
        size = sum((Path(tmp) / f).stat().st_size for f in files) / 1e6
        print(f"{len(files)} files, {size:.1f} MB -> space {args.space}")
        if args.dry_run:
            print("\n".join(f"  {f}" for f in files if not f.startswith("src/")) + "\n  src/... ")
            print("\n--- Dockerfile ---\n" + (Path(tmp) / "Dockerfile").read_text(encoding="utf-8"))
            return

        from huggingface_hub import HfApi

        api = HfApi()
        api.create_repo(args.space, repo_type="space", space_sdk="docker", private=args.private,
                        exist_ok=True)
        commit = api.upload_folder(folder_path=tmp, repo_id=args.space, repo_type="space",
                                   commit_message="Deploy from au-visa-tax-rag",
                                   delete_patterns=["src/**", "data/**"])  # drop files removed locally
        print(f"uploaded: {commit.commit_url}")
    print(f"Space (build log): https://huggingface.co/spaces/{args.space}")
    print(f"API URL:           {api_url(args.space)}   (docs: {api_url(args.space)}/docs)")


if __name__ == "__main__":
    main()
