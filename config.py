
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./reservations.db"
    telegram_token: str | None = None
    openai_api_key: str | None = None
    debug: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
