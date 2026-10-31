from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BANNER = "SIMULATED BANK for demonstration"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SIMBANK_", extra="ignore")

    database_url: str = "sqlite:///./simbank.db"
    key_file: Path = Path("./keys/simbank.pem")  # created on first start, keep out of the repo
    key_id: str = "simbank-1"
    bank_id: str = "SIMBANK"
    ifsc_prefix: str = "SIMB"


@lru_cache
def get_settings() -> Settings:
    return Settings()
