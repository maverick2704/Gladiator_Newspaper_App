from pathlib import Path

from pydantic import PositiveInt, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class DatabasePaths(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / "backend/.env", extra="ignore", hide_input_in_errors=True
    )
    auth_db_path: Path = Path("cleaned_data/auth.db")
    newspaper_db_path: Path = Path("cleaned_data/newspaper.db")

    @field_validator("auth_db_path", "newspaper_db_path")
    @classmethod
    def absolute_path(cls, path: Path) -> Path:
        return (ROOT / path).resolve()


class Settings(DatabasePaths):
    jwt_secret: SecretStr = SecretStr("")
    jwt_expire_minutes: PositiveInt = 60
    cookie_secure: bool = False
    vite_origin: str = "http://localhost:5173"

    @field_validator("jwt_secret")
    @classmethod
    def require_secret(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("JWT_SECRET must be set in backend/.env or the environment")
        return value
