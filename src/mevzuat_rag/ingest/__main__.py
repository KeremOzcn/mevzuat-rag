"""CLI: python -m mevzuat_rag.ingest {download|extract|chunk|all}."""

from __future__ import annotations

import argparse
from pathlib import Path

from .chunk import DEFAULT_MAX_CHARS
from .manifest import load_manifest
from .pipeline import run_chunk, run_download, run_extract


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mevzuat-rag ingest",
        description="Download, extract, and chunk mevzuat.gov.tr statutes.",
    )
    parser.add_argument("command", choices=("download", "extract", "chunk", "all"))
    parser.add_argument("--manifest", type=Path, default=Path("corpus/manifest.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    args = parser.parse_args(argv)

    metas = load_manifest(args.manifest)
    raw_dir = args.data_dir / "raw"
    text_dir = args.data_dir / "text"
    chunks_dir = args.data_dir / "chunks"

    if args.command in ("download", "all"):
        for path in run_download(metas, raw_dir):
            print(f"downloaded {path}")
    if args.command in ("extract", "all"):
        for path in run_extract(raw_dir, text_dir):
            print(f"extracted {path}")
    if args.command in ("chunk", "all"):
        for path in run_chunk(metas, text_dir, chunks_dir, max_chars=args.max_chars):
            print(f"chunked {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
