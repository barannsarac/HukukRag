"""Ollama'daki Qwen sohbet modeli."""

import httpx

from app.config import settings

CONTEXT_TOKENS = 8192  # 5 chunk + geçmiş + cevap buna sığmalı, sığmayanı Ollama sessizce keser
MAX_ANSWER_TOKENS = 700


class LlmError(Exception):
    pass


class ChatModel:
    def __init__(self, host: str = settings.ollama_host, model: str = settings.chat_model):
        self._url = f"{host.rstrip('/')}/api/chat"
        self.name = model

    def generate(self, messages: list[dict[str, str]]) -> str:
        body = {
            "model": self.name,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_ctx": CONTEXT_TOKENS, "num_predict": MAX_ANSWER_TOKENS},
        }
        try:
            response = httpx.post(self._url, json=body, timeout=300)
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            raise LlmError(f"Cevap üretilemedi: {error.response.text}") from error
        except httpx.HTTPError as error:
            raise LlmError(f"Ollama'ya ulaşılamadı ({self._url}): {error}") from error
        result = response.json()
        text = result["message"]["content"].strip()
        if result.get("done_reason") == "length" and "\n" in text:
            text = text.rsplit("\n", 1)[0].strip()  # Sınıra takılan cevabın yarım son satırı atılır
        return text
