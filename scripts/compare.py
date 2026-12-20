"""Compare Zomato and Swiggy Play Store reviews for one period, theme by theme.

Needs data/raw/reviews_<label>.csv (Zomato) and data/raw/swiggy_reviews_<label>.csv (fetch with --app swiggy).
Writes data/compare/<label>/{segments,kpis,complaints,praise}.json, each {rows, meta}.

Every number here comes from code, so the same inputs always give the same table:
- Segments: reviews that name grocery or dining out (Instamart, Blinkit, Dineout, District) are set apart,
  so themes compare food delivery with food delivery. Reviews with no text stay in food delivery.
- Themes: the same keyword rules as build_report_data.py, with the two brand words made neutral
  ("zomato money" also matches "swiggy money", "gold" also matches "swiggy one"). Applied to both apps.
- Share: theme reviews / text reviews of 1-2 stars (complaints) or 4-5 stars (praise), per app.
- Gap: Swiggy share minus Zomato share, in percentage points, with a 95% interval.
- Clear: two-proportion z-test p < 0.05, and enough data (both bases >= MIN_BASE, theme hits >= MIN_HITS).
- Winner: on complaints the lower share wins, on praise the higher. Not clear = "no clear gap".
"""
import argparse
import csv
import json
import math
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import periods  # noqa: E402
from build_report_data import COMPLAINTS, PRAISE, mask, pct, pick_quotes, tag  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CODE = Path(__file__).read_text(encoding="utf-8")
APPS = {"zomato": "reviews_{}.csv", "swiggy": "swiggy_reviews_{}.csv"}
MIN_BASE, MIN_HITS = 100, 20

SEGMENTS = [
    ("grocery", r"instamart|blinkit|grocer"),
    ("dining", r"dineout|dine[ -]?out|\bdining\b|table (booking|reservation)|\bdistrict\b"),
]
NEUTRAL = {r"zomato (money|credit)": r"(zomato|swiggy) (money|credit)",
           r"\bgold\b": r"\bgold\b|swiggy one"}


def neutral(themes: list) -> list:
    out = []
    for key, label, pattern in themes:
        for old, new in NEUTRAL.items():
            pattern = pattern.replace(old, new)
        out.append((key, label, pattern))
    return out


COMP, PRAI = neutral(COMPLAINTS), neutral(PRAISE)
if sum(o != n for o, n in zip(COMPLAINTS + PRAISE, COMP + PRAI)) != len(NEUTRAL):
    raise SystemExit("A brand word in build_report_data.py themes changed; update NEUTRAL in compare.py.")


def load(app: str, label: str) -> list[dict]:
    path = RAW / APPS[app].format(label)
    if not path.exists():
        raise SystemExit(f"Missing {path.relative_to(ROOT)}. Fetch it with fetch_reviews.py --app {app}.")
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    for r in rows:
        r["rating"] = int(r["rating"])
        r["thumbs_up"] = int(r["thumbs_up"] or 0)
        low = r["review_text"].lower()
        r["segment"] = next((k for k, p in SEGMENTS if re.search(p, low)), "food")
    return rows


def two_prop(h1: int, n1: int, h2: int, n2: int) -> dict:
    """Gap = share 2 - share 1 (points), 95% interval, p-value."""
    p1, p2 = (h1 / n1 if n1 else 0), (h2 / n2 if n2 else 0)
    gap = p2 - p1
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2) if n1 and n2 else 0
    pool = (h1 + h2) / (n1 + n2) if n1 + n2 else 0
    se0 = math.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2)) if n1 and n2 else 0
    p = math.erfc(abs(gap) / se0 / math.sqrt(2)) if se0 else 1.0
    return {"gap_pts": round(100 * gap, 1), "ci_low_pts": round(100 * (gap - 1.96 * se), 1),
            "ci_high_pts": round(100 * (gap + 1.96 * se), 1), "p_value": round(p, 4)}


def hours(r: dict) -> float | None:
    if not r["reply_date"]:
        return None
    f = "%d-%m-%Y %H:%M"
    return (datetime.strptime(r["reply_date"], f) - datetime.strptime(r["date"], f)).total_seconds() / 3600


def kpis(rows: list[dict]) -> dict:
    n = len(rows)
    replies = [h for h in (hours(r) for r in rows) if h is not None]
    return {"reviews": n,
            "avg_rating": round(sum(r["rating"] for r in rows) / n, 2) if n else 0,
            "one_star_pct": pct(sum(r["rating"] == 1 for r in rows), n),
            "low_pct": pct(sum(r["rating"] <= 2 for r in rows), n),
            "high_pct": pct(sum(r["rating"] >= 4 for r in rows), n),
            "reply_rate_pct": pct(len(replies), n),
            "median_reply_hours": round(statistics.median(replies), 1) if replies else None}


def kpi_rows(z: list[dict], s: list[dict]) -> list[dict]:
    kz, ks = kpis(z), kpis(s)
    out = []
    counts = {"one_star_pct": lambda r: r["rating"] == 1, "low_pct": lambda r: r["rating"] <= 2,
              "high_pct": lambda r: r["rating"] >= 4, "reply_rate_pct": lambda r: bool(r["reply_text"])}
    better_low = {"one_star_pct", "low_pct", "median_reply_hours"}
    for k in kz:
        row = {"metric": k, "zomato": kz[k], "swiggy": ks[k]}
        if k in counts:
            st = two_prop(sum(map(counts[k], z)), len(z), sum(map(counts[k], s)), len(s))
        elif k == "avg_rating":
            vz = statistics.pvariance([r["rating"] for r in z]) if z else 0
            vs = statistics.pvariance([r["rating"] for r in s]) if s else 0
            gap = ks[k] - kz[k]
            se = math.sqrt(vz / len(z) + vs / len(s)) if z and s else 0
            st = {"gap": round(gap, 2), "ci_low": round(gap - 1.96 * se, 2), "ci_high": round(gap + 1.96 * se, 2),
                  "p_value": round(math.erfc(abs(gap) / se / math.sqrt(2)), 4) if se else 1.0}
        else:
            st = {}
        row.update(st)
        if "p_value" in st:
            clear = st["p_value"] < 0.05
            gap = st.get("gap_pts", st.get("gap", 0))
            swiggy_better = gap < 0 if k in better_low else gap > 0
            row["clear"] = clear
            row["better"] = ("swiggy" if swiggy_better else "zomato") if clear else "no clear gap"
        out.append(row)
    return out


