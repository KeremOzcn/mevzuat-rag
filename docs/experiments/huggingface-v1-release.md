# Private adapter release — 9 November 2026

The original experimental adapter was uploaded to
[KeremOzcn/mevzuat-rag-qwen25-1.5b-experimental](https://huggingface.co/KeremOzcn/mevzuat-rag-qwen25-1.5b-experimental)
as a **private model repository**. Exact upload commit:
`5983f4ddcde05b4aac99edac2f9fc8ab8196ee3b`.
The authenticated account was discovered through Hugging Face, not assumed.
Authentication was entered locally by the user; no token was printed or copied.

The package contains only the selected adapter, reload configuration, Apache-2.0
license text, pinned loader, dependency/configuration records and relevant
experimental documentation. All 17 packaged files plus Hugging Face's
`.gitattributes` were listed remotely and every documented SHA256 matched after
downloading that exact commit into a separate directory. No datasets, base
weights, caches, credentials, virtual environments or arbitrary logs were uploaded.

- Staging package: `data/experiments/hf-release-v1-reviewed/`.
- Uploaded-file/revision record: `data/experiments/hf-upload-v1.json`.
- Separate download: `data/experiments/hf-verified/5983f4ddcde05b4aac99edac2f9fc8ab8196ee3b/`.
- Full remote-file and hash proof: `data/experiments/hf-v1-download-verification.json`.
- Actual downloaded-adapter inference: `data/experiments/hf-v1-inference-proof.json`.

The actual prompt asked which body makes the Authority's decisions from the
supplied `Kurumun karar organı Kuruldur` source. The adapter answered:

> The Authority's decision-making organ is the Kurum, which is the body of the institution.

This is incorrect (the source names the Board) and has no required citation.
The 0.578-second measured load/generation and 1.12 GB MLX peak prove execution,
not answer quality or publication approval. The original fail-closed application
gate was not invoked for this small loading smoke test. The response is retained
without post-processing or claims of improvement.

The uploaded model card documents both favorable and adverse original results,
training/data provenance, grouped reservations, exact base revision, unresolved
base-versus-Instruct origin metadata, limits and agent-versus-human review.
Both possible official 1.5B parents declare Apache-2.0; the exact community
conversion revision and weight SHA256 are the supported runtime identity.
See [primary-source research](huggingface-release-research.md).

Reproduce the download and real inference from this exact revision:

```bash
data/experiments/lora/.venv/bin/python experiments/huggingface/load_adapter.py \
  --repo KeremOzcn/mevzuat-rag-qwen25-1.5b-experimental \
  --revision 5983f4ddcde05b4aac99edac2f9fc8ab8196ee3b \
  --download-dir /tmp/mevzuat-adapter-v1-verification \
  --output /tmp/mevzuat-adapter-v1-inference.json
```

The repository remains private. This release is an archive of an experimental
adapter and negative results, not a public-readiness claim or application promotion.
