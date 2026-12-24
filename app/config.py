import os
from pathlib import Path

from dotenv import dotenv_values
from dataclasses import dataclass, field


_local = dotenv_values(Path(__file__).resolve().parents[1] / ".env", interpolate=False)


def _csv_env(name: str) -> set[str]:
    return {v.strip() for v in os.getenv(name, "").split(",") if v.strip()}


@dataclass
class Settings:
    api_keys: set[str] = field(default_factory=lambda: _csv_env("APP_API_KEYS"))
    gemini_key: str | None = (os.getenv("GEMINI_API_KEY") or _local.get("GEMINI_API_KEY") or "").strip() or None
    judge_model: str = os.getenv("JUDGE_MODEL") or _local.get("JUDGE_MODEL") or "gemini-3.1-flash-lite"
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "100"))


settings = Settings()
