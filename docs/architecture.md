# zomato-pm architecture

The source of truth for the Miro frame "zomato-pm · Architecture" on board https://miro.com/app/board/uXjVEdFupS4=/. Change this file first, then the frame, then run `.venv/bin/python scripts/arch_check.py --stamp`.

Last updated: 20-12-2026

## How a request flows

1. **You start it**, by talking to the agent (`claude --agent zomato-pm`) or through the monthly schedule (09:00 on the 1st, runs play-store-pulse for last month and stops at the Gmail draft).
2. **zomato-pm** reads its memory, picks a skill and follows it step by step.
3. **The skills** call the scripts. play-store-pulse builds the report and dashboard. draft-email writes the email.
4. **Three gates** stand between any email and Gmail: the checker, the evidence pack and the report-auditor agent.
5. **What comes out**: a Dashboard artifact, a Gmail draft that you send yourself, Jira tickets or comments, and a row in the logs.

## Parts

| Part | Kind | What it does | Files |
|---|---|---|---|
| You | Person | Ask for a report, an email or tickets. Review and send in Gmail. Say yes to Jira | |
| Monthly schedule | Scheduled task | 09:00 on the 1st: last month's report and leadership draft, which passes all 3 gates before it is saved | `~/.claude/scheduled-tasks/play-store-pulse-monthly/SKILL.md` |
| zomato-pm | Agent, model inherit, project memory | Runs the whole job: report, emails, tickets. Never sends | `.claude/agents/zomato-pm.md` |
| zomato-pm memory | Agent memory | setup, preferences (review in Gmail, links as words), teams (KAN-5 to KAN-8) | `.claude/agent-memory/zomato-pm/` |
| play-store-pulse | Skill, 10 steps | Period, fetch, build, narrative, render, dashboard, check, log, leadership email, hand-over | `.claude/skills/play-store-pulse/` |
| draft-email | Skill, 8 steps | Audience and goal frameworks, email.json, checks, evidence, Gmail draft, learn from edits | `.claude/skills/draft-email/` |
| Report scripts | Python | Fetch reviews (no user names; `--app zomato` default or `--app swiggy` for the competitor comparison), build the 6 JSON files with masked quotes (no emails, numbers or ids), render the dashboard page | `scripts/fetch_reviews.py`, `build_report_data.py`, `render_page.py`, `periods.py` |
| Competitor workflow | Workflow script | numbers agent (fetch if missing, run compare.py) -> 3 analysts -> 3 blind checkers (pipeline) -> writer on checked claims only (wrong number or winner = dropped, unproven why = removed) -> report-auditor, one fix round; writes `data/compare/<label>/report.md`, sends nothing | `.claude/workflows/swiggy-compare.js` |
| Competitor comparison | Python | Zomato vs Swiggy for one period: food delivery only, same themes (brand words neutral), gap in points with 95% interval, winner only when the z-test passes with enough data, one masked quote per app per theme | `scripts/compare.py` |
| Email scripts | Python | Check, build evidence, save the Gmail draft | `check_email.py`, `evidence.py`, `save_draft.py` |
| Jira scripts | Python | Create a ticket, add a comment. Review text is escaped and treated as data. Each needs your yes | `scripts/create_jira.py`, `scripts/comment_jira.py` |
| Gate 1: checker | Script, blocks | Word limit, one ask, no dashes or contractions, every number in a source, quote from a declared theme, no deadline in a quiet week, warns on an older draft | `check_email.py`, `config/calendar.json` |
| Gate 2: evidence pack | Script, blocks | Recomputes the report from the raw CSV (76 numbers), traces every number to its field, writes `evidence.md`. save_draft refuses without a PASS for this exact email | `evidence.py`, `scripts/audit_report.py` |
| Gate 3: report-auditor | Agent, Sonnet, read-only, project memory | Sees only the output. Judges claims, quote fit, the ask, links | `.claude/agents/report-auditor.md` |
| zomato-pm calls the auditor | Instruction in the agent file | Before saving any email, zomato-pm hands the folder to report-auditor and fixes what it reports. Works when zomato-pm is the main session. As a helper it cannot start another agent, so it says the review is still to run | `.claude/agents/zomato-pm.md` line 35 |
| report-auditor memory | Agent memory | 5 problem types checked first: wrong-theme quote, deadline in a quiet week, duplicate drafts, unsafe quote text, Jira ticket from an earlier period. Adds a new type after each audit that finds one | `.claude/agent-memory/report-auditor/` |
| No-send guard | Hook, blocks | Blocks every email send, reply or forward, and edits to itself | `.claude/hooks/no-send-guard.py`, `.claude/settings.json` |
| Dashboard | Claude artifact | One per period, logged | `data/report/run-log.md` |
| Gmail draft | Gmail, aman@shipwithai-lab.com | Never sent by Claude. You review, edit, send | `emails/<folder>/gmail_draft.json`, `emails/log.md` |
| Jira | KAN project | Team tickets KAN-5 to KAN-8, plus period update comments | `emails/<folder>/jira.json`, `jira_comment.json` |

## Data and settings

| Store | Holds |
|---|---|
| `data/raw/` | Reviews CSV per period (not committed): `reviews_<label>.csv` for Zomato, `swiggy_reviews_<label>.csv` for Swiggy |
| `data/report/<label>/` | 6 JSON files, narrative, page, dashboard documents |
| `data/compare/<label>/` | Zomato vs Swiggy: segments, kpis, complaints, praise JSON, and `report.md` from the workflow |
| `emails/<folder>/` | email.json, email.txt, evidence.md, Gmail draft id, Jira files |
| `config/` | email.json (Gmail account, not committed), calendar.json (quiet weeks, only Aman edits) |
| `.env` | Jira credentials, never printed or committed |

## Not built yet

1. **Goal and a number, and outcomes:** the share each team should move, and a check of ticket status and replies on every run.
2. **Done condition and failure traces:** done written before work starts, corrections kept as test cases.
3. **Memory tidy-up:** a monthly run that proposes merges and deletions for your yes.
4. **Jira ask rule:** a permission rule so every ticket or comment asks you. Needs you to add it to `.claude/settings.json`.

## How this stays current

1. Any change to a tracked file (agents, skills, scripts, hook, settings, calendar, CLAUDE.md, memory indexes, the schedule) makes `scripts/arch_check.py` fail.
2. The fix: update this file, update the Miro frame, run `arch_check.py --stamp`.
3. The git pre-commit hook runs `arch_check.py`, so a change cannot be committed while the architecture is stale.
