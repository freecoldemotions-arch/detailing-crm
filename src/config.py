from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env.dev", env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = Field(...)
    database_url_test: str = Field(...)
    secret_key: str = Field(..., min_length=32)
    session_lifetime_days: int = 7
    sentry_dsn: str = ""
    log_level: str = "INFO"
    log_file_path: str = "./logs/app.log"
    debug: bool = False
    allowed_hosts: str = "localhost"


settings = Settings()
