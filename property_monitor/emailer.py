from __future__ import annotations

import smtplib
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr

from .config import Config


def build_message(
    config: Config,
    subject: str,
    report_body: str,
    generated_at: datetime,
    history_warning: str | None = None,
) -> EmailMessage:
    sender = formataddr((config.mail_from_name, config.smtp_username))
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(config.mail_to)
    if config.mail_cc:
        msg["Cc"] = ", ".join(config.mail_cc)

    warning_block = f"\n\n발송 이력 확인 메모: {history_warning}" if history_warning else ""
    body = f"""자동 발송 리포트입니다.

생성 시각: {generated_at.strftime('%Y-%m-%d %H:%M:%S %Z')}

{report_body}

---
이 메일은 GitHub Actions 클라우드 예약 실행으로 생성되었습니다.
PC와 Codex 앱이 꺼져 있어도 GitHub와 외부 서비스가 정상일 때 발송됩니다.{warning_block}
"""
    msg.set_content(body)
    return msg


def send_email(config: Config, message: EmailMessage) -> None:
    if config.dry_run:
        print("DRY_RUN enabled; email was not sent.")
        return
    recipients = config.mail_to + config.mail_cc
    with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=60) as smtp:
        smtp.starttls()
        smtp.login(config.smtp_username, config.smtp_password)
        smtp.send_message(message, to_addrs=recipients)
