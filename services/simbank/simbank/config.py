from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BANNER = "SIMULATED BANK for demonstration"
# services/simbank: the database, key and .env stay here even when the API process hosts SimBank.
ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_prefix="SIMBANK_", extra="ignore")

    database_url: str = f"sqlite:///{(ROOT / 'simbank.db').as_posix()}"
    key_file: Path = ROOT / "keys" / "simbank.pem"  # created on first start, keep out of the repo
    key_id: str = "simbank-1"
    bank_id: str = "SIMBANK"
    ifsc_prefix: str = "SIMB"


@lru_cache
def get_settings() -> Settings:
    return Settings()
