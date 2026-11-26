#!/bin/sh
# Prepare a fresh clone, then supervise the local Ollama and Gradio processes.
set -eu

export OLLAMA_HOST=127.0.0.1:11434
export MEVZUAT_OLLAMA_URL=http://127.0.0.1:11434
export OLLAMA_MODELS="${OLLAMA_MODELS:-/models}"
export MEVZUAT_EMBED_MODEL="${MEVZUAT_EMBED_MODEL:-bge-m3}"
export MEVZUAT_CHAT_MODEL="${MEVZUAT_CHAT_MODEL:-qwen2.5:7b}"
data_dir="${MEVZUAT_DATA_DIR:-/app/data}"
ollama_pid=
child_pid=

cleanup() {
    trap - EXIT INT TERM
    for pid in "$child_pid" "$ollama_pid"; do
        if [ -n "$pid" ]; then
            kill "$pid" 2>/dev/null || :
            wait "$pid" 2>/dev/null || :
        fi
    done
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Waiting on a background child lets the shell handle shutdown during a download.
run_stage() {
    "$@" &
    child_pid=$!
    wait "$child_pid"
    child_pid=
}

mkdir -p "$data_dir" "$OLLAMA_MODELS"
ollama serve &
ollama_pid=$!

attempt=0
until curl --fail --silent --max-time 2 "$MEVZUAT_OLLAMA_URL/api/tags" >/dev/null; do
    if ! kill -0 "$ollama_pid" 2>/dev/null; then
        echo 'Ollama exited before becoming ready.' >&2
        exit 1
    fi
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 60 ]; then
        echo 'Ollama did not become ready within the startup retry limit.' >&2
        exit 1
    fi
    sleep 1
done

for model in "$MEVZUAT_EMBED_MODEL" "$MEVZUAT_CHAT_MODEL"; do
    if ! ollama show "$model" >/dev/null 2>&1; then
        echo "Downloading model: $model"
        run_stage ollama pull "$model"
    fi
done

echo 'Checking embedding and generation models…'
run_stage python -c '
import os
import requests

base_url = os.environ["MEVZUAT_OLLAMA_URL"]
checks = [
    ("embed", {"model": os.environ["MEVZUAT_EMBED_MODEL"], "input": ["ready"], "keep_alive": 0}),
    ("generate", {"model": os.environ["MEVZUAT_CHAT_MODEL"], "prompt": "Ready", "stream": False,
                  "options": {"num_predict": 1, "num_ctx": 16384}, "keep_alive": 0}),
]
for endpoint, payload in checks:
    response = requests.post(f"{base_url}/api/{endpoint}", json=payload, timeout=300)
    response.raise_for_status()
    result = response.json()
    if result.get("error"):
        raise RuntimeError(result["error"])
    if endpoint == "embed" and not (result.get("embeddings") and result["embeddings"][0]):
        raise RuntimeError("Embedding readiness check returned no vector")
    if endpoint == "generate" and result.get("done") is not True:
        raise RuntimeError("Generation readiness check did not complete")
'

echo 'Preparing official statute PDFs and chunks (cached PDFs are reused)…'
run_stage python -m mevzuat_rag.ingest all --manifest /app/corpus/manifest.json --data-dir "$data_dir"
echo 'Synchronizing the vector index…'
run_stage python -m mevzuat_rag.indexing --chunks-dir "$data_dir/chunks" --index-dir "$data_dir/index"

python -m mevzuat_rag.app --data-dir "$data_dir" --host 0.0.0.0 --port 7860 "$@" &
child_pid=$!
while kill -0 "$child_pid" 2>/dev/null; do
    if ! kill -0 "$ollama_pid" 2>/dev/null; then
        echo 'Ollama exited while the application was running.' >&2
        exit 1
    fi
    sleep 1
done
# Preserve the application's exit status; the EXIT trap also stops Ollama.
wait "$child_pid"
