import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

DISCLAIMER = (
    "본 내용은 일반적인 시장·펀드 설명 및 상담 참고용이며, "
    "투자 권유·수익 보장·매매 지시가 아닙니다. "
    "투자 결정은 고객 본인의 판단과 책임입니다."
)

BASE_DIR = Path(__file__).resolve().parent.parent
DOTENV_PATH = BASE_DIR / ".env"
if DOTENV_PATH.exists():
    load_dotenv(DOTENV_PATH, override=True)
STORAGE_DIR = BASE_DIR / "storage"
SAMPLES_DIR = BASE_DIR.parent / "samples"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    sms_provider: str = "textbelt"
    textbelt_api_key: str = "textbelt"
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    database_url: str = f"sqlite:///{str(BASE_DIR / 'db.sqlite3')}"
    link_expire_hours: int = 72
    base_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"


settings = Settings()
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
