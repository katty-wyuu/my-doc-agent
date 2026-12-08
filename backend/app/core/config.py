from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+asyncpg://paperplane:paperplane@127.0.0.1:54329/paperplane"
    app_origin: str = "http://127.0.0.1:5173"
    secure_cookies: bool = False
    upload_dir: Path = Path("uploads")
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    ai_model: str = ""
    ai_encryption_key: str = ""
    ai_key_file: Path = Path(__file__).resolve().parents[2] / "data" / "ai.key"


settings = Settings()
