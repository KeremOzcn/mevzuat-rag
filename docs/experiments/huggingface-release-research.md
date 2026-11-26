# Private adapter release research

Checked on 9 November 2026 against official Hub documentation, pinned model
files, MLX-LM 0.32.2 source, and the installed isolated experiment environment.
This note records research, not an upload or inference result.

## Exact first-experiment identity and provenance

The release must identify its actual quantized parent as
`mlx-community/Qwen2.5-1.5B-Instruct-4bit` at
`8b403126fc14f14cfc99bb4cfa72ecbc129ea677`, rather than substitute another
checkpoint with a similar name. The pinned card's YAML names
`Qwen/Qwen2.5-1.5B`; its prose says conversion from
`Qwen/Qwen2.5-1.5B-Instruct` using MLX-LM 0.18.1. That inconsistency remains
in the pinned files and API metadata. It is not resolved by a repository title.
[Pinned conversion card](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/raw/8b403126fc14f14cfc99bb4cfa72ecbc129ea677/README.md),
[pinned API response](https://huggingface.co/api/models/mlx-community/Qwen2.5-1.5B-Instruct-4bit/revision/8b403126fc14f14cfc99bb4cfa72ecbc129ea677).

The converted configuration has `eos_token_id=151645`, matching the official
Instruct configuration. The official non-Instruct configuration instead has
`eos_token_id=151643`. This is configuration evidence consistent with Instruct;
it does **not** demonstrate numerical lineage of the converted weights.
The verified reproduction claim is attachment to the exact pinned conversion,
with unresolved upstream base-versus-Instruct metadata disclosed.
[Conversion configuration](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/raw/8b403126fc14f14cfc99bb4cfa72ecbc129ea677/config.json),
[official Instruct configuration](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/raw/989aa7980e4cf806f80c7fef2b1adb7bc71aa306/config.json),
[official base configuration](https://huggingface.co/Qwen/Qwen2.5-1.5B/raw/8faed761d45a263340a0528343f099c05c9a4323/config.json).

Both candidate official **1.5B** parents expose Apache-2.0 licenses, and the
converted card declares Apache-2.0. This specific ambiguity does not introduce
a difference between those two checked licenses. Retain a copy of the license,
upstream attribution, and a notice describing the new adapter and its training.
This is a source/license check, not legal advice or proof of upstream lineage.
[Pinned Instruct license](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/raw/989aa7980e4cf806f80c7fef2b1adb7bc71aa306/LICENSE),
[pinned base license](https://huggingface.co/Qwen/Qwen2.5-1.5B/raw/8faed761d45a263340a0528343f099c05c9a4323/LICENSE).

## Required MLX adapter package

MLX-LM 0.32.2 reads `adapter_config.json` and `adapters.safetensors` from a
local adapter directory. Its adapter loader needs `num_layers`,
`lora_parameters` (including `rank`, `scale`, and `dropout`) and the
fine-tuning type. It reconstructs adapter layers and checks supplied tensor
names/shapes. The original training config can be retained, but local `model`
and `data` strings in it are historical paths, not a portable base download
mechanism. Do not describe this native MLX format as a PEFT adapter.
[Tagged adapter loader](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tuner/utils.py#L114-L162).

The base supplies its own model configuration and tokenizer. Download an exact
adapter revision separately and pass its local directory as `adapter_path`.
`mlx_lm.load` accepts a `revision` for the base, but does not independently
resolve a Hub adapter ID/revision. It defaults to `trust_remote_code=False`.
No base weights or tokenizer copy is required in the adapter repository.
[Tagged model loader](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/utils.py#L597-L652).

A useful allowlisted release contains those two runtime files, `README.md`,
`LICENSE`, attribution/changes notice, a base identity/hash record, dependency
lock, training configuration, and aggregate evaluation/limitations documents.
The card should distinguish experiment completion from quality improvement,
and distinguish mechanical checks, agent source review, and human review.
The Hub renders `README.md` with YAML metadata as the model card and recommends
training data, evaluation, parameters, uses and limitations there.
[Model-card documentation](https://huggingface.co/docs/hub/model-cards).

## Private upload and revision verification

Use the locally authenticated identity from `HfApi().whoami()` and expose only
the account name needed for the repository path. If missing, the documented
local `hf auth login` flow performs authentication without putting a token in
chat or source files. SDK calls default to the local saved credential.
[Authentication guide](https://huggingface.co/docs/huggingface_hub/quick-start#authentication),
[HfApi reference](https://huggingface.co/docs/huggingface_hub/package_reference/hf_api).

Create a model repository explicitly with `visibility="private"`. The installed
Hub 2.4.0 signature supports this and also the older `private` argument. Check
existing repository visibility before any write; creating with `exist_ok=True`
does not itself prove an already existing repository is private. Inspect the
returned repository metadata again after uploading.
[Repository creation and visibility](https://huggingface.co/docs/huggingface_hub/guides/repository).

Use an explicit file allowlist or `create_commit` operations to upload the
prepared package. Record the returned full commit OID. A model Hub commit is
separate from the GitHub working tree and does not require staging or committing
the project. The upload documentation describes HTTP operations and inclusion
filters; do not upload the experiment directory wholesale.
[Upload guide](https://huggingface.co/docs/huggingface_hub/guides/upload).

Download that full OID with `snapshot_download(revision=..., local_dir=...)`
into a new directory, then verify package hashes and perform actual adapter
generation in a fresh MLX process. The download guide supports exact revisions,
file filters and independent local directories. A valid download/hash check is
distinct from a successful adapter inference check.
[Download guide](https://huggingface.co/docs/huggingface_hub/guides/download).

## Option for a separately identified second experiment

The official `Qwen/Qwen2.5-1.5B-Instruct` revision returned by the API today is
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. If changing the base, convert that
exact official checkpoint locally and record resulting file hashes. This
establishes a new, auditable origin; it does not resolve the old conversion's
lineage or make the new baseline interchangeable with the old one.
[Official model metadata](https://huggingface.co/api/models/Qwen/Qwen2.5-1.5B-Instruct),
[pinned official card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/blob/989aa7980e4cf806f80c7fef2b1adb7bc71aa306/README.md).

The installed `mlx_lm.convert` Python signature was inspected and matches the
tagged source. It supports `revision`, 4-bit affine quantization and group size
64. Its CLI parser in 0.32.2 has no revision option, so use the Python API (or
an already pinned local snapshot). The output path must not already exist;
no upload occurs unless `upload_repo` is supplied.
[Tagged conversion implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/convert.py#L79-L164).

```bash
data/experiments/lora/.venv/bin/python - <<'PY'
from mlx_lm import convert

convert(
    hf_path="Qwen/Qwen2.5-1.5B-Instruct",
    revision="989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
    mlx_path="data/experiments/lora-v2/model-official-instruct-4bit",
    quantize=True,
    q_group_size=64,
    q_bits=4,
    q_mode="affine",
    trust_remote_code=False,
    upload_repo=None,
)
PY
```

### Local conversion path correction

The parent implementation subsequently encountered an actual 0.32.2 conversion
failure with the remote-ID form above: initial loading honors `revision`, but
the later `utils.save` path resolves the original remote ID again with
`local_files_only=True` and no revision. It can fail when the pinned snapshot
exists but a default-branch snapshot does not. Therefore the reproduction path
should download the exact official snapshot first, then pass that **local
snapshot path** as `hf_path` to `convert`. This avoids the second unpinned
resolution. The Python API's accepted revision parameter alone was insufficient
to establish an executable conversion in that cache state.
[Tagged save implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/utils.py),
[tagged conversion save call](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/convert.py#L155-L161).

```python
from huggingface_hub import snapshot_download
from mlx_lm import convert

snapshot = snapshot_download(
    "Qwen/Qwen2.5-1.5B-Instruct",
    revision="989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
)
convert(
    hf_path=snapshot,
    mlx_path="data/experiments/lora-v2/model-official-instruct-4bit",
    quantize=True,
    q_group_size=64,
    q_bits=4,
    q_mode="affine",
    trust_remote_code=False,
    upload_repo=None,
)
```

The first command above is a researched option, **not a record that conversion ran**.
Compare any second adapter against the identical newly converted unadapted
base. Preserve the first experiment, its uploaded revision and the separate
7B application reference. Conversion memory and adapter evaluation still need
local measurements.
