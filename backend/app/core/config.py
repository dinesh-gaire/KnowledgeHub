from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "KnowledgeHub AI"
    log_level: str = "INFO"
    database_url: str = (
        "postgresql+psycopg://knowledgehub:knowledgehub@localhost:5432/knowledgehub"
    )

    gemini_api_key: str = ""
    embedding_model: str = "gemini-embedding-2"
    embedding_dimensions: int = 768

    llm_model: str = "gemini-3.8-flash"
    retrieval_k: int = 5  # chunks sent to the model
    history_limit: int = 6  # recent messages used to understand follow-ups
    max_context_chars: int = 30000  # document text sent for one research task
    agent_max_tool_calls: int = 5

    max_upload_mb: int = 10
    chunk_size: int = 1000
    chunk_overlap: int = 150
    chroma_dir: str = "data/chroma"
    upload_dir: str = "data/uploads"
    
    rate_limit_per_minute: int = 30  # 0 turns the limit off
    s3_bucket: str = ""  # empty means local file storage
    aws_region: str = "ap-south-1"


settings = Settings()