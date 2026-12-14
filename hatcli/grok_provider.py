"""Grok (xAI): API compatível com a da OpenAI."""

from __future__ import annotations

from .openai_provider import OpenAIProvider


class GrokProvider(OpenAIProvider):
    def __init__(self, config) -> None:
        super().__init__(config)
        self.base_url = config.xai_base_url.rstrip("/")

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.config.xai_api_key}", "Content-Type": "application/json"}
