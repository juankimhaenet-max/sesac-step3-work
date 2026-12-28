
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.dependencies import PROJECT_DIR


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")
    upstage_api_key: SecretStr | None = None


def load_settings() -> Settings:
    env_file = next(
        (directory / ".env" for directory in (PROJECT_DIR, *PROJECT_DIR.parents)
         if (directory / ".env").is_file()),
        None,
    )
    return Settings(_env_file=env_file, _env_file_encoding="utf-8")
