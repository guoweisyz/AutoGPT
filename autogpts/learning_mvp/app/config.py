from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    app_name: str = "Ability Driven Learning MVP"
    app_env: str = "dev"
    database_url: str = "sqlite:///./learning_mvp.db"
    auth_secret: str = Field("change-me-in-production", min_length=16)
    token_expire_minutes: int = 60 * 24

    class Config:
        env_file = ".env"
        env_prefix = "LEARNING_MVP_"


settings = Settings()
