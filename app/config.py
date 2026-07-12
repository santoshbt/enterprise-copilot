"""
config.py
---------
One place where every environment variable your app needs gets
read, validated, and typed. Every other file imports `settings`
from here instead of touching os.environ directly.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- OpenAI ---
    openai_api_key: str
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o-mini"

    # --- Database ---
    database_url: str

    # --- Observability ---
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # --- App ---
    app_env: str = "development"

    class Config:
        env_file = ".env"
        case_sensitive = False


# Import this single object everywhere else:
#   from config import settings
#   settings.openai_api_key
settings = Settings()
