from __future__ import annotations

import email
import imaplib
import re
from datetime import date, timedelta
from email.header import decode_header
from email.message import Message
from typing import Iterable

from .config import Config


URL_RE = re.compile(r"https?://[^\s<>()\"']+", re.IGNORECASE)


def _decode_header(value: str | None) -> str:
    if not value:
        return ""
    parts: list[str] = []
    for raw, charset in decode_header(value):
        if isinstance(raw, bytes):
            parts.append(raw.decode(charset or "utf-8", errors="replace"))
        else:
            parts.append(raw)
    return "".join(parts)


def _body_text(message: Message) -> str:
    chunks: list[str] = []
    if message.is_multipart():
        for part in message.walk():
            content_type = part.get_content_type()
            if content_type not in {"text/plain", "text/html"}:
                continue
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            chunks.append(payload.decode(part.get_content_charset() or "utf-8", errors="replace"))
    else:
        payload = message.get_payload(decode=True)
        if payload is not None:
            chunks.append(payload.decode(message.get_content_charset() or "utf-8", errors="replace"))
    return "\n".join(chunks)


class SentHistory:
    """Best-effort Gmail sent-mail lookup used to avoid duplicate reports."""

    def __init__(self, config: Config):
        self.config = config
        self.warning: str | None = None

    def sent_subject_exists(self, subject: str, report_date: date) -> bool:
        try:
            with self._connect() as mailbox:
                folder = self._select_sent_folder(mailbox)
                if not folder:
                    return False
                mailbox.select(folder, readonly=True)
                ids = self._search_since(mailbox, report_date - timedelta(days=2))
                for msg_id in ids:
                    msg = self._fetch_message(mailbox, msg_id)
                    if msg and _decode_header(msg.get("Subject")) == subject:
                        return True
        except Exception as exc:
            self.warning = f"Sent-mail duplicate check skipped: {exc}"
        return False

    def previous_urls(self, subject_prefix: str, today: date, days: int = 21) -> set[str]:
        urls: set[str] = set()
        try:
            with self._connect() as mailbox:
                folder = self._select_sent_folder(mailbox)
                if not folder:
                    return urls
                mailbox.select(folder, readonly=True)
                ids = self._search_since(mailbox, today - timedelta(days=days))
                for msg_id in ids:
                    msg = self._fetch_message(mailbox, msg_id)
                    if not msg:
                        continue
                    subject = _decode_header(msg.get("Subject"))
                    if subject_prefix not in subject:
                        continue
                    urls.update(URL_RE.findall(_body_text(msg)))
        except Exception as exc:
            self.warning = f"Previous report URL lookup skipped: {exc}"
        return urls

    def _connect(self) -> imaplib.IMAP4_SSL:
        mailbox = imaplib.IMAP4_SSL("imap.gmail.com")
        mailbox.login(self.config.smtp_username, self.config.smtp_password)
        return mailbox

    def _select_sent_folder(self, mailbox: imaplib.IMAP4_SSL) -> str | None:
        status, data = mailbox.list()
        if status != "OK":
            return None
        folders = [line.decode("utf-8", errors="replace") for line in data if line]
        preferred_names = [
            "[Gmail]/Sent Mail",
            "[Google Mail]/Sent Mail",
            "[Gmail]/보낸편지함",
            "Sent",
            "Sent Mail",
        ]
        for preferred in preferred_names:
            for folder in folders:
                if preferred in folder:
                    return preferred
        for folder in folders:
            if "\\Sent" in folder:
                return folder.rsplit(' "/" ', 1)[-1].strip('"')
        return None

    def _search_since(self, mailbox: imaplib.IMAP4_SSL, since: date) -> list[bytes]:
        imap_date = since.strftime("%d-%b-%Y")
        status, data = mailbox.search(None, "SINCE", imap_date)
        if status != "OK" or not data or not data[0]:
            return []
        return data[0].split()

    def _fetch_message(self, mailbox: imaplib.IMAP4_SSL, msg_id: bytes) -> Message | None:
        status, data = mailbox.fetch(msg_id, "(RFC822)")
        if status != "OK":
            return None
        for item in data:
            if isinstance(item, tuple):
                return email.message_from_bytes(item[1])
        return None


def format_previous_urls(urls: Iterable[str], limit: int = 80) -> str:
    unique = sorted(set(urls))
    if not unique:
        return "최근 발송 이력에서 확인된 기존 URL 없음."
    shown = unique[:limit]
    suffix = "" if len(unique) <= limit else f"\n...외 {len(unique) - limit}개"
    return "\n".join(f"- {url}" for url in shown) + suffix
