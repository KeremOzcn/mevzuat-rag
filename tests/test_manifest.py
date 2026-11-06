"""Tests for corpus manifest loading."""

import json

from mevzuat_rag.ingest.manifest import load_manifest


def test_load_manifest_builds_urls(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "mevzuat_no": "6563",
                        "tertip": 5,
                        "title": "6563 sayılı Kanun",
                        "short_name": "E-Ticaret Kanunu",
                        "year": 2015,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    metas = load_manifest(manifest)
    assert len(metas) == 1
    meta = metas[0]
    assert meta.pdf_url == "https://www.mevzuat.gov.tr/mevzuatmetin/1.5.6563.pdf"
    assert meta.detail_url == (
        "https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6563&MevzuatTur=1&MevzuatTertip=5"
    )
