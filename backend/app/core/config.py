import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AIOS - Artificial Intelligence Operating System"
    ENV: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"

    # Security
    JWT_SECRET_KEY: str = "aios_super_secret_jwt_key_change_in_production_32bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # LLM Routing
    PRIMARY_LLM_PROVIDER: str = "mock"  # Options: omni_router, openai, mock
    OMNIROUTER_API_URL: str = "https://api.omnirouter.ai/v1"
    OMNIROUTER_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # Database & Storage
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/aios_db"

    # Automation
    N8N_WEBHOOK_URL: str = "http://localhost:5678/webhook"
    N8N_API_KEY: str = ""

    # Root Path References
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    PROMPT_TEMPLATES_DIR: Path = BASE_DIR / "prompts"

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parent.parent.parent / "config" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
