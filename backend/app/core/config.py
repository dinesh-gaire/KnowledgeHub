from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "KnowledgeHub AI"
    log_level: str = "INFO"
    database_url: str = (
        "postgresql+psycopg://knowledgehub:knowledgehub@localhost:5432/knowledgehub"
    )


settings = Settings()