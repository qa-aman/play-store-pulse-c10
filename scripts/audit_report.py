"""Recompute a period's report numbers from the raw reviews CSV and compare them with the saved JSON files.

Usage: audit_report.py --label <label> [--json]
Independent of build_report_data.py: it reads the CSVs with its own code and shares only the theme
definitions (COMPLAINTS, PRAISE) and the quote mask. It checks the KPIs, star mix, every theme's review
count and share (and the previous period's), and that each theme's quote is a real review of the right
stars that matches its theme. Exit 1 on any mismatch.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_report_data import COMPLAINTS, PRAISE, MIN_TEXT, mask  # noqa: E402  (taxonomy only)
import periods  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def read(label: str) -> list[dict]:
    p = ROOT / "data" / "raw" / f"reviews_{label}.csv"
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as f:
        return [{"rating": int(r["rating"]), "text": r["review_text"], "reply": r["reply_text"]} for r in csv.DictReader(f)]


def share(n: int, d: int) -> float:
    return round(100 * n / d, 1) if d else 0.0


def themes(rows: list[dict], defs: list, stars: set[int]) -> tuple[dict, int]:
    base = [r for r in rows if r["rating"] in stars and len(r["text"]) > MIN_TEXT]
    counts = {}
    for key, _, pat in defs:
        rx = re.compile(pat, re.I)
        counts[key] = sum(1 for r in base if rx.search(r["text"]))
    return counts, len(base)


def audit(label: str) -> list[dict]:
    """Return one dict per check: {file, field, saved, recomputed, ok}."""
    out_dir = ROOT / "data" / "report" / label
    rows, prev = read(label), read(periods.previous(label))
    if not rows:
        return [{"file": f"data/raw/reviews_{label}.csv", "field": "exists", "saved": "", "recomputed": "missing", "ok": False}]
    checks = []

    def cmp(file, field, saved, recomputed):
        ok = saved == recomputed if not isinstance(saved, float) else abs(saved - recomputed) < 0.051
        checks.append({"file": f"data/report/{label}/{file}", "field": field, "saved": saved, "recomputed": recomputed, "ok": ok})

    k = json.loads((out_dir / "kpis.json").read_text())["rows"][0]
    n = len(rows)
    cmp("kpis.json", "reviews", k["reviews"], n)
    cmp("kpis.json", "avg_rating", k["avg_rating"], round(sum(r["rating"] for r in rows) / n, 2))
    cmp("kpis.json", "one_star_pct", k["one_star_pct"], share(sum(r["rating"] == 1 for r in rows), n))
    cmp("kpis.json", "text_reviews", k["text_reviews"], sum(len(r["text"]) > MIN_TEXT for r in rows))
    cmp("kpis.json", "reply_rate_pct", k["reply_rate_pct"], share(sum(bool(r["reply"]) for r in rows), n))
    if prev:
        cmp("kpis.json", "prev_reviews", k.get("prev_reviews"), len(prev))
        cmp("kpis.json", "prev_avg_rating", k.get("prev_avg_rating"), round(sum(r["rating"] for r in prev) / len(prev), 2))

    for s in json.loads((out_dir / "stars.json").read_text())["rows"]:
        cmp("stars.json", f"{s['stars']} star pct", s["pct"], share(sum(r["rating"] == s["stars"] for r in rows), n))

    for file, defs, stars in [("complaints.json", COMPLAINTS, {1, 2}), ("praise.json", PRAISE, {4, 5})]:
        cur, base = themes(rows, defs, stars)
        pcur, pbase = themes(prev, defs, stars) if prev else ({}, 0)
        pats = {key: re.compile(pat, re.I) for key, _, pat in defs}
        for t in json.loads((out_dir / file).read_text())["rows"]:
            key = t["theme"]
            cmp(file, f"{key} reviews", t["reviews"], cur[key])
            cmp(file, f"{key} share_pct", t["share_pct"], share(cur[key], base))
            if prev and "prev_share_pct" in t:
                cmp(file, f"{key} prev_share_pct", t["prev_share_pct"], share(pcur[key], pbase))
            if t.get("quote"):
                real = [r for r in rows if mask(r["text"]) == t["quote"]]
                fits = any(r["rating"] in stars and pats[key].search(r["text"]) for r in real)
                checks.append({"file": f"data/report/{label}/{file}", "field": f"{key} quote",
                               "saved": t["quote"][:60], "recomputed": "real review, right stars and theme" if fits
                               else ("review found, but wrong stars or theme" if real else "no such review in the CSV"),
                               "ok": fits})
    return checks


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--label", required=True)
    p.add_argument("--json", action="store_true", help="print every check as JSON")
    args = p.parse_args()
    checks = audit(args.label)
    bad = [c for c in checks if not c["ok"]]
    if args.json:
        print(json.dumps(checks, ensure_ascii=False, indent=1))
    else:
        for c in bad:
            print(f"MISMATCH {c['file']} {c['field']}: saved {c['saved']!r}, recomputed {c['recomputed']!r}")
        print(f"{len(checks) - len(bad)}/{len(checks)} checks match for {args.label}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
