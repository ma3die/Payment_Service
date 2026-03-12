import logging
import uuid
from pathlib import Path

from dotenv import load_dotenv
from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

from logger_config import make_logger

load_dotenv()
BASE_DIR: Path = Path(__file__).parent


class CustomBaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        validate_default=False,
        case_sensitive=False,
        env_file=".env",
        extra="allow"
    )


class ApiV1Prefix(CustomBaseSettings):
    prefix: str = "/api/v1"


class ApiPrefix(CustomBaseSettings):
    v1: ApiV1Prefix = ApiV1Prefix()


class BaseAppSettings(CustomBaseSettings):
    BASE_API_URL: str = "http://127.0.0.1:8001/api/v1"
    BASE_URL: str = "http://127.0.0.1:8001"
    ENVIRONMENT: str = "local"
    LOGGER_LEVEL: str = "DEBUG"
    OPENAPI_URL: str = "/openapi.json"
    PROJECT_DESCRIPTION: str = "project"
    PROJECT_NAME: str = "payment_service"
    TIMEZONE: str = "Europe/Moscow"


class RunSettings(CustomBaseSettings):
    RUN_BASE_HOST: str = "127.0.0.1"
    RUN_BASE_PORT: int = 8001
    RELOAD: bool = False


class LoggerSettings(CustomBaseSettings):
    SEND_LOGS: bool = False
    SEND_ERRORS: bool = False
    LOG_DELAY: int = 0.3


class DatabaseSettings(CustomBaseSettings):
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "payment_service_db"

    MAX_RECURSION_LEVEL: int = 2

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}"
            f":{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


class BankSettings(CustomBaseSettings):
    BASE_URL: str = "https://bank.api"
    TIMEOUT: int = 5


class Settings(CustomBaseSettings):
    api: ApiPrefix = ApiPrefix()
    run: RunSettings = RunSettings()
    app: BaseAppSettings = BaseAppSettings()
    log: LoggerSettings = LoggerSettings()
    db: DatabaseSettings = DatabaseSettings()
    bank: BankSettings = BankSettings()


# Files:
LOGS_DIR: Path = BASE_DIR / "logs"

settings = Settings()

# Logger #
log_level: str = settings.app.LOGGER_LEVEL

logger: logging.Logger = make_logger(
    logger_name="monitoring",
    level=log_level,
    base_logger_dir=LOGS_DIR,
)

ModelIDType = uuid.UUID
DB_NAMING_CONVENTION = {
    "all_column_names": lambda constraint, table: "_".join([column.name for column in constraint.columns.values()]),
    "ix": "ix__%(table_name)s__%(all_column_names)s",
    "uq": "uq__%(table_name)s__%(all_column_names)s",
    "ck": "ck__%(table_name)s__%(constraint_name)s",
    "fk": "fk__%(table_name)s__%(all_column_names)s__%(referred_table_name)s",
    "pk": "pk__%(table_name)s",
}
