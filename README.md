# Daily property report automation

This repository runs a daily GitHub Actions workflow that:

1. searches current industrial real-estate listings with the OpenAI Responses API web search tool,
2. prepares a Korean report,
3. sends it through Gmail SMTP,
4. checks Gmail Sent Mail to avoid duplicate sends on retry runs.

The workflow is cloud-based, so it can run even when the local PC and Codex app are off.

## Required GitHub Secrets

Add these in **Settings → Secrets and variables → Actions → New repository secret**.

| Secret | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | OpenAI API key |
| `SEARCH_BRIEF` | Full search criteria and recipients' business context |
| `SMTP_USERNAME` | Gmail address used for sending |
| `SMTP_PASSWORD` | Gmail app password, not the normal Gmail password |
| `MAIL_TO` | Comma-separated recipients |

Recommended optional secrets:

| Secret | Default |
| --- | --- |
| `OPENAI_MODEL` | `gpt-5.5` |
| `OPENAI_REASONING_EFFORT` | `medium` |
| `MAIL_CC` | empty |
| `MAIL_FROM_NAME` | `Daily Property Monitor` |
| `MAIL_SUBJECT_PREFIX` | `[사옥 매물 리포트]` |

## Gmail setup

Use a Gmail app password for `SMTP_PASSWORD`.

1. Turn on 2-Step Verification in the Google account.
2. Create an app password for Mail.
3. Enable IMAP in Gmail settings if duplicate-send prevention should read Sent Mail.

## Schedule

GitHub Actions cron uses UTC. The workflow is scheduled for:

- 08:00 KST
- 08:30 KST
- 09:00 KST
- 10:00 KST

The extra runs are retry windows. The script checks Sent Mail and skips sending if the same subject was already sent that day.

## Manual run

Open the repository's **Actions** tab, choose **Daily property report**, and click **Run workflow**.
