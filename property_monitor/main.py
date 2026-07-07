from __future__ import annotations

from datetime import datetime

from .config import Config
from .emailer import build_message, send_email
from .history import SentHistory
from .research import generate_report


def main() -> None:
    config = Config.from_env()
    now = datetime.now(config.timezone)
    report_date = now.date()
    subject = f"{config.subject_prefix} {report_date.isoformat()} 부동산 매물 리포트"

    history = SentHistory(config)
    if history.sent_subject_exists(subject, report_date):
        print(f"Report already sent for {report_date.isoformat()}; skipping duplicate send.")
        return

    previous_urls = history.previous_urls(config.subject_prefix, report_date)
    report = generate_report(config, report_date, previous_urls)
    message = build_message(config, subject, report, now, history.warning)
    send_email(config, message)
    print(f"Report sent for {report_date.isoformat()} to {len(config.mail_to)} recipient(s).")


if __name__ == "__main__":
    main()
