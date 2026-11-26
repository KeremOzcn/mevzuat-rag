---
language:
- en
- tr
license: apache-2.0
library_name: mlx
base_model: mlx-community/Qwen2.5-1.5B-Instruct-4bit
base_model_relation: adapter
tags:
- lora
- mlx
- experimental
- retrieval-augmented-generation
- legal-research
---

# Mevzuat RAG — experimental adapter v1

**Experimental; not demonstrated to improve the application.** This adapter is
retained as a reproducible negative-result capstone experiment. It has not been
promoted to the application, whose separate default remains `qwen2.5:7b`.
Do not use it for legal decisions. It answers only from retrieved legislation;
its weights are not a source of current law. No human legal validation occurred.

## Exact model identity and provenance limit

- Runtime base: `mlx-community/Qwen2.5-1.5B-Instruct-4bit`.
- Required base revision: `8b403126fc14f14cfc99bb4cfa72ecbc129ea677`.
- Base `model.safetensors` SHA256:
  `0979f33d1bc58afcf696d13f57977644e7b11a6f0eec3e631d8e9463d18c0717`.
- Adapter SHA256:
  `86e0d1a438db88bd596a5bee1faf1db18d2bb7d6d418c76b8284d64c0523afd7`.
- Adapter size: 10,563,230 bytes; selected update: 24, exact validation loss 1.3871.

The community repository's YAML names `Qwen/Qwen2.5-1.5B` as its parent, while
its prose says it was converted from `Qwen/Qwen2.5-1.5B-Instruct`. Configuration
resembles Instruct, but this does not prove weight lineage. The conflict is
unresolved. The exact conversion revision and weight hash above are the supported
identity; this release does not claim independently verified Instruct ancestry.
The community card and both possible official Qwen 1.5B parents declare
Apache-2.0; the adapter is distributed under Apache-2.0. The included LICENSE is
the Apache-2.0 text from the pinned official Instruct candidate parent. See `huggingface-release-research.md` for
primary links and limitations. Base weights are deliberately not included.

## Load the adapter with MLX on Apple Silicon

Use an isolated Python 3.12 environment. `requirements-lock.txt` records the
training environment (MLX-LM 0.32.2, MLX 0.32.4). This is an **MLX LoRA adapter**,
not a PEFT/Transformers checkpoint or a merged model.

```bash
python3.12 -m venv .venv-mlx
source .venv-mlx/bin/activate
pip install -r requirements-lock.txt
hf auth login  # required to access this private adapter repository
```

Run the included `load_adapter.py` with the repository ID and **exact commit SHA**:

```bash
python load_adapter.py --repo YOUR_ACCOUNT/mevzuat-rag-qwen25-1.5b-experimental \
  --revision EXACT_ADAPTER_COMMIT_SHA
```

It downloads that adapter revision and the separately pinned base, checks both
weight hashes, reloads the adapter, and generates a real response to a small
source-grounded demonstration prompt. A returned response proves execution,
not support, publication approval or legal accuracy. The base's own tokenizer
and chat template are used. Use the original project's citation checks and
publication gate for a full pipeline; neither is embedded in this adapter.
`adapter_config.json` retains training paths as historical metadata; loading uses
the explicitly pinned base path passed to `mlx_lm.load` instead.

## Training and dataset provenance

Training ran locally on 8 November 2026 using Apple M5 Pro, 24 GiB unified memory,
MLX-LM 0.32.2 and MLX 0.32.4, isolated from app dependencies. No paid API or compute.
The dataset contains 24 train / 8 validation / 18 original fresh-test examples.
Targets were source-authored by Codex from the downloaded official consolidated
text of Statute 5809, with literal source spans, citation bindings, provenance and
separate agent source review. Human-review and legal-validation fields are empty.
No dataset is uploaded here. See `dataset.md` and `dataset-source-review.md`.

Training covers right-of-way articles 22–29, validation covers radio/domain
administration 35/38/43, and the original fresh test covers consumer/numbering/
continuity articles 31/32/34/47–49. All 27 golden target articles were excluded
from training and validation, including distractors. Related article variants and
follow-ups were grouped. Training used two source-anchored chunks; full-index
evaluation used six, a material distribution shift. Laws remain in RAG and the
source snapshot is not continuously refreshed.

Configuration: prompt-masked loss, seed 17, batch 1, last eight layers, LoRA
rank 8 / scale 16 / dropout 0, Adam lr 5e-5, gradient checkpointing, sequence limit
3072 (actual 887–1314). Pilot: 8 updates / 23.6 s / 2.85 GB peak MLX allocation.
Full run: 72 updates / 62.3 s / 2.86 GB / median 60.7 supervised-target tokens/s.
No training swap growth was observed, though substantial system swap pre-existed.
Each saved checkpoint was reloaded and scored on validation only; update 24 won
against updates 48 and 72. Training-time pre-update validation was not assigned
to later saved weights. `training-record.json` and `selection.json` retain details.

## Results, including adverse outcomes

Identical frozen retrieval, prompts, greedy decoding, seed 0, 768 output tokens,
fixed qwen2.5:7b reviewer, original fail-closed gate and one repair were used.
Generator and reviewer residency were staged after co-resident attempts swapped.
The larger 7B application's historical results are a separate reference.

| Outcome | Identical unadapted 1.5B base | Adapter v1 |
|---|---:|---:|
| Original fresh answerable publication | 0/14 | 1/14 |
| Regression answerable publication | 4/41 | 0/41 |
| Original fresh supported publication, agent review | 0/14 | 1/14 |
| Regression supported publication, agent review | 1/41 | 0/41 |
| Negative probes declined, final pipeline | 9/9 | 9/9 |
| Fresh unnecessary raw refusals | 0/14 | 6/14 |
| Fresh unsupported substantive drafts | 8 | 9 |
| Fresh supported substantive assertions | 9/17 assessable | 0/9 substantive |
| Fresh material missed qualifications | 4/13 assessable | 7/8 assessable |

The adapter's sole publication quoted Turkish evidence after repair rather than
providing a strong English explanation. Raw errors reversed negation, confused
actors and obligations, and over-refused despite retrieved evidence. One original
fresh case missed its expected article in retrieval. The gate also falsely
approved wrong base answers and rejected supported drafts; gate approval is not
legal accuracy. All final publications had mechanically valid citation bindings,
which does not validate claim meaning. Denominators differ when outputs refused
or were not assessable. See `comparison-report.json` and `lora-report.md`.

Agent source review is separate from the trained model and fixed reviewer, but is
**not human review, independent legal validation or legal ground truth**. Small
samples, known regression questions, synthetic/agent-authored targets, narrow
training coverage, unresolved base lineage, unknown pretraining contamination and
false verifier decisions prevent population accuracy or public-readiness claims.
The original tests are now regression sets and must not be reused as fresh
holdouts for future tuning. No public release or application promotion is justified
by these results.

## Reproduction and scope

The included `pilot.json`, `full.json` and `requirements-lock.txt` record the
training configuration. The project commands prepare reviewed local data, train,
reload every exact checkpoint, select by validation loss and stage paired
comparison; see `reproduction.md`. Dataset files, base weights, caches,
credentials, virtual environments and arbitrary local logs are excluded.
