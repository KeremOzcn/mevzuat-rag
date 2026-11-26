# Local MLX experiment: stack research

Researched on 8 November 2026 against upstream documentation, tagged source,
PyPI metadata, and Hugging Face model metadata. This document establishes
compatibility and a proposed execution path; it does not record a successful
local training run. Measured results belong in the experiment report.

## Model and license

Use `mlx-community/Qwen2.5-1.5B-Instruct-4bit`, pinned to
`8b403126fc14f14cfc99bb4cfa72ecbc129ea677`. The repository's single model
file is 868,628,559 bytes with SHA-256
`0979f33d1bc58afcf696d13f57977644e7b11a6f0eec3e631d8e9463d18c0717`.
These are download identity and size, not training-memory measurements.
[Hugging Face metadata](https://huggingface.co/api/models/mlx-community/Qwen2.5-1.5B-Instruct-4bit?blobs=true).

The pinned configuration identifies `qwen2`, 28 layers, 4-bit quantization,
group size 64, tied embeddings, and 32,768 positional embeddings.
[Pinned model configuration](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/raw/8b403126fc14f14cfc99bb4cfa72ecbc129ea677/config.json).

The conversion card states that the checkpoint comes from
`Qwen/Qwen2.5-1.5B-Instruct`, converted with MLX-LM 0.18.1. Its metadata
lists `base_model` as the non-Instruct name, so retain that provenance
inconsistency rather than silently rewriting it. The card declares Apache-2.0
and links the original Instruct license. This small checkpoint is a feasibility
choice, not an assertion that it matches the existing 7B application's quality.
[Conversion card](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/raw/8b403126fc14f14cfc99bb4cfa72ecbc129ea677/README.md),
[original license](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/blob/989aa7980e4cf806f80c7fef2b1adb7bc71aa306/LICENSE).

## Isolated stack and training interface

At research time PyPI and GitHub report MLX-LM 0.32.2. It requires Python
3.11 or later and, on Darwin, MLX at least 0.32.2; its Transformers requirement
is at least 5.7.0. Keep installation in a separate experiment virtual environment
and save the resolved package list. Do not add these packages to the app's
production dependencies.
[PyPI metadata](https://pypi.org/pypi/mlx-lm/0.32.2/json),
[release](https://github.com/ml-explore/mlx-lm/releases/tag/v0.32.2).

The tagged instructions explicitly support Qwen2 and automatically use QLoRA
when the base checkpoint is quantized. Local training uses `train.jsonl` and
optional `valid.jsonl`; evaluation uses `test.jsonl`. Chat records support a
`messages` list. `--mask-prompt` restricts loss to the last assistant message,
keeping retrieved legislation as input rather than a language-modeling target.
Extra provenance fields can accompany messages because the loader ignores
unknown fields.
[Tagged fine-tuning instructions](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/LORA.md),
[dataset implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tuner/datasets.py).

Valid configuration keys include `fine_tune_type: lora`, `num_layers`,
`batch_size`, `iters`, `val_batches`, `learning_rate`, `max_seq_length`,
`mask_prompt`, `grad_checkpoint`, `grad_accumulation_steps`, `save_every`,
`adapter_path`, `resume_adapter_file`, and `seed`. `lora_parameters` uses
`rank`, **`scale` rather than `alpha`**, `dropout`, and optional target `keys`.
A conservative starting point is batch 1, four final layers, rank 8, and
`self_attn.q_proj`/`self_attn.v_proj`. These are pilot settings, not measured
optimal hyperparameters. Use `report_to: null` for local-only logs.
[Tagged CLI/config source](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/lora.py),
[example configuration](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/examples/lora_config.yaml),
[LoRA layer conversion](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tuner/utils.py).

## Memory, metrics, and reload caveats

`max_seq_length` truncates long records. Measure tokenized examples before
training so that truncation cannot remove the supervised answer. Gradient
checkpointing trades compute for memory. The trainer reports training loss,
validation loss, tokens per second, and MLX peak allocation through callbacks;
this peak does not include all process or machine memory. Retain wall time,
RSS, and macOS swap measurements separately. Checkpoints contain adapter
weights, not a complete optimizer/RNG state for exact interrupted-run resumption.
[Tagged trainer](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tuner/trainer.py).

In 0.32.2 `lora.run()` replaces its `training_callback` argument with configured
reporting callbacks. A local metrics wrapper should call `train_model()` with
its callback after normal loading, rather than assume `run()` preserves it.
[CLI implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/lora.py),
[callback interface](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tuner/callbacks.py).

`mlx.core.set_memory_limit()` is an allocation guideline, **not a hard RAM or
swap cap**. It can use swap before allocation failure. Bound the pilot and
monitor swap growth; stop rather than increasing OS limits or unloading
unrelated user services. `set_wired_limit()` affects residency, not a complete
application-memory ceiling.
[MLX memory limit](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.set_memory_limit.html),
[MLX wired limit](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.set_wired_limit.html).

The saved adapter directory contains `adapter_config.json` and
`adapters.safetensors`. Real reload uses
`mlx_lm.load(local_model_path, adapter_path=adapter_directory)`. `load` also
accepts a model `revision` for pinned remote loads.
[Tagged load implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/utils.py).

Local HTTP serving accepts `--model`, `--adapter-path`, `--host`, and `--port`;
the default host is loopback. This offers an app integration path with a client
implementing the existing chat protocol while retaining the existing publication
gate and a fixed verifier. Establish real adapter inference before considering
the integration complete.
[Tagged server source](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/server.py).

Direct adapter inference avoids export. Although MLX-LM can fuse adapters, its
0.32.2 GGUF export explicitly permits only llama, mixtral, and mistral model
types, excluding this qwen2 checkpoint. An Ollama conversion is therefore not
the verified deployment path for this experiment.
[Tagged fuse implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/fuse.py).

## Reference commands

Run from the repository root. Dataset/config paths are examples; use the
experiment's actual prepared artifacts and measured settings.

```bash
uv venv data/lora/venv --python 3.12
uv pip install --python data/lora/venv/bin/python 'mlx-lm==0.32.2'
uv pip freeze --python data/lora/venv/bin/python > data/lora/versions.txt

# Pin/download the model with snapshot_download(revision=<hash>) first,
# then use that returned local snapshot path in the YAML config.
data/lora/venv/bin/mlx_lm.lora --config experiments/lora/pilot.yaml

# Prove saved-adapter inference in a fresh process before the longer run.
data/lora/venv/bin/mlx_lm.generate \
  --model /absolute/path/to/pinned/model \
  --adapter-path data/lora/pilot-adapter \
  --temp 0 --max-tokens 256 --prompt 'A source-grounded smoke-test prompt'

# Optional integration only; this command does not change the default app.
data/lora/venv/bin/mlx_lm.server \
  --model /absolute/path/to/pinned/model \
  --adapter-path data/lora/final-adapter \
  --host 127.0.0.1 --port 8082
```

For a fair base-versus-adapter comparison, run the same checkpoint, tokenizer,
retrieved passages, prompt, decoding settings and verifier in both arms. The
Qwen2.5 7B Ollama report is an additional application reference, not the matched
base model for the 1.5B adapter. Do not infer faithfulness from loss or from
the tuned model reviewing its own output.
