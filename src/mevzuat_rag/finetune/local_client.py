"""Opt-in MLX server client and fixed Ollama review for controlled experiments."""

from __future__ import annotations

from urllib.parse import urlparse

import requests

from mevzuat_rag.chat.clients import ChatClient, OllamaProtocolError
from mevzuat_rag.chat.generator import SYSTEM_PROMPT


class LocalMLXClient:
    def __init__(self, base_url: str, model: str, *, timeout: float = 180.0):
        url = urlparse(base_url)
        if (
            url.scheme != "http"
            or url.hostname not in {"localhost", "127.0.0.1", "::1"}
            or url.username
            or url.password
            or url.path not in {"", "/"}
            or url.query
            or url.fragment
        ):
            raise ValueError("Experiment inference must use a loopback HTTP server")
        self.base_url, self.model, self.timeout = base_url.rstrip("/"), model, timeout

    def model_name(self) -> str:
        return self.model

    def chat(self, system: str, user: str) -> str:
        response = requests.post(
            f"{self.base_url}/v1/chat/completions",
            json={
                # The official server binds its CLI adapter to this alias only.
                "model": "default_model",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0,
                "seed": 0,
                "max_tokens": 768,
                "stream": False,
            },
            timeout=self.timeout,
            allow_redirects=False,
        )
        response.raise_for_status()
        try:
            content = response.json()["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Empty/non-text response")
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise OllamaProtocolError("MLX returned an invalid completion") from exc
        return content.strip()


class FixedReviewerClient:
    """Adapt only answer generation; rewriting and verification stay fixed."""

    def __init__(self, generator: ChatClient, reviewer: ChatClient):
        self.generator, self.reviewer = generator, reviewer
        self.calls: list[dict] = []

    def model_name(self) -> str:
        return self.generator.model_name()

    def chat(self, system: str, user: str) -> str:
        client = self.generator if system == SYSTEM_PROMPT else self.reviewer
        output = client.chat(system, user)
        self.calls.append(
            {
                "system": system,
                "user": user,
                "response": output,
                "kind": "generation" if system == SYSTEM_PROMPT else "rewrite",
            }
        )
        return output

    def chat_json(self, system: str, user: str, *, schema: dict | None = None) -> str:
        output = self.reviewer.chat_json(system, user, schema=schema)
        self.calls.append({"system": system, "user": user, "response": output, "kind": "review"})
        return output
