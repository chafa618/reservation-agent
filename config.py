from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./reservations.db"
    telegram_token: Optional[str] = None
    openai_api_key: Optional[str] = None
    debug: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
