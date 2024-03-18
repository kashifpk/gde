from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator, ValidationInfo
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import dotenv_values

from . import PROJECT_ROOT


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra='allow')

    app_name: str = "GDE"
    environment: str = Field(..., env="ENVIRONMENT")
    website_base_url: str = Field(..., env="WEBSITE_BASE_URL")
    dev_js_server: str = Field("", env="DEV_JS_SERVER")
    static_url: str = Field(..., env="STATIC_URL")

    db_hosts: str = Field(..., env="DB_HOSTS")
    db_username: str = Field(..., env="DB_USERNAME")
    db_password: str = Field(..., env="DB_PASSWORD")
    db_name: str = Field(..., env="DB_NAME")

    debug: bool = False

    @field_validator("debug", mode="before")
    @classmethod
    def determine_debug_mode(cls, v: bool | None, vinfo: ValidationInfo) -> bool:
        if isinstance(v, bool):
            return v

        if vinfo.data["environment"] == "development":
            return True

        return False

    # Workflow executor related config
    broker_url: str = Field(..., env="broker_url")
    exchange: str = Field(..., env="exchange")
    exchange_type: str = Field(..., env="exchange_type")
    task_requests_queue: str = Field(..., env="task_requests_queue")
    task_request_routing_key: str = Field(..., env="task_request_routing_key")
    task_results_queue: str = Field(..., env="task_results_queue")
    task_result_routing_key: str = Field(..., env="task_result_routing_key")

    # celery related config
    task_serializer: str = Field("json", env="task_serializer")
    accept_content: str = Field("json", env="accept_content")
    result_compression: str = Field("bzip2", env="result_compression")
    task_compression: str = Field("bzip2", env="task_compression")
    worker_prefetch_multiplier: int = Field(1, env="worker_prefetch_multiplier")
    imports: list = Field(["we.worker"], env="imports")

    @field_validator("*", mode='before')
    @classmethod
    def use_testing_config(cls, v: Any, vinfo: ValidationInfo) -> Any:
        # settings.__class__.model_fields['db_name'].json_schema_extra
        if vinfo.data.get("environment", "") == "testing":
            if cls.model_fields[vinfo.field_name].json_schema_extra is None:
                return v

            env_var = cls.model_fields[vinfo.field_name].json_schema_extra.get("env", None)
            if env_var:
                testing_env_var = "testing_" + env_var
                env_file_values = dotenv_values(cls.model_config['env_file'])
                return env_file_values.get(testing_env_var, v)

        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
