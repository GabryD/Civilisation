from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class OllamaConfig:
    base_url: str = "http://localhost:11434"
    model: str = "qwen2.5:7b"
    timeout: float = 120.0


class OllamaClient:
    def __init__(self, config: OllamaConfig | None = None):
        self.config = config or OllamaConfig()

    def is_available(self) -> bool:
        try:
            r = httpx.get(f"{self.config.base_url}/api/tags", timeout=5.0)
            return r.status_code == 200
        except httpx.HTTPError:
            return False

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"

        with httpx.Client(timeout=self.config.timeout) as client:
            r = client.post(f"{self.config.base_url}/api/chat", json=payload)
            r.raise_for_status()
            return r.json()["message"]["content"]
