
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./reservations.db"
    telegram_token: str | None = None
    openai_api_key: str | None = None
    debug: bool = True
    port: int = 8000
    admin_username: str = "admin"
    admin_password: str = "changeme"

    class Config:
        env_file = ".env"


settings = Settings()
