from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

ROOT_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Application Settings
    ENVIRONMENT: str = "development"
    DATA_DIR: str = ".data"
    CORS_ORIGINS: str = "*"

    # LLM Settings
    LLM_PROVIDER: str = "mistral"
    MODEL_NAME: str = "ministral-8b-latest"
    MISTRAL_API_KEY: str = ""
    MISTRAL_BASE_URL: str = "https://api.mistral.ai/v1"
    GROQ_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 4096
    LLM_TIMEOUT_SECONDS: int = 120

    # Supabase & Database Settings
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    DATABASE_URL: str = ""

    # Execution Sandbox Settings
    EXECUTION_MODE: str = "docker"  # "docker" or "local"
    SANDBOX_IMAGE: str = "ai-swe-sandbox:latest"
    EXECUTION_TIMEOUT_SECONDS: int = 90
    EXECUTION_MEMORY_MB: int = 512
    EXECUTION_CPUS: float = 1.0
    SANDBOX_NETWORK: str = "none"

    # RAG Settings
    EMBEDDING_MODEL: str = "mistral-embed"
    RAG_CHUNK_SIZE: int = 800
    RAG_CHUNK_OVERLAP: int = 120
    RAG_TOP_K: int = 5

    # Self-Healing Agent Settings
    MAX_REPAIR_ITERATIONS: int = 3

    @property
    def data_path(self) -> Path:
        path = ROOT_DIR / self.DATA_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def runs_path(self) -> Path:
        path = self.data_path / "runs"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def models_path(self) -> Path:
        path = self.data_path / "models"
        path.mkdir(parents=True, exist_ok=True)
        return path

settings = Settings()
