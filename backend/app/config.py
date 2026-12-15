from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/docchat.db"
    index_dir: Path = Path("data/index")
    max_file_size_bytes: int = 10 * 1024 * 1024  # 10 MB
    max_page_count: int = 100
    chunk_size_tokens: int = 500
    chunk_overlap_tokens: int = 50

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
