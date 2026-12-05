from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET = "dev-insecure-secret-change-me"

# backend/ folder – relative paths are resolved against it, so the app works no matter where it is started from.
BACKEND_DIR = Path(__file__).resolve().parent.parent
_SQLITE_PREFIX = "sqlite:///"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "ShopKart"
    environment: str = "development"  # development | production
    # Local SQLite file (backend/ecommerce.db by default)
    database_url: str = f"{_SQLITE_PREFIX}ecommerce.db"

    secret_key: str = DEFAULT_SECRET
    access_token_expire_minutes: int = 60 * 24

    # Comma separated list of allowed origins
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    initial_wallet_balance: Decimal = Decimal("10000.00")
    max_topup_amount: Decimal = Decimal("100000.00")
    cod_max_amount: Decimal = Decimal("50000.00")

    upload_dir: str = "uploads"
    max_upload_size_mb: int = 5

    auth_rate_limit_per_minute: int = 20
    chat_rate_limit_per_minute: int = 40

    # Optional Google Gemini integration for the Kira assistant. Leave the key empty to run fully offline.
    gemini_api_key: str = Field(default="", repr=False)
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: float = 20.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @model_validator(mode="after")
    def _resolve_paths(self) -> "Settings":
        url = self.database_url
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg2://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        self.database_url = url
        if url.startswith(_SQLITE_PREFIX):
            db_path = url[len(_SQLITE_PREFIX):]
            if db_path and db_path != ":memory:" and not Path(db_path).is_absolute():
                self.database_url = _SQLITE_PREFIX + (BACKEND_DIR / db_path).resolve().as_posix()
        if not Path(self.upload_dir).is_absolute():
            self.upload_dir = str((BACKEND_DIR / self.upload_dir).resolve())
        return self

    @model_validator(mode="after")
    def _check_production_secret(self) -> "Settings":
        if self.is_production and (self.secret_key == DEFAULT_SECRET or len(self.secret_key) < 32):
            raise ValueError("SECRET_KEY must be set to a strong value (>= 32 chars) in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
