from __future__ import annotations

from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/deaall"
    SECRET_KEY: str = "change-me-in-production"
    APIFY_API_TOKEN: str = ""
    APIFY_ACTOR_ID: str = ""
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8081",
        "http://localhost:19006",
        "*",
    ]


settings = Settings()
