from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./fdrsetu.db"
    vault_dir: Path = Path("./vault")
    vault_key: str = Field(default="", description="32 bytes, base64")
    jwt_secret: str = ""
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    cookie_secure: bool = True
    aicte_signing_key_file: Path | None = None
    aicte_key_id: str = "aicte-1"
    simbank_url: str = "http://localhost:8001"
    simbank_bank_id: str = "SIMBANK"
    web_origin: str = "http://localhost:5173"
    upload_max_mb: int = 20
    upload_max_pages: int = 30
    ocr_langs: str = "en"  # Devanagari rec model not wired yet, see pipeline/ocr.py
    rate_limit_enabled: bool = True
    log_level: str = "INFO"
    backup_dir: Path = Path("./backups")
    backup_keep: int = 7

    # Pipeline thresholds (DESIGN DEFAULT, tuned on synthetic tests).
    critical_confidence_min: float = 0.85
    name_match_min: int = 90
    name_review_min: int = 75
    text_similarity_flag: float = 0.85
    phash_max_distance: int = 6
    duplicate_scan_limit: int = 2000
    date_tenure_margin_days: int = 31


@lru_cache
def get_settings() -> Settings:
    return Settings()
