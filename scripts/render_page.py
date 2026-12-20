"""Fill the leadership report template for one period and prepare the dashboard documents.

Reads data/report/<label>/{kpis.json,narrative.json} and .claude/skills/play-store-pulse/assets/dashboard.html.
Writes data/report/<label>/index.html.
With --blobs <json file of {dataset: "/_blob/<id>"}> it also writes data/report/<label>/db/*.json,
one JSON object per dashboard document, ready for one ArtifactData batch (file_path entries).

narrative.json: {"headline": str, "version_note": str, "asks": [{"title": str, "body": str}, x3]}
"""
import argparse
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import periods  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / ".claude" / "skills" / "play-store-pulse" / "assets" / "dashboard.html"
DATASETS = {
    "kpis": ("Headline numbers", "Review count, average rating, 1 star share and reply rate for the period, with the previous period and the change."),
    "complaints": ("Complaint themes", "Share of 1 and 2 star reviews with text that mention each issue, with the change and one masked quote."),
    "praise": ("Praise themes", "Share of 4 and 5 star reviews with text that mention each theme, with the change."),
    "stars": ("Star mix", "Reviews by star rating, with the previous period's share."),
    "daily": ("Daily rating", "Reviews, average rating and 1 star share for each day of the period."),
    "versions": ("Rating by app version", "App versions with enough reviews in the period: count, average rating and 1 star share."),
}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--label", required=True)
    p.add_argument("--blobs", help="JSON file mapping each dataset id to its /_blob/<id> url")
    args = p.parse_args()

    d = ROOT / "data" / "report" / args.label
    k = json.loads((d / "kpis.json").read_text())["rows"][0]
    n = json.loads((d / "narrative.json").read_text())
    if not k.get("prev_name"):
        raise SystemExit("No previous period in kpis.json: fetch with --compare and rebuild.")
    if len(n.get("asks", [])) != 3 or not n.get("headline") or not n.get("version_note"):
        raise SystemExit("narrative.json needs headline, version_note and exactly 3 asks.")

    e = html.escape
    asks = "\n".join(f'      <div class="ask"><h3>{e(a["title"])}</h3><p>{e(a["body"])}</p></div>' for a in n["asks"])
    js = lambda s: s.replace("\\", "\\\\").replace("'", "\\'")  # noqa: E731
    fill = {
        "{{RANGE}}": e(periods.range_text(args.label)),
        "{{HEADLINE}}": e(n["headline"]),
        "{{PREV}}": e(k["prev_name"]),
        "{{PREV_JS}}": js(k["prev_name"]),
        "{{PERIOD}}": e(k["period_name"]),
        "{{PERIOD_JS}}": js(k["period_name"]),
        "{{MIN_VER}}": str(k["min_version_reviews"]),
        "{{VERSION_NOTE}}": e(n["version_note"]),
        "{{ASKS}}": asks,
    }
    page = TEMPLATE.read_text()
    for a, b in fill.items():
        page = page.replace(a, b)
    (d / "index.html").write_text(page)
    print(f"Wrote {d / 'index.html'}")

    if not args.blobs:
        return
    blobs = json.loads(Path(args.blobs).read_text())
    missing = set(DATASETS) - set(blobs)
    if missing:
        raise SystemExit(f"--blobs is missing {sorted(missing)}")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db = d / "db"
    db.mkdir(exist_ok=True)
    (db / "meta.json").write_text(json.dumps({"title": f"Zomato Play Store pulse {k['period_name']}", "lang": "en"}))
    (db / "index.json").write_text(json.dumps({"text": page}))
    for ds, (title, desc) in DATASETS.items():
        (db / f"{ds}.json").write_text(json.dumps({
            "title": title, "description": desc,
            "source": {"kind": "file", "url": blobs[ds], "name": f"{ds}.json", "format": "json"},
            "updated": {"at": now, "by": "build_report_data.py"}, "fixed": True}))
    print(f"Wrote 8 documents to {db}")


if __name__ == "__main__":
    main()
