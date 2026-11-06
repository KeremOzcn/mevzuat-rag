"""Stage orchestration for the ingestion pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from .chunk import DEFAULT_MAX_CHARS, chunk_document
from .download import download_pdf
from .extract import extract_pdf
from .manifest import DocumentMeta, load_manifest
from .normalize import normalize_text


def run_download(metas: list[DocumentMeta], raw_dir: Path) -> list[Path]:
    """Download every manifest statute PDF (cached) into raw_dir."""
    return [download_pdf(meta, raw_dir) for meta in metas]


def run_extract(raw_dir: Path, text_dir: Path) -> list[Path]:
    """Extract and normalize every downloaded PDF into text_dir."""
    text_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for pdf_path in sorted(raw_dir.glob("*.pdf")):
        out_path = text_dir / f"{pdf_path.stem}.txt"
        out_path.write_text(normalize_text(extract_pdf(pdf_path)), encoding="utf-8")
        outputs.append(out_path)
    return outputs


def run_chunk(
    metas: list[DocumentMeta],
    text_dir: Path,
    chunks_dir: Path,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> list[Path]:
    """Chunk every extracted statute into JSONL, plus a sources.jsonl index."""
    chunks_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    sources: list[dict[str, object]] = []
    for meta in metas:
        text_path = text_dir / f"{meta.mevzuat_no}.txt"
        if not text_path.is_file():
            continue
        chunks = chunk_document(meta, text_path.read_text(encoding="utf-8"), max_chars=max_chars)
        out_path = chunks_dir / f"{meta.mevzuat_no}.jsonl"
        with out_path.open("w", encoding="utf-8") as file:
            for chunk in chunks:
                file.write(json.dumps(chunk.to_record(), ensure_ascii=False) + "\n")
        outputs.append(out_path)
        sources.append(
            {
                "mevzuat_no": meta.mevzuat_no,
                "title": meta.title,
                "short_name": meta.short_name,
                "source_url": meta.detail_url,
                "chunk_count": len(chunks),
            }
        )
    sources_path = chunks_dir / "sources.jsonl"
    sources_path.write_text(
        "".join(json.dumps(source, ensure_ascii=False) + "\n" for source in sources),
        encoding="utf-8",
    )
    return outputs


def run_ingest(
    manifest_path: Path,
    data_dir: Path,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> dict[str, list[Path]]:
    """Full pipeline: download -> extract -> chunk."""
    metas = load_manifest(manifest_path)
    return {
        "download": run_download(metas, data_dir / "raw"),
        "extract": run_extract(data_dir / "raw", data_dir / "text"),
        "chunk": run_chunk(metas, data_dir / "text", data_dir / "chunks", max_chars),
    }
