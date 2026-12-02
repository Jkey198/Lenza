"""Application settings loaded from environment / .env."""

from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MSK = ZoneInfo("Europe/Moscow")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./tenders.db"

    telegram_bot_token: str = ""
    # bot username without @, for t.me deep links on the site
    telegram_bot_username: str = ""

    # email: "console" logs messages (dev, tests), "smtp" sends them
    email_backend: str = "console"
    email_from: str = "Tenders <noreply@localhost>"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True
    # where "Нужна помощь специалиста" requests from the support page go
    team_email: str = "team@localhost"

    llm_provider: str = "fake"
    yandex_api_key: str = ""
    yandex_folder_id: str = ""
    yandex_model: str = "yandexgpt-lite/latest"
    gigachat_credentials: str = ""
    gigachat_scope: str = "GIGACHAT_API_PERS"
    gigachat_model: str = "GigaChat"
    gigachat_ca_bundle: str = ""

    eis_token: str = ""
    samples_dir: Path = Path("data/samples")
    profiles_dir: Path = Path("profiles")

    fetch_interval_minutes: int = 30
    digest_hour: int = 9
    web_base_url: str = "http://localhost:8000"
    summary_top_n: int = 10
    scheduler_enabled: bool = True

    demo_today: date | None = None

    @field_validator("demo_today", mode="before")
    @classmethod
    def _empty_date_is_none(cls, value: object) -> object:
        return value or None

    def now(self) -> datetime:
        """Current Moscow time, shifted to DEMO_TODAY when it is set."""
        real = datetime.now(MSK)
        if self.demo_today is None:
            return real
        return datetime.combine(self.demo_today, real.timetz())


@lru_cache
def get_settings() -> Settings:
    return Settings()
