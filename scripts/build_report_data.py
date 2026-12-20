"""Build the leadership report data for one period from data/raw/reviews_<label>.csv.

Label: "MM-YYYY" or "DD-MM-YYYY_to_DD-MM-YYYY" (see periods.py).
Writes data/report/<label>/{kpis,stars,daily,complaints,praise,versions}.json, each {rows, meta}.
Themes are keyword regexes on reviews with more than 20 characters of text:
complaints on 1-2 star reviews, praise on 4-5 star reviews. A review can hit several themes.
If the previous period's CSV exists (fetch with --compare), changes vs that period are added.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))
import periods  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CODE = Path(__file__).read_text(encoding="utf-8")
MIN_TEXT = 20
MIN_VERSION_REVIEWS_PER_30_DAYS = 300

COMPLAINTS = [
    ("support", "Customer support unreachable or unhelpful",
     r"customer (care|service|support)|support|chat ?bot|\bbot\b|no response|not respond|human|agent|executive|helpline|resolution|resolve"),
    ("refund", "Refunds refused, partial or given as coupons",
     r"refund|money back|coupon|voucher|compensat|zomato (money|credit)"),
    ("missing", "Missing, wrong or incomplete items",
     r"missing|wrong (item|order|food|dish)|not received|did ?n.?t (receive|get)|incomplete|half (the )?(order|item)|items? (was|were) not"),
    ("late", "Late or delayed delivery",
     r"\blate\b|delay|waiting|\bwait|took (so|too|very) long|on time|\bhours?\b"),
    ("fees", "High prices, fees and charges",
     r"charges?|\bfees?\b|price|expensive|costly|overpric|\bgst\b|\btax|platform (fee|charge)|surge"),
    ("cancel", "Orders cancelled",
     r"cancel"),
    ("food", "Food quality: cold, stale, unsafe",
     r"\bcold\b|stale|quality|tasteless|spoil|rotten|\bhair\b|insect|undercooked|food poisoning|smell"),
    ("payment", "Payment deducted or failed",
     r"payment|deducted|\bupi\b|\bcod\b|cash on delivery|debited"),
    ("partner", "Delivery partner behaviour",
     r"delivery (boy|partner|guy|person|executive|agent)|\brider|\brude\b|misbehav"),
    ("app", "App bugs, login and location issues",
     r"\bbugs?\b|crash|glitch|not (working|opening|loading)|\blogin|\botp\b|\bhang|\berror|location"),
]

PRAISE = [
    ("fast", "Fast, on-time delivery", r"\bfast|quick|on time|speedy|in time"),
    ("food", "Tasty, fresh food", r"tasty|delicious|good food|fresh|hot food|\btaste"),
    ("easy", "Easy, smooth app", r"\beasy|user friendly|smooth|convenient|simple|interface|\bui\b"),
    ("offers", "Offers, discounts and Gold", r"offers?|discount|\bdeals?|cashback|\bgold\b|affordable"),
    ("service", "Helpful service and delivery partners", r"service|support|helpful|polite|delivery (boy|partner)"),
    ("choice", "Wide choice of restaurants", r"variety|options|choices|restaurants"),
]


def load(label: str) -> list[dict]:
    path = RAW / f"reviews_{label}.csv"
    if not path.exists():
        return []
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    for r in rows:
        r["rating"] = int(r["rating"])
        r["thumbs_up"] = int(r["thumbs_up"] or 0)
    return rows


def mask(text: str) -> str:
    text = re.sub(r"\S+@\S+", "[email]", text)
    text = re.sub(r"\+?\d[\d\s-]{7,}\d", "[number]", text)
    text = re.sub(r"#?\b[A-Z0-9]{8,}\b", "[id]", text)
    return text.replace("{", "(").replace("}", ")")


def pct(part: float, whole: float) -> float:
    return round(100 * part / whole, 1) if whole else 0.0


def avg(rows: list[dict]) -> float:
    return round(sum(r["rating"] for r in rows) / len(rows), 2) if rows else 0.0


def kpi_values(rows: list[dict]) -> dict:
    return {
        "reviews": len(rows),
        "avg_rating": avg(rows),
        "one_star_pct": pct(sum(r["rating"] == 1 for r in rows), len(rows)),
        "text_reviews": sum(len(r["review_text"]) > MIN_TEXT for r in rows),
        "reply_rate_pct": pct(sum(bool(r["reply_text"]) for r in rows), len(rows)),
    }


def tag(rows: list[dict], themes: list, stars: set[int]) -> tuple[list[dict], dict]:
    pool = [r for r in rows if r["rating"] in stars and len(r["review_text"]) > MIN_TEXT]
    hits = defaultdict(list)
    for r in pool:
        low = r["review_text"].lower()
        for key, _, pattern in themes:
            if re.search(pattern, low):
                hits[key].append(r)
    return pool, hits


def pick_quotes(themes: list, hits: dict, want_low: bool) -> dict:
    n_themes = Counter(r["review_id"] for h in hits.values() for r in h)
    used, quotes = set(), {}
    for key, _, _ in themes:
        cands = [r for r in hits.get(key, []) if 60 <= len(r["review_text"]) <= 240 and r["review_id"] not in used]
        cands.sort(key=lambda r: (-n_themes[r["review_id"]], r["thumbs_up"], -r["rating"] if want_low else r["rating"]), reverse=True)
        if cands:
            used.add(cands[0]["review_id"])
            quotes[key] = (mask(cands[0]["review_text"]), cands[0]["rating"], cands[0]["date"][:10])
    return quotes


def theme_rows(themes, rows, prev_rows, stars, want_low):
    pool, hits = tag(rows, themes, stars)
    ppool, phits = tag(prev_rows, themes, stars) if prev_rows else ([], {})
    quotes = pick_quotes(themes, hits, want_low)
    out = []
    for key, label, _ in themes:
        h = hits.get(key, [])
        share = pct(len(h), len(pool))
        row = {"theme": key, "label": label, "reviews": len(h), "share_pct": share,
               "quote": quotes.get(key, ("", 0, ""))[0],
               "quote_rating": quotes.get(key, ("", 0, ""))[1],
               "quote_date": quotes.get(key, ("", 0, ""))[2]}
        if ppool:
            pshare = pct(len(phits.get(key, [])), len(ppool))
            row["prev_share_pct"] = pshare
            row["change_pts"] = round(share - pshare, 1)
        out.append(row)
    out.sort(key=lambda r: r["reviews"], reverse=True)
    for i, r in enumerate(out, 1):
        r["rank"] = i
    return out, len(pool)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True, help="MM-YYYY or DD-MM-YYYY_to_DD-MM-YYYY")
    args = p.parse_args()
    label, prev = args.label, periods.previous(args.label)
    min_ver = max(30, round(MIN_VERSION_REVIEWS_PER_30_DAYS * periods.days(label) / 30))
    rows, prev_rows = load(label), load(prev)
    if not rows:
        raise SystemExit(f"No data/raw/reviews_{label}.csv")

    out_dir = ROOT / "data" / "report" / label
    out_dir.mkdir(parents=True, exist_ok=True)
    base_meta = [{"label": "build_report_data.py", "value": CODE, "type": "code", "lang": "python"},
                 {"label": "Input", "value": f"reviews_{label}.csv" + (f", reviews_{prev}.csv" if prev_rows else "")},
                 {"label": "Period", "value": periods.name(label)}]

    def write(name, data, extra=None):
        meta = base_meta + (extra or [])
        (out_dir / f"{name}.json").write_text(json.dumps({"rows": data, "meta": meta}, ensure_ascii=False, indent=1))

    # KPIs, with previous month and change
    k = kpi_values(rows)
    if prev_rows:
        pk = kpi_values(prev_rows)
        for f in list(k):
            k[f"prev_{f}"] = pk[f]
            k[f"change_{f}"] = round(k[f] - pk[f], 2)
    k["label"], k["period_name"] = label, periods.name(label)
    k["prev_label"] = prev if prev_rows else ""
    k["prev_name"] = periods.short_name(prev, label) if prev_rows else ""
    k["min_version_reviews"] = min_ver
    write("kpis", [k])

    # Star mix
    c, pc = Counter(r["rating"] for r in rows), Counter(r["rating"] for r in prev_rows)
    stars = []
    for s in range(5, 0, -1):
        row = {"stars": s, "reviews": c[s], "pct": pct(c[s], len(rows))}
        if prev_rows:
            row["prev_pct"] = pct(pc[s], len(prev_rows))
        stars.append(row)
    write("stars", stars)

    # Daily trend
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["date"][:10]].append(r)
    daily = []
    for i, d in enumerate(sorted(by_day, key=lambda d: datetime.strptime(d, "%d-%m-%Y")), 1):
        g = by_day[d]
        daily.append({"date": d, "day": i, "reviews": len(g), "avg_rating": avg(g),
                      "one_star_pct": pct(sum(r["rating"] == 1 for r in g), len(g))})
    write("daily", daily)

    # Themes
    comp, neg_n = theme_rows(COMPLAINTS, rows, prev_rows, {1, 2}, True)
    write("complaints", comp, [{"label": "Base", "value": f"{neg_n} reviews of 1-2 stars with text; share = theme reviews / base; a review can hit several themes"}])
    praise, pos_n = theme_rows(PRAISE, rows, prev_rows, {4, 5}, False)
    write("praise", praise, [{"label": "Base", "value": f"{pos_n} reviews of 4-5 stars with text"}])

    # App versions with enough reviews
    by_ver = defaultdict(list)
    for r in rows:
        if r["app_version"]:
            by_ver[r["app_version"]].append(r)
    vers = [{"version": v, "reviews": len(g), "avg_rating": avg(g),
             "one_star_pct": pct(sum(r["rating"] == 1 for r in g), len(g))}
            for v, g in by_ver.items() if len(g) >= min_ver]
    vers.sort(key=lambda r: [int(x) for x in r["version"].split(".") if x.isdigit()])
    write("versions", vers, [{"label": "Filter", "value": f"versions with at least {min_ver} reviews in the period"}])

    print(f"Wrote 6 files to {out_dir}")


if __name__ == "__main__":
    main()
