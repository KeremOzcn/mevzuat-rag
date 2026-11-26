"""Fail-closed checks before any private model upload."""

import hashlib
import json
from types import SimpleNamespace

import pytest

from mevzuat_rag.finetune import hub


def package(tmp_path, monkeypatch):
    for name in hub.FILES:
        (tmp_path / name).write_text("documentation")
    (tmp_path / "adapters.safetensors").write_bytes(b"test weights")
    adapter_hash = hashlib.sha256(b"test weights").hexdigest()
    monkeypatch.setattr(hub, "ADAPTER_HASH", adapter_hash)
    (tmp_path / "adapter_config.json").write_text(
        json.dumps({"fine_tune_type": "lora", "num_layers": 8})
    )
    hashes = {
        p.name: hub.file_hash(p) for p in tmp_path.iterdir() if p.name != "release-manifest.json"
    }
    (tmp_path / "release-manifest.json").write_text(json.dumps({"files_sha256": hashes}))
    return tmp_path


@pytest.mark.parametrize("unexpected", ["token", "train.jsonl", ".env", "model.safetensors"])
def test_upload_allowlist_rejects_credentials_data_and_base_weights(
    tmp_path, monkeypatch, unexpected
):
    root = package(tmp_path, monkeypatch)
    (root / unexpected).write_text("must not upload")
    with pytest.raises(ValueError, match="allowlist"):
        hub.validate_package(root)


def test_changed_adapter_rejected_before_upload(tmp_path, monkeypatch):
    root = package(tmp_path, monkeypatch)
    (root / "adapters.safetensors").write_bytes(b"changed")
    with pytest.raises(ValueError, match="fingerprints"):
        hub.validate_package(root)


def test_symlink_to_external_file_rejected(tmp_path, monkeypatch):
    root = package(tmp_path, monkeypatch)
    (root / "README.md").unlink()
    (root / "README.md").symlink_to(root / "dataset.md")
    with pytest.raises(ValueError, match="regular"):
        hub.validate_package(root)


@pytest.mark.parametrize("private", [False, None])
def test_nonprivate_or_unknown_visibility_rejected(private):
    api = SimpleNamespace(model_info=lambda repo: SimpleNamespace(private=private))
    with pytest.raises(ValueError, match="private"):
        hub.ensure_private(api, "account/repo")
