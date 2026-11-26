# Keep Ollama's matching binary, runners, and shared libraries together.
# Both pinned manifests provide linux/amd64 and linux/arm64 images.
FROM ghcr.io/astral-sh/uv:0.12.5@sha256:e85be844203885286c60ffad8a858d48afb6c5a5c237ca0e67f12e74b8f174b1 AS uv
FROM docker.io/ollama/ollama:0.40.15@sha256:0e59999e0e8f9fd4e704bd788a89b7e4cad399367fb1365f8c102ac662288761

# The pinned official Ollama image uses Ubuntu 24.04 (Python 3.12).
RUN apt-get -o Acquire::Retries=5 update \
    && apt-get -o Acquire::Retries=5 install -y --no-install-recommends python3.12 curl tini \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --non-unique --uid 1000 --create-home app \
    && install -d -o 1000 -g 1000 /app /app/data /models

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app

# These are all tracked files: a fresh clone needs no local data directory.
# LICENSE is required by the Hatch wheel metadata in pyproject.toml.
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable --python /usr/bin/python3.12
COPY corpus ./corpus
COPY scripts/container-entrypoint.sh ./scripts/container-entrypoint.sh
RUN chmod 755 scripts/container-entrypoint.sh \
    && sh -n scripts/container-entrypoint.sh

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    OLLAMA_HOST=127.0.0.1:11434 \
    OLLAMA_MODELS=/models \
    MEVZUAT_OLLAMA_URL=http://127.0.0.1:11434 \
    MEVZUAT_DATA_DIR=/app/data \
    MEVZUAT_EMBED_MODEL=bge-m3 \
    MEVZUAT_CHAT_MODEL=qwen2.5:7b

USER app
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --start-period=30m --retries=3 \
    CMD curl --fail --silent --max-time 3 http://127.0.0.1:7860/ >/dev/null || exit 1

# Downloads happen on first startup and are reusable through named volumes.
# tini forwards shutdown signals to the entire process group and reaps children.
ENTRYPOINT ["/usr/bin/tini", "-g", "--", "/app/scripts/container-entrypoint.sh"]
CMD []
