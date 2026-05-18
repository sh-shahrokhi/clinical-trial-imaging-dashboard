from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "imaging.db"


def default_database_url() -> str:
    return f"sqlite:///{DEFAULT_DB_PATH.resolve().as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = default_database_url()
    api_base_url: str = "http://localhost:8000"


settings = Settings()
