"""Provider-agnostic LLM and embedding clients (ADR-0004).

The default provider is a local Ollama server — chat generation via
qwen2.5:7b, embeddings via bge-m3, both at zero API cost. The protocols
below are the seam where a hosted API provider can be added later as a
configuration change, not a rewrite.
"""

from __future__ import annotations

import os
from typing import Protocol

import requests

OLLAMA_BASE_URL = os.environ.get("MEVZUAT_OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL = os.environ.get("MEVZUAT_CHAT_MODEL", "qwen2.5:7b")
EMBED_MODEL = os.environ.get("MEVZUAT_EMBED_MODEL", "bge-m3")
_EMBED_BATCH = 32


class ChatClient(Protocol):
    """A minimal chat-completion interface."""

    def chat(self, system: str, user: str) -> str: ...

    def model_name(self) -> str: ...


class EmbeddingClient(Protocol):
    """A minimal embedding interface."""

    def embed(self, texts: list[str]) -> list[list[float]]: ...

    def model_name(self) -> str: ...


class OllamaClient:
    """Ollama-backed implementation of both protocols."""

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        chat_model: str = CHAT_MODEL,
        embed_model: str = EMBED_MODEL,
        timeout: float = 120.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._chat_model = chat_model
        self._embed_model = embed_model
        self._timeout = timeout

    def model_name(self) -> str:
        return self._chat_model

    def embed_model_name(self) -> str:
        return self._embed_model

    def chat(self, system: str, user: str) -> str:
        payload = {
            "model": self._chat_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": {"temperature": 0.1, "num_ctx": 8192},
        }
        response = requests.post(f"{self._base_url}/api/chat", json=payload, timeout=self._timeout)
        response.raise_for_status()
        return response.json()["message"]["content"].strip()

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), _EMBED_BATCH):
            batch = texts[start : start + _EMBED_BATCH]
            response = requests.post(
                f"{self._base_url}/api/embed",
                json={"model": self._embed_model, "input": batch},
                timeout=self._timeout,
            )
            response.raise_for_status()
            vectors.extend(response.json()["embeddings"])
        return vectors
