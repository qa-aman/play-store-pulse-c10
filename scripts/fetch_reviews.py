"""Fetch Google Play reviews for one app (Zomato by default, or Swiggy) and one period into a CSV.

Period: --month MM-YYYY (default last month) or --from DD-MM-YYYY --to DD-MM-YYYY (both days included).
--compare also saves the period just before (previous month, or a range of equal length) in the same pass.
--app zomato (default) writes data/raw/reviews_<label>.csv, so every Zomato step is unchanged.
--app swiggy writes data/raw/swiggy_reviews_<label>.csv.
Last line printed is JSON: {"app", "label", "prev_label", "rows", "prev_rows"}.

Source: google-play-scraper (MIT, https://github.com/JoMingyu/google-play-scraper).
Reads the public Play Store listing, no login. Unofficial: returns only the language asked for.
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

from google_play_scraper import Sort, reviews

sys.path.insert(0, str(Path(__file__).resolve().parent))
import periods  # noqa: E402

APPS = {"zomato": "com.application.zomato", "swiggy": "in.swiggy.android"}
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
FIELDS = ["review_id", "date", "rating", "review_text", "thumbs_up",
          "app_version", "reply_text", "reply_date"]


def fmt(dt: datetime | None) -> str:
    return dt.strftime("%d-%m-%Y %H:%M") if dt else ""


def fetch(app_id: str, start: datetime, end: datetime, lang: str, country: str) -> list[dict]:
    """All reviews with start <= at < end, newest first."""
    if start > datetime.now():
        raise SystemExit("That period has not started yet.")
    rows, token = [], None
    while True:
        batch, token = reviews(app_id, lang=lang, country=country, sort=Sort.NEWEST,
                               count=200, continuation_token=token)
        if not batch:
            break
        for r in batch:
            if start <= r["at"] < end:
                rows.append({
                    "at": r["at"],
                    "review_id": r["reviewId"],
                    "date": fmt(r["at"]),
                    "rating": r["score"],
                    "review_text": (r["content"] or "").replace("\n", " ").strip(),
                    "thumbs_up": r["thumbsUpCount"],
                    "app_version": r["reviewCreatedVersion"] or "",
                    "reply_text": (r["replyContent"] or "").replace("\n", " ").strip(),
                    "reply_date": fmt(r["repliedAt"]),
                })
        oldest = batch[-1]["at"]
        print(f"\r{len(rows):>6} reviews kept, reached {fmt(oldest)}", end="", file=sys.stderr)
        if oldest < start or token is None:
            break
    print(file=sys.stderr)
    return rows


def csv_name(app: str, label: str) -> str:
    return f"reviews_{label}.csv" if app == "zomato" else f"{app}_reviews_{label}.csv"


def save(app: str, label: str, rows: list[dict]) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / csv_name(app, label)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} reviews to {out}", file=sys.stderr)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--app", choices=sorted(APPS), default="zomato")
    p.add_argument("--month", help="MM-YYYY, default last month")
    p.add_argument("--from", dest="date_from", help="DD-MM-YYYY")
    p.add_argument("--to", dest="date_to", help="DD-MM-YYYY, included")
    p.add_argument("--compare", action="store_true", help="also save the previous period")
    p.add_argument("--lang", default="en")
    p.add_argument("--country", default="in")
    args = p.parse_args()

    if args.date_from or args.date_to:
        if not (args.date_from and args.date_to):
            p.error("--from and --to go together")
        label = f"{args.date_from}_to_{args.date_to}"
    else:
        label = args.month or periods.last_month()
    start, end = periods.bounds(label)
    prev = periods.previous(label) if args.compare else ""
    first = periods.bounds(prev)[0] if prev else start

    rows = fetch(APPS[args.app], first, end, args.lang, args.country)
    cur = [r for r in rows if r["at"] >= start]
    save(args.app, label, cur)
    out = {"app": args.app, "label": label, "prev_label": prev, "rows": len(cur), "prev_rows": 0}
    if prev:
        old = [r for r in rows if r["at"] < start]
        save(args.app, prev, old)
        out["prev_rows"] = len(old)
    print(json.dumps(out))


if __name__ == "__main__":
    main()
