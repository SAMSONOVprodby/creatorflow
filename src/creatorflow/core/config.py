from typing import Literal, Self
from urllib.parse import quote

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "CreatorFlow"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: Literal["development", "testing", "production"] = "development"

    db_host: str = "127.0.0.1"
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_user: str = "creatorflow"
    db_password: SecretStr = SecretStr("")
    db_name: str = "creatorflow"
    db_enabled: bool = False

    redis_host: str = "127.0.0.1"
    redis_port: int = Field(default=6379, ge=1, le=65535)
    redis_password: SecretStr = SecretStr("")
    redis_broker_db: int = Field(default=0, ge=0, le=15)
    redis_result_db: int = Field(default=1, ge=0, le=15)

    celery_task_soft_time_limit: int = Field(default=240, ge=1)
    celery_task_time_limit: int = Field(default=300, ge=1)
    celery_worker_prefetch_multiplier: int = Field(default=1, ge=1)
    celery_task_acks_late: bool = False
    celery_task_reject_on_worker_lost: bool = False

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    @property
    def redis_broker_url(self) -> str:
        return self._build_redis_url(self.redis_broker_db)

    @property
    def redis_result_backend_url(self) -> str:
        return self._build_redis_url(self.redis_result_db)

    def _build_redis_url(self, database: int) -> str:
        if self.redis_password.get_secret_value():
            redis_password = quote(self.redis_password.get_secret_value(), safe="")
            return f"redis://:{redis_password}@{self.redis_host}:{self.redis_port}/{database}"
        return f"redis://{self.redis_host}:{self.redis_port}/{database}"

    @model_validator(mode="after")
    def check_celery_task_time_limit(self) -> Self:
        if self.celery_task_time_limit <= self.celery_task_soft_time_limit:
            raise ValueError(
                "celery_task_time_limit must be greater than celery_task_soft_time_limit"
            )
        return self
