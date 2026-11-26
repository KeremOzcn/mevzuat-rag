"""Download recovery and end-to-end ingestion artifact regression checks."""

import json
from types import SimpleNamespace

import pytest

from mevzuat_rag.ingest.download import download_pdf
from mevzuat_rag.ingest.manifest import DocumentMeta
from mevzuat_rag.ingest.pipeline import run_ingest


def meta():
    return DocumentMeta(mevzuat_no="6563", tertip=5, title="Statute", short_name="Test", year=2015)


def response(payload):
    return SimpleNamespace(
        content=payload, headers={"Content-Type": "application/pdf"}, raise_for_status=lambda: None
    )


def test_valid_cached_pdf_avoids_another_network_request(tmp_path, monkeypatch):
    pdf = tmp_path / "6563.pdf"
    pdf.write_bytes(b"%PDF-cached")

    def unexpected_request(*args, **kwargs):
        raise AssertionError("A valid cached PDF must be reused")

    monkeypatch.setattr("mevzuat_rag.ingest.download.requests.get", unexpected_request)
    assert download_pdf(meta(), tmp_path) == pdf
    assert pdf.read_bytes() == b"%PDF-cached"


def test_html_error_is_retried_and_never_saved_as_a_pdf(tmp_path, monkeypatch):
    replies = iter([response(b"<html>temporary error</html>"), response(b"%PDF-recovered")])
    monkeypatch.setattr("mevzuat_rag.ingest.download.requests.get", lambda *a, **k: next(replies))
    monkeypatch.setattr("mevzuat_rag.ingest.download.time.sleep", lambda _: None)
    assert download_pdf(meta(), tmp_path, delay=0, retries=2).read_bytes() == b"%PDF-recovered"


def test_failed_download_leaves_no_html_artifact(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "mevzuat_rag.ingest.download.requests.get", lambda *a, **k: response(b"<html>error</html>")
    )
    monkeypatch.setattr("mevzuat_rag.ingest.download.time.sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="after 2 attempts"):
        download_pdf(meta(), tmp_path, delay=0, retries=2)
    assert not (tmp_path / "6563.pdf").exists()


def test_corrupt_cached_download_can_be_recovered(tmp_path, monkeypatch):
    (tmp_path / "6563.pdf").write_bytes(b"HTML masquerading as PDF")
    monkeypatch.setattr(
        "mevzuat_rag.ingest.download.requests.get", lambda *a, **k: response(b"%PDF-replacement")
    )
    monkeypatch.setattr("mevzuat_rag.ingest.download.time.sleep", lambda _: None)
    assert download_pdf(meta(), tmp_path, delay=0).read_bytes() == b"%PDF-replacement"


def test_ingestion_produces_normalized_text_article_chunks_and_source_catalog(
    tmp_path, monkeypatch
):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "mevzuat_no": "6563",
                        "tertip": 5,
                        "title": "Statute",
                        "short_name": "Test",
                        "year": 2015,
                    }
                ]
            }
        )
    )
    monkeypatch.setattr(
        "mevzuat_rag.ingest.download.requests.get", lambda *a, **k: response(b"%PDF-test-fixture")
    )
    monkeypatch.setattr("mevzuat_rag.ingest.download.time.sleep", lambda _: None)
    monkeypatch.setattr(
        "mevzuat_rag.ingest.pipeline.extract_pdf",
        lambda _: "Statute\nMADDE 6 – (1) First provision.\nMADDE 6/A – (1) Separate provision.",
    )
    data = tmp_path / "data"
    result = run_ingest(manifest, data)
    assert set(result) == {"download", "extract", "chunk"}
    assert (data / "raw/6563.pdf").read_bytes().startswith(b"%PDF-")
    assert "Separate provision" in (data / "text/6563.txt").read_text()
    chunks = [json.loads(line) for line in (data / "chunks/6563.jsonl").read_text().splitlines()]
    assert [c["article_label"] for c in chunks if c["kind"] == "article"] == [
        "MADDE 6",
        "MADDE 6/A",
    ]
    sources = [
        json.loads(line) for line in (data / "chunks/sources.jsonl").read_text().splitlines()
    ]
    assert sources[0]["mevzuat_no"] == "6563"
    assert sources[0]["chunk_count"] == len(chunks)
