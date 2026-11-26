"""Central application settings loaded from environment or backend/.env."""

from pathlib import Path

from pydantic import Field

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIRECTORY = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings with safe development defaults."""

    app_name: str = "Rolestep API"
    app_env: str = "development"
    debug: bool = False
    api_host: str = "127.0.0.1"
    api_port: int = 5184
    log_level: str = "info"
    db_server: str = "tcp:127.0.0.1,1434"
    db_name: str = "master"
    db_driver: str = "ODBC Driver 18 for SQL Server"
    db_trusted_connection: bool = True
    db_trust_server_certificate: bool = True
    auth_email_verification_token_hours: int = Field(default=24, ge=1, le=168)
    auth_password_min_length: int = Field(default=15, ge=15, le=128)
    auth_password_max_length: int = Field(default=128, ge=15, le=256)
    auth_argon2_time_cost: int = Field(default=3, ge=1, le=10)
    auth_argon2_memory_cost_kib: int = Field(default=65536, ge=19456, le=1048576)
    auth_argon2_parallelism: int = Field(default=4, ge=1, le=16)

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIRECTORY / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()
