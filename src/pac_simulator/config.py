from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PAC_SIM_", env_file=".env", extra="ignore")

    db_path: Path = Path("data/simulator.db")
    send_concurrency: int = 3
    request_timeout_s: int = 30


settings = Settings()
