from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator, ValidationInfo
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import dotenv_values

from . import PROJECT_ROOT


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra='allow')

    app_name: str = "GDE"
    environment: str = Field("development", env="ENVIRONMENT")

    debug: bool = False

    @field_validator("debug", mode="before")
    @classmethod
    def determine_debug_mode(cls, v: bool | None, vinfo: ValidationInfo) -> bool:
        if isinstance(v, bool):
            return v

        if vinfo.data.get("environment") == "development":
            return True

        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()
