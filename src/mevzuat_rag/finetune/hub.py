"""Allowlisted private release of the original experimental MLX adapter."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

ADAPTER_HASH = "86e0d1a438db88bd596a5bee1faf1db18d2bb7d6d418c76b8284d64c0523afd7"
BASE_REVISION = "8b403126fc14f14cfc99bb4cfa72ecbc129ea677"
FILES = {
    "adapters.safetensors",
    "adapter_config.json",
    "README.md",
    "LICENSE",
    "load_adapter.py",
    "requirements-lock.txt",
    "selection.json",
    "training-record.json",
    "comparison-report.json",
    "dataset.md",
    "dataset-source-review.md",
    "lora-report.md",
    "huggingface-release-research.md",
    "reproduction.md",
    "pilot.json",
    "full.json",
    "release-manifest.json",
}


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_package(folder: Path) -> dict[str, str]:
    """Reject accidental files, symlinks, changed weights, or missing reload configuration."""
    entries = list(folder.iterdir())
    if {p.name for p in entries} != FILES:
        raise ValueError("Release files differ from the explicit allowlist")
    if any(p.is_symlink() or not p.is_file() for p in entries):
        raise ValueError("Release must contain regular files only")
    hashes = {p.name: file_hash(p) for p in entries if p.name != "release-manifest.json"}
    manifest = json.loads((folder / "release-manifest.json").read_text())
    if hashes != manifest["files_sha256"] or hashes["adapters.safetensors"] != ADAPTER_HASH:
        raise ValueError("Release fingerprints differ")
    config = json.loads((folder / "adapter_config.json").read_text())
    if config.get("fine_tune_type") != "lora" or config.get("num_layers") != 8:
        raise ValueError("Unexpected adapter configuration")
    return hashes


def build_package(folder: Path) -> None:
    """Create a new self-contained documentation and adapter directory."""
    if folder.exists():
        raise ValueError("Package already exists; preserve the previous package")
    sources = {
        "adapters.safetensors": "data/experiments/lora/selected/adapters.safetensors",
        "adapter_config.json": "data/experiments/lora/selected/adapter_config.json",
        "selection.json": "data/experiments/lora/selected/selection.json",
        "README.md": "experiments/huggingface/README-v1.md",
        "load_adapter.py": "experiments/huggingface/load_adapter.py",
        "requirements-lock.txt": "experiments/lora/requirements-lock.txt",
        "reproduction.md": "experiments/lora/README.md",
        "pilot.json": "experiments/lora/pilot.json",
        "full.json": "experiments/lora/full.json",
        "LICENSE": "experiments/huggingface/LICENSE",
    }
    for name in (
        "training-record.json",
        "comparison-report.json",
        "dataset.md",
        "dataset-source-review.md",
        "lora-report.md",
        "huggingface-release-research.md",
    ):
        sources[name] = f"docs/experiments/{name}"
    if file_hash(Path(sources["adapters.safetensors"])) != ADAPTER_HASH:
        raise ValueError("Selected adapter is not the documented first experiment")
    folder.mkdir(parents=True)
    for name, source in sources.items():
        shutil.copyfile(source, folder / name)
        if name.endswith(".md"):
            text = (folder / name).read_text()

            def local_link(match):
                label, target = match.groups()
                if target.startswith(("https://", "http://", "#")):
                    return match.group(0)
                basename = Path(target).name
                if basename in sources:
                    return f"[{label}]({basename})"
                return f"{label} (local project artifact: `{target}`; not uploaded)"

            (folder / name).write_text(re.sub(r"\[([^]\n]+)\]\(([^)]+)\)", local_link, text))
    (folder / "release-manifest.json").write_text(
        json.dumps(
            {
                "version": "v1-experimental",
                "base_revision": BASE_REVISION,
                "visibility": "private",
                "quality_improvement_demonstrated": False,
                "files_sha256": {name: file_hash(folder / name) for name in sources},
            },
            indent=2,
        )
    )
    validate_package(folder)


def ensure_private(api, repo_id: str) -> None:
    """Fail closed before and after writes; never change visibility on an existing repo."""
    if api.model_info(repo_id).private is not True:
        raise ValueError("Repository must already be private before uploading")


def publish(folder: Path, repo_name: str, record_path: Path) -> dict:
    from huggingface_hub import HfApi
    from huggingface_hub.errors import RepositoryNotFoundError

    validate_package(folder)
    if record_path.exists():
        raise ValueError("Upload record exists; preserve the previous revision")
    if "/" in repo_name or not repo_name.strip():
        raise ValueError("Pass a repository name; the authenticated account is discovered")
    api = HfApi()
    account = api.whoami()["name"]
    repo_id = f"{account}/{repo_name}"
    try:
        existing = api.model_info(repo_id)
    except RepositoryNotFoundError:
        api.create_repo(repo_id, repo_type="model", visibility="private", exist_ok=False)
    else:
        if existing.private is not True:
            raise ValueError("Refusing to upload into a public repository")
        if any(x.rfilename not in FILES | {".gitattributes"} for x in existing.siblings):
            raise ValueError("Existing repository has unrelated content")
    ensure_private(api, repo_id)
    commit = api.upload_folder(
        repo_id=repo_id,
        repo_type="model",
        folder_path=str(folder),
        allow_patterns=sorted(FILES),
        commit_message="Archive experimental v1 adapter and negative results",
    )
    ensure_private(api, repo_id)
    record = {
        "repo_id": repo_id,
        "url": f"https://huggingface.co/{repo_id}",
        "revision": commit.oid,
        "private": True,
        "version": "v1-experimental",
        "adapter_sha256": ADAPTER_HASH,
        "files_sha256": validate_package(folder),
    }
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(record, indent=2))
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=Path("data/experiments/hf-release-v1"))
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--repo-name", default="mevzuat-rag-qwen25-1.5b-experimental")
    parser.add_argument("--record", type=Path, default=Path("data/experiments/hf-upload-v1.json"))
    args = parser.parse_args()
    if not args.package.exists():
        build_package(args.package)
    validate_package(args.package)
    if args.publish:
        print(json.dumps(publish(args.package, args.repo_name, args.record), indent=2))
    else:
        print(f"Validated private-release package: {args.package}")


if __name__ == "__main__":
    main()
