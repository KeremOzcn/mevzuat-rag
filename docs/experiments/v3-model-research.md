# Third-experiment model and decoding research

Checked on 10 November 2026. Scope: official model metadata/cards/licenses,
tagged MLX-LM source, installed isolated MLX-LM 0.32.2 / MLX 0.32.4 /
Transformers 5.22.2, and the current local generator/tokenizers. No model weights
were downloaded, converted, trained or evaluated for this research. Architecture
inspection is not a successful inference or memory-feasibility result.

## Recommended bounded candidate

Use the official `Qwen/Qwen3-4B-Instruct-2507`, pinned to
`cdbee75f17c01a7cc42f958dc650907174af0554`, as the first **validation-only**
candidate. The official card describes improved instruction following and
multilingual/long-context capabilities. Those are upstream claims, not evidence
of improved Turkish-legislation answering in this project. This checkpoint is
non-thinking only; it does not require `enable_thinking=False` or a manual
`<think>` prefix.
[Official card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/cdbee75f17c01a7cc42f958dc650907174af0554/README.md).

The pinned metadata/configuration identifies a dense `qwen3` model with 36
layers, hidden size 2560, 32 query heads, 8 KV heads, head dimension 128,
tied embeddings and a native 262,144-position configuration. The three BF16
weight files total **8,044,982,000 bytes**, approximately 7.49 GiB. That is
downloaded-weight size, not peak RAM.
[Pinned configuration](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/raw/cdbee75f17c01a7cc42f958dc650907174af0554/config.json),
[pinned blob metadata](https://huggingface.co/api/models/Qwen/Qwen3-4B-Instruct-2507/revision/cdbee75f17c01a7cc42f958dc650907174af0554?blobs=true).

| Official alternative | Verified revision | Assessment |
|---|---|---|
| `Qwen/Qwen3-4B` | `1cfa9a7208912126459214e8b04321603b3df60c` | Apache-2.0, same MLX architecture, hybrid thinking/instruction model. Requires its own template's `enable_thinking=False` for the comparable non-thinking arm. No clear reason to prefer its extra mode complexity over the dedicated July instruction model for this experiment. |
| `Qwen/Qwen2.5-3B-Instruct` | `aa8e72537993ba99e69dfaafa59ed015b17504d1` | Existing `qwen2` architecture supports its configuration, but the official checkpoint has the Qwen research license, not Apache-2.0. It permits non-commercial research/evaluation with redistribution/notice conditions; commercial use requires a separate license. It is not the preferred packaging choice. |

Sources: [official Qwen3-4B card](https://huggingface.co/Qwen/Qwen3-4B/blob/1cfa9a7208912126459214e8b04321603b3df60c/README.md),
[Qwen3-4B metadata](https://huggingface.co/api/models/Qwen/Qwen3-4B/revision/1cfa9a7208912126459214e8b04321603b3df60c),
[Qwen2.5-3B metadata](https://huggingface.co/api/models/Qwen/Qwen2.5-3B-Instruct/revision/aa8e72537993ba99e69dfaafa59ed015b17504d1),
[Qwen2.5-3B license](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/raw/aa8e72537993ba99e69dfaafa59ed015b17504d1/LICENSE).

## Compatibility and portable origin

The installed `mlx_lm.models.qwen3.ModelArgs.from_dict()` accepted the pinned
official configuration, and `_get_classes(config)` selected
`mlx_lm.models.qwen3.Model`. Tagged source implements its Q/K normalization,
head dimensions and rotary configuration. This establishes static architecture
compatibility; a fresh-process load and actual generation still need proving.
The vendor's MLX guide explicitly says it awaits a Qwen3 update, so the installed
implementation and exact card/config are stronger compatibility evidence here.
[MLX-LM 0.32.2 Qwen3 implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/models/qwen3.py),
[model dispatch](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/utils.py),
[vendor MLX guide](https://qwen.readthedocs.io/en/latest/run_locally/mlx-lm.html).

Download the pinned official snapshot, then pass its **local snapshot path** to
`mlx_lm.convert`, quantizing affine 4-bit/group-64. This avoids the previously
observed 0.32.2 remote-ID save-path resolution problem documented in
[the release research](huggingface-release-research.md). Retain upstream shard
hashes, generated model/tokenizer/config hashes, converter version and settings.
Compare the adapter with this exact converted unadapted base.
[Tagged conversion implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/convert.py).

```python
from huggingface_hub import snapshot_download
from mlx_lm import convert

source = snapshot_download(
    "Qwen/Qwen3-4B-Instruct-2507",
    revision="cdbee75f17c01a7cc42f958dc650907174af0554",
)
convert(
    hf_path=source,
    mlx_path="data/experiments/lora-v3/model-qwen3-4b-instruct-4bit",
    quantize=True,
    q_group_size=64,
    q_bits=4,
    q_mode="affine",
    trust_remote_code=False,
    upload_repo=None,
)
```

The command is a reproduction proposal, not an execution record. The output
directory must be new. No new dependency installation is needed merely to test
the existing supported architecture.

## Chat template, stops and decoding

The pinned Qwen3 instruction tokenizer uses ordinary ChatML role turns and
ends a generation prompt with `<|im_start|>assistant\n`; it contains no thinking
prefix. Its tokenizer EOS is `<|im_end|>` (151645), and its generation config
also stops on `<|endoftext|>` (151643). Keep the checkpoint's actual template;
do not substitute the hybrid Qwen3 thinking template.
[Pinned tokenizer](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/raw/cdbee75f17c01a7cc42f958dc650907174af0554/tokenizer_config.json),
[pinned generation config](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/raw/cdbee75f17c01a7cc42f958dc650907174af0554/generation_config.json),
[Qwen token/template concepts](https://qwen.readthedocs.io/en/latest/getting_started/concepts.html).

The official instruction card recommends temperature 0.7, top-p 0.8, top-k 20,
min-p 0. It suggests presence penalties between 0 and 2 for repetition, warning
that high values can mix languages or lower quality. Start with the recommended
sampling tuple and no penalty; a small penalty is a separate validation-only
ablation. Its general 16,384-output recommendation is not needed for concise
legal RAG answers; keep a bounded output budget and measure truncations.
[Official best practices](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507#best-practices).

In installed MLX-LM, `make_sampler(temp=0)` returns argmax immediately; top-p
and top-k have no effect in that branch. Repetition/presence penalties are
separate logits processors and are not activated simply by preserving a
`generation_config.json`. Their default history window is only 20 tokens;
record any changed window as well as the penalty value.
[Tagged sampling/penalty implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/sample_utils.py).

```python
from mlx_lm.sample_utils import make_sampler, make_logits_processors

sampler = make_sampler(temp=0.7, top_p=0.8, top_k=20, min_p=0.0)
# For a separately specified validation ablation only:
processors = make_logits_processors(
    presence_penalty=0.3,
    presence_context_size=256,
)
```

The 0.3/256 combination is an unmeasured trial setting, not an upstream optimum.
For the first recommended-sampling arm use an empty processor list. Use the
identical chosen sampler, penalties, seed, prompt and context in paired base and
adapter arms. A seed makes a specific run reproducible; one sampled seed does
not establish robustness.

## What the existing Qwen2.5 path actually shows

I inspected the current local tokenizer objects, without loading model weights:

- Legacy community model: ChatML role turns, assistant generation prefix,
  `bos_token=None`, `add_bos_token=False`, EOS set `{151645}`.
- Officially converted second-experiment model: same basic rendered ChatML
  structure and prefix, EOS set `{151643, 151645}`. Its current config SHA-256
  is `50a221780f3d0a08544721497bba4dfccaada164791d057143ebf613ced6530c`;
  tokenizer-config SHA-256 is
  `ee8f6d44bf2353e6d3686c3adaf70e1ccfe9e6ed6822d0ab2f28cafdd7754792`.
- For a representative system/user prompt in both local tokenizers,
  `apply_chat_template(tokenize=True, add_generation_prompt=True)` exactly
  equalled encoding the rendered prompt. No duplicate BOS or absent assistant
  prefix was observed in that check.

The official Qwen2.5 1.5B generation config specifies both stop IDs, temperature
0.7, top-p 0.8, top-k 20 and repetition penalty **1.1**. The existing
`src/mevzuat_rag/finetune/generate_batch.py` explicitly chooses greedy temperature
0 and supplies no logits processors. This confirms a decoding-policy difference
from the official preset. It does **not** prove it caused the failures.
[Pinned Qwen2.5 1.5B generation config](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/raw/989aa7980e4cf806f80c7fef2b1adb7bc71aa306/generation_config.json).

MLX `stream_generate` stops when a generated token is in the wrapper EOS set,
and reports `stop` versus `length`. The current local batch wrapper discards
that finish metadata by retaining only `generate()` text. Use streamed metadata
in the next diagnostic to distinguish actual EOS completion from reaching the
token cap. The string prompt is encoded once; the caller already applies the
chat template. No evidence here establishes an EOS/template root cause for v2.
[Tagged generation implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/generate.py).

The tokenizer wrapper copies and resets its detokenizer for each caller. A
simple stale-detokenizer explanation for repetition is therefore unsupported by
the inspected implementation. The legacy EOS set lacks the additional
end-of-document stop, but the v2 set includes it already; changing that alone
cannot be presented as a demonstrated fix for v2.
[Tagged tokenizer wrapper](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tokenizer_utils.py).

## Local memory and experiment boundaries

Four-bit weights plausibly fit the 24 GiB machine, but model-file size omits
KV cache, prefill, activations, optimizer and other application memory. From the
official 36-layer/8-KV-head/128-head-dimension configuration, an unquantized
16-bit KV cache alone is approximately
`2 * 36 * 8 * 128 * 2 = 147456` bytes per token: 1.125 GiB at 8192 tokens,
2.25 GiB at 16384, and 36 GiB at 262144. These are calculated tensor-storage
estimates, not measured process memory. The advertised full context is therefore
not a usable 24 GiB memory budget.
[Pinned configuration](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/raw/cdbee75f17c01a7cc42f958dc650907174af0554/config.json).

Use one model at a time, a short validation batch and fresh-process inference.
The existing 4 GiB allocation guideline/2 GiB wired setting may be too small
for this larger model plus the longest real contexts. Bound measured residency
instead of blindly inheriting it. MLX's allocation limit is not a hard RAM/swap
cap; continue swap sampling and stop on sustained growth. Retain the successful
reviewer unload-after-each-request behavior, unchanged review prompts/settings,
and the original gate. Do not load the generator and 7B reviewer concurrently.
[MLX memory-limit documentation](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.set_memory_limit.html).

First compare current 1.5B decoding policies and the 4B candidate on designated
validation examples only. Look for shorter completion without hallucinations,
explicit actors, retained exceptions/negation, proper English explanation and
source-bound citations; gate approval alone is insufficient. Model choice and
decoding selection can improve the baseline without proving any LoRA benefit.
Do not add training until the chosen unadapted base follows the task reasonably.

All previously inspected golden, old-fresh and v2-final questions are now
regressions. Freeze a new final article-group holdout, including variants and
follow-ups, **before** selecting v3 hyperparameters. Keep its articles out of
gradient updates and validation contexts while retaining them for final RAG
retrieval. Preserve prior reserved-article exclusions. Select any later adapter
checkpoint on exact saved-weight validation only, and compare against its own
identical base. Do not tune after final scoring or weaken the publication gate.
These are experiment-integrity constraints, not claims that a v3 run occurred.

## License and adapter-only packaging

The selected official July instruction checkpoint's pinned license is Apache-2.0.
Redistribution requires a license copy, retained applicable notices and prominent
modification notices. Record official origin, local quantization and adapter
changes explicitly. Keep any authorized Hub release private and adapter-only:
native MLX runtime files, exact base/conversion identity, lock/config, model card
and bounded evaluation documentation. No datasets or base weights need upload.
[Pinned Apache license](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/raw/cdbee75f17c01a7cc42f958dc650907174af0554/LICENSE).

Research-time small-file hashes for that exact official revision:

| File | SHA-256 |
|---|---|
| `config.json` | `5beea1a4a34c62782bfb2f911c606741a3bab8f92d80a118fa053c28af12e8ba` |
| `generation_config.json` | `835fffe355c9438e7a25be099b3fccaa98350b83451f9fd2d99512e74f1ade48` |
| `tokenizer_config.json` | `a62ff0a2472a0fa1b8eaabcb57c59b58afa42a22831dc141400b6e0cf2b65ce3` |
| `LICENSE` | `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e` |

The official shard SHA-256 values reported by the pinned Hub API are:
`75311d91bb08cf0b882913da464a1e722a31fb44db35208663487efb7a3d8ed6`,
`0b48adbb1f60e901153d91907ba11ce63bd4b8b584482e730f48808d055dfba1`,
and `7dd39ccca5e4de123c74c14af44c9bf2eb75df33b4614382af0134528e060d5d`
for shards 1–3 respectively. These were read from metadata, not verified against
downloaded weights in this research task.
