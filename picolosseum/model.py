"""Minimal Ollama client using only the standard library."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

DEFAULT_MODEL = "qwen2.5:1.5b"
DEFAULT_URL = "http://127.0.0.1:11434"
MAX_REPLY_TOKENS = 100
TEMPERATURE = 0.7
TIMEOUT_SECONDS = 180


class ModelError(RuntimeError):
    """Ollama could not answer."""


class Ollama:
    def __init__(self, model: str = DEFAULT_MODEL, url: str | None = None):
        self.model = model
        self.url = (url or os.environ.get("PICOLOSSEUM_OLLAMA_URL") or DEFAULT_URL).rstrip("/")

    def ask(self, system: str, user: str, seed: int) -> str:
        body = {
            "model": self.model,
            "stream": False,
            "keep_alive": "10m",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {
                "seed": seed,
                "temperature": TEMPERATURE,
                "num_predict": MAX_REPLY_TOKENS,
                "num_ctx": 2048,
            },
        }
        request = urllib.request.Request(
            f"{self.url}/api/chat",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.load(response)["message"]["content"]
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:200]
            raise ModelError(f"Ollama said {error.code}: {detail}") from error
        except (OSError, KeyError, ValueError) as error:
            raise ModelError(f"No usable answer from Ollama at {self.url}: {error}") from error
