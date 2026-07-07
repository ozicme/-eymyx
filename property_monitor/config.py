from __future__ import annotations

import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _required(name: str) -> str:
    value = _env(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "Add it as a GitHub Actions repository secret."
        )
    return value


def _csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Config:
    openai_api_key: str
    openai_model: str
    reasoning_effort: str
    search_brief: str
    timezone: ZoneInfo
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    mail_to: list[str]
    mail_cc: list[str]
    mail_from_name: str
    subject_prefix: str
    dry_run: bool

    @classmethod
    def from_env(cls) -> "Config":
        timezone_name = _env("REPORT_TIMEZONE", "Asia/Seoul")
        try:
            timezone = ZoneInfo(timezone_name)
        except Exception as exc:
            raise RuntimeError(f"Invalid REPORT_TIMEZONE: {timezone_name}") from exc

        return cls(
            openai_api_key=_required("OPENAI_API_KEY"),
            openai_model=_env("OPENAI_MODEL", "gpt-5.5") or "gpt-5.5",
            reasoning_effort=_env("OPENAI_REASONING_EFFORT", "medium") or "medium",
            search_brief=_required("SEARCH_BRIEF"),
            timezone=timezone,
            smtp_host=_env("SMTP_HOST", "smtp.gmail.com") or "smtp.gmail.com",
            smtp_port=int(_env("SMTP_PORT", "587") or "587"),
            smtp_username=_required("SMTP_USERNAME"),
            smtp_password=_required("SMTP_PASSWORD"),
            mail_to=_csv(_required("MAIL_TO")),
            mail_cc=_csv(_env("MAIL_CC")),
            mail_from_name=_env("MAIL_FROM_NAME", "Daily Property Monitor") or "Daily Property Monitor",
            subject_prefix=_env("MAIL_SUBJECT_PREFIX", "[사옥 매물 리포트]") or "[사옥 매물 리포트]",
            dry_run=_env("DRY_RUN", "").lower() in {"1", "true", "yes", "y"},
        )
