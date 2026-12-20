# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

The live build for the NextLeap AGB cohort 10 session (December 2026). It automates a Zomato PM's monthly Google Play Store review report for the leadership team (Android only). Today the PM exports a CSV, reads and tags reviews by hand, and builds the report manually. The goal is a pipeline that pulls the month's reviews, classifies them by theme, sentiment and severity, compares against previous months, and produces a leadership-ready report that the PM reviews before it goes out.

`problem-statement.md` is the source of truth for scope, report questions, success metrics, constraints and open questions. Read it before proposing a design, and update it when scope changes.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # setup
.venv/bin/python scripts/fetch_reviews.py --month 11-2026 --compare                  # month + previous month
.venv/bin/python scripts/fetch_reviews.py --from 01-12-2026 --to 15-12-2026 --compare  # date range + equal range before
.venv/bin/python scripts/fetch_reviews.py --app swiggy --month 11-2026 --compare     # Swiggy, for the competitor comparison
.venv/bin/python scripts/compare.py --label 11-2026                                  # Zomato vs Swiggy -> data/compare/<label>/*.json
.venv/bin/python scripts/build_report_data.py --label 11-2026                        # -> data/report/<label>/*.json
.venv/bin/python scripts/render_page.py --label 11-2026 [--blobs blobs.json]         # -> index.html (+ db/ docs)
.venv/bin/python .claude/skills/draft-email/scripts/check_email.py emails/<folder>/email.json            # must pass before saving
.venv/bin/python .claude/skills/draft-email/scripts/evidence.py emails/<folder>/email.json               # evidence.md, must PASS before saving
.venv/bin/python .claude/skills/draft-email/scripts/save_draft.py emails/<folder>/email.json [--update]  # Gmail draft, never sent
.venv/bin/python scripts/audit_report.py --label 11-2026                                                 # recompute a report from the raw CSV
.venv/bin/python scripts/create_jira.py emails/<folder>/jira.json --project KAN                         # one Jira Task
```

## How the pieces fit

One period flows through these folders, each step reading the previous one's output:

1. `data/raw/reviews_<label>.csv`: the fetch, plus the previous period's CSV for comparison. `--app swiggy` (app id `in.swiggy.android`) writes `data/raw/swiggy_reviews_<label>.csv` instead; the Swiggy app also holds Instamart and Dineout reviews, so separate those before comparing food delivery. `scripts/compare.py` reads both CSVs for one label and writes `data/compare/<label>/` (`segments, kpis, complaints, praise`, each `{rows, meta}`): food delivery only (grocery and dining reviews set apart by keyword), the same theme rules as `build_report_data.py` with the two brand words made neutral, Swiggy share minus Zomato share in points with a 95% interval, and a winner only when the gap passes a two-proportion z-test (p < 0.05) with at least 100 reviews per base and 20 theme hits. Every number comes from code; agents only interpret it.

The full competitor report runs as a saved Workflow, `.claude/workflows/swiggy-compare.js` (args: `MM-YYYY`, `"November 2026"` or a `DD-MM-YYYY_to_DD-MM-YYYY` label; start it by name, or with `scriptPath` in the session it was created in). One agent fetches any missing CSV and runs `compare.py`; 3 Sonnet analysts (delivery complaints, money/support/app complaints, overall KPIs plus praise) write one claim per row with numbers copied from the JSON and review ids for the "why"; one blind checker per analyst recomputes every number from the raw CSVs with its own code and opens every review id; the checker judges numbers, winner and the "why" separately: a claim with wrong numbers or winner is dropped, a claim with an unproven why keeps its numbers and loses the why; the writer uses only those claims, adds no causes of its own, and writes `data/compare/<label>/report.md`; the `report-auditor` checks it, with one fix round. Clear winners with no passed claim are named as "not verified this run". It sends nothing.
2. `data/report/<label>/`: the 6 JSON files, then `narrative.json` (written by Claude), `index.html`, `blobs.json` and `db/` (the 8 documents for the dashboard batch).
3. `data/report/run-log.md`: one row per dashboard, the index of every report and its artifact link.
4. `emails/<DD-MM-YYYY>-<slug>/`: `email.json` (the source), `email.txt` (written by the checker), `gmail_draft.json`, and `jira.json` for team tickets.
5. `emails/log.md`: one row per Gmail draft.

A period label is `MM-YYYY` or `DD-MM-YYYY_to_DD-MM-YYYY` (both days included); `scripts/periods.py` parses labels and finds the previous period. `--month` defaults to last month; `--lang` (default `en`) and `--country` (default `in`) pick the listing. The scraper is `google-play-scraper` (MIT, reads the public Play Store page, no login, app id `com.application.zomato`). It pages newest first, about 2 s per day back from today, so older periods take longer. CSV columns: `review_id, date, rating, review_text, thumbs_up, app_version, reply_text, reply_date`; dates are DD-MM-YYYY HH:MM. User names are not saved. There are no tests or linter yet.

`build_report_data.py` writes 6 files (`kpis, stars, daily, complaints, praise, versions`), each `{rows, meta}` with the script's own code in `meta`. Changes vs the previous period need its CSV, so fetch with `--compare`. Themes are keyword regexes in `COMPLAINTS` (1-2 star) and `PRAISE` (4-5 star) on reviews with more than 20 characters of text; keep them stable so periods compare. Quotes are masked and not reused across themes. The version filter scales with period length (300 reviews per 30 days).

## Leadership report

Run it with the `play-store-pulse` skill (`/play-store-pulse [MM-YYYY | DD-MM-YYYY DD-MM-YYYY]`, in `.claude/skills/play-store-pulse/`). It asks for the period, fetches, builds, writes `narrative.json` (headline, version note, 3 asks), renders the template `assets/dashboard.html` with `render_page.py`, creates a new Dashboard artifact per period, uploads the 6 JSON files as `fixed` file datasets, writes the page in one batch and logs the run in `data/report/run-log.md`, then saves a short leadership email as a Gmail draft through the `draft-email` skill.

A Claude desktop scheduled task, `play-store-pulse-monthly` (`~/.claude/scheduled-tasks/play-store-pulse-monthly/SKILL.md`), runs the skill at 09:00 on the 1st of each month for the previous calendar month, in Auto mode, and stops at the Gmail draft. It runs only while the app is open and the Mac is awake; a missed run starts on the next launch.

Every dashboard, hand-built or scheduled, is listed in `data/report/run-log.md`. Each run creates a new artifact, so the same period can appear more than once.

## Emails

Draft any work email with the `draft-email` skill (`/draft-email [who] [what you need]`, in `.claude/skills/draft-email/`). It works in three layers: `references/base.md` (BLUF, Writing for Busy Readers, voice, facts) for every email, one file in `references/audiences/` (leadership, manager, team, colleague, stakeholder, customer, external, each with a word limit) and one in `references/goals/` (inform: Smart Brevity, decide: Pyramid/SCQA, request, persuade: Made to Stick + Cialdini, sell: Mahan Khalsa, bad-news: Crucial Conversations, feedback: Nonviolent Communication, negotiate: Voss). Each email is `emails/<DD-MM-YYYY>-<slug>/email.json`; `scripts/check_email.py` must pass (subject, word limit, ask in the first 2 sentences, one ask, no contractions/dashes/semicolons/ISO dates, every number found in `sources`, `slop_check.py`) before `scripts/save_draft.py` saves a Gmail draft. It never sends. Gmail account and Composio connection are in `config/email.json` (gitignored, copy `config/email.example.json`), and the script refuses if the connection is another mailbox. Links are written as `[words](url)` and the checker fails a bare URL; `save_draft.py` sends the body as HTML so they show as real hyperlinks. `--update` rewrites an existing draft in place and resets its recipients to `to`/`cc`, so ask first. Aman's edits become rules in `references/learned.md`, and every draft is logged in `emails/log.md`.

**Email is never sent from this project, even on request.** `.claude/hooks/no-send-guard.py` (PreToolUse on every tool, in `.claude/settings.json`) blocks any mail send, reply or forward action by tool name, Bash command, Composio slug or Gmail API endpoint, Gmail or Outlook in a browser or screen-control tool, writing a file that would send, and any change to the guard or a setting that turns hooks off. It fails closed. The Gmail connector's send, reply and forward tools are also on the deny list. Only Aman can change this, by editing those files himself. The guard also blocks Claude from editing the hooks folder or settings file, and any Bash command that names them and writes a file, even an unrelated one: use the Edit tool for other files, and ask Aman for changes to the guard.

## Jira

Tickets go to project `KAN` (My Kanban Project) on the Atlassian site in `.env` (`ATLASSIAN_EMAIL`, `ATLASSIAN_API_TOKEN`, `ATLASSIAN_SITE`, copied from `../../zomato-pm/.env`; never print or commit it). `scripts/create_jira.py <jira.json> --project KAN` creates one Task from `{summary, description (Jira wiki markup), issuetype, labels}`, writes `key` and `url` back into the file, and refuses to create it twice. Team tickets for a report sit beside their email in `emails/<folder>/jira.json`, labelled `play-store-pulse`.

## Zomato PM agent

`.claude/agents/zomato-pm.md` runs the PM's work end to end: the Play Store report, any work email, and team Jira tickets. Its frontmatter preloads both skills (`play-store-pulse`, `draft-email`) and gives it project memory in `.claude/agent-memory/zomato-pm/` (`MEMORY.md` index plus topic files: setup, preferences, teams). Start it as the main session so it keeps the dashboard tools and can ask questions:

```bash
claude --agent zomato-pm
```

As a subagent it has no question tool, so it stops and returns its open questions instead of guessing. Drafts only: the no-send guard applies to it too.

Every email clears three gates before `save_draft.py` will save it: `check_email.py` (also blocks a quote from a theme the email does not declare in `themes`, and a deadline inside a quiet period in `config/calendar.json`, which only Aman edits), `evidence.py` (writes `evidence.md`: the report recomputed from the raw CSV by `scripts/audit_report.py`, and a source field for every number), and the `report-auditor` agent (`.claude/agents/report-auditor.md`, read-only, Sonnet, project memory of known defect classes), which judges claims, quote fit and the ask from the output alone. A subagent cannot start another subagent, so the auditor runs only when zomato-pm is the main session or when you call it yourself.

## Architecture (keep it current)

`docs/architecture.md` describes the whole zomato-pm system, and the Miro frame "zomato-pm · Architecture" (https://miro.com/app/board/uXjVEdFupS4=/?moveToWidget=3458764693930379514) draws it for Aman. Whenever you change an agent, a skill (steps, scripts, references), a project script, the hook or settings, `config/calendar.json`, CLAUDE.md, an agent's memory index or the monthly schedule, in the same task:

1. Update `docs/architecture.md`.
2. Update the matching boxes on the Miro frame (read it first, edit in place with the Miro canvas tools, never add a second frame).
3. Run `.venv/bin/python scripts/arch_check.py --stamp`.

`scripts/arch_check.py` lists every tracked file that changed since the last stamp, and the git pre-commit hook (`.git/hooks/pre-commit`, local only) runs it, so a commit fails while the architecture is stale. Tell Aman in the hand-over what changed on the board.

## Constraints to design around

- **Developer API covers only 7 days:** the Reply to Reviews API returns only reviews created or changed in the last week, so a monthly report needs weekly pulls stored over time. https://developers.google.com/android-publisher/reply-to-reviews
- **Monthly CSV export is the complete source:** Play Console writes monthly review reports to a Google Cloud Storage bucket linked to the developer account. It needs a service account approved by the Play Console admin. https://support.google.com/googleplay/android-developer/answer/6135870
- **Stable theme taxonomy:** month-on-month comparison depends on the same themes every month. Propose theme changes, never apply them silently.
- **Privacy:** strip names, phone numbers and order IDs before review text goes into an AI tool or the report.
- **Approval gate:** nothing is sent to leadership without the PM's review.
- **Out of scope for now:** iOS reviews, auto-replies, real-time alerts.

## Related work

`../AGB-C9-Nov-2026/` is the previous cohort's finished build of the same problem: a `google-play-scraper` fetch script, report-data builder, leadership dashboard skill (`play-store-pulse`), email draft skill, a `report-auditor` subagent and a `pm-agent` that runs the whole month. Read its `CLAUDE.md` for patterns that carry over before designing from scratch. Note that `google-play-scraper` is unofficial and returns only the language requested.

## Conventions

- Dates are DD-MM-YYYY everywhere, including CSVs, file labels, mock data and the report.