def theme_rows(themes: list, z: list[dict], s: list[dict], stars: set[int], low_wins: bool) -> tuple[list, int, int]:
    zpool, zhits = tag(z, themes, stars)
    spool, shits = tag(s, themes, stars)
    zq, sq = pick_quotes(themes, zhits, low_wins), pick_quotes(themes, shits, low_wins)
    zid = {mask(r["review_text"]): r["review_id"] for h in zhits.values() for r in h}
    sid = {mask(r["review_text"]): r["review_id"] for h in shits.values() for r in h}
    out = []
    for key, label, pattern in themes:
        hz, hs = len(zhits.get(key, [])), len(shits.get(key, []))
        st = two_prop(hz, len(zpool), hs, len(spool))
        enough = len(zpool) >= MIN_BASE and len(spool) >= MIN_BASE and hz + hs >= MIN_HITS
        clear = enough and st["p_value"] < 0.05
        swiggy_better = st["gap_pts"] < 0 if low_wins else st["gap_pts"] > 0
        winner = ("swiggy" if swiggy_better else "zomato") if clear else ("no clear gap" if enough else "not enough data")
        row = {"theme": key, "label": label, "pattern": pattern,
               "zomato_reviews": hz, "zomato_share_pct": pct(hz, len(zpool)),
               "swiggy_reviews": hs, "swiggy_share_pct": pct(hs, len(spool)),
               **st, "enough_data": enough, "clear": clear, "winner": winner}
        for app, q, ids in (("zomato", zq, zid), ("swiggy", sq, sid)):
            text, rating, date = q.get(key, ("", 0, ""))
            row[f"{app}_quote"], row[f"{app}_quote_rating"] = text, rating
            row[f"{app}_quote_date"], row[f"{app}_quote_review_id"] = date, ids.get(text, "")
        out.append(row)
    out.sort(key=lambda r: abs(r["gap_pts"]), reverse=True)
    return out, len(zpool), len(spool)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--label", required=True, help="MM-YYYY or DD-MM-YYYY_to_DD-MM-YYYY")
    label = p.parse_args().label
    periods.bounds(label)
    z_all, s_all = load("zomato", label), load("swiggy", label)
    z = [r for r in z_all if r["segment"] == "food"]
    s = [r for r in s_all if r["segment"] == "food"]

    out_dir = ROOT / "data" / "compare" / label
    out_dir.mkdir(parents=True, exist_ok=True)
    base = [{"label": "compare.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Input", "value": f"{APPS['zomato'].format(label)}, {APPS['swiggy'].format(label)}"},
            {"label": "Period", "value": periods.name(label)},
            {"label": "Scope", "value": "food delivery reviews only; grocery and dining reviews are counted in segments.json"}]

    def write(name, rows, extra=None):
        (out_dir / f"{name}.json").write_text(
            json.dumps({"rows": rows, "meta": base + (extra or [])}, ensure_ascii=False, indent=1))

    seg = []
    for key in ["food"] + [k for k, _ in SEGMENTS]:
        nz = sum(r["segment"] == key for r in z_all)
        ns = sum(r["segment"] == key for r in s_all)
        seg.append({"segment": key, "zomato": nz, "zomato_pct": pct(nz, len(z_all)),
                    "swiggy": ns, "swiggy_pct": pct(ns, len(s_all))})
    write("segments", seg, [{"label": "Rules", "value": json.dumps(SEGMENTS)}])

    k = kpi_rows(z, s)
    write("kpis", k, [{"label": "Test", "value": "two-proportion z-test for shares, z-test on means for avg rating; gap = Swiggy minus Zomato"}])

    comp, cz, cs = theme_rows(COMP, z, s, {1, 2}, True)
    write("complaints", comp, [{"label": "Base", "value": f"1-2 star text reviews: Zomato {cz}, Swiggy {cs}; lower share wins"}])
    prai, pz, ps = theme_rows(PRAI, z, s, {4, 5}, False)
    write("praise", prai, [{"label": "Base", "value": f"4-5 star text reviews: Zomato {pz}, Swiggy {ps}; higher share wins"}])

    print(f"{periods.name(label)}: Zomato {len(z)} / Swiggy {len(s)} food delivery reviews "
          f"(set apart: Zomato {len(z_all) - len(z)}, Swiggy {len(s_all) - len(s)})")
    for name, rows, nz, ns in (("Complaints", comp, cz, cs), ("Praise", prai, pz, ps)):
        print(f"\n{name} (base Zomato {nz}, Swiggy {ns})")
        print(f"{'theme':<9}{'Zomato %':>9}{'Swiggy %':>9}{'gap pts':>9}  95% interval     winner")
        for r in rows:
            print(f"{r['theme']:<9}{r['zomato_share_pct']:>9}{r['swiggy_share_pct']:>9}{r['gap_pts']:>9}  "
                  f"{r['ci_low_pts']:>6} to {r['ci_high_pts']:<6}  {r['winner']}")
    print(f"\nWrote 4 files to {out_dir}")


if __name__ == "__main__":
    main()
