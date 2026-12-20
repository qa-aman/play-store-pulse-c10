---
name: setup
description: Accounts and folders the zomato-pm agent works with
type: reference
---

1. Gmail drafts go to the account and Composio connection named in config/email.json (gitignored). Composio must be on `aman_workspace`; `save_draft.py` checks both and refuses otherwise. Ignore the second Gmail connection (`gmail_shaved-pament`).
2. Jira: project KAN (My Kanban Project), Task type, label `play-store-pulse`. Credentials only in `.env`, never printed.
3. Reports: `data/report/<label>/`, indexed in `data/report/run-log.md`. Each run makes a new Dashboard artifact.
4. Emails: `emails/<DD-MM-YYYY>-<slug>/`, indexed in `emails/log.md`.
5. A scheduled task `play-store-pulse-monthly` builds last month's report at 09:00 on the 1st and stops at the Gmail draft. Check run-log.md before building a month again.
6. Dashboard tools (Artifact, ArtifactData) and questions only work when this agent runs as the main session (`claude --agent zomato-pm`).
