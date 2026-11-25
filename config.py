from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    telegram_token: str
    openai_api_key: str
    debug: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
