"""Ayarlar. Değerler proje kökündeki .env dosyasından okunur (bkz. .env.example)."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_api_key: str = ""
    qdrant_collection: str = "hukuk_chunks"

    ollama_host: str = "http://127.0.0.1:11434"
    embed_model: str = "qwen3-embedding:0.6b"
    chat_model: str = "qwen3.5:4b"

    # Modele en çok bu kadar chunk ve toplamda bu kadar karakter verilir
    rag_top_k: int = 12
    rag_context_chars: int = 8000


settings = Settings()
