"""Create one Jira issue from a jira.json file and write the key and link back into it.

Usage: create_jira.py <path/to/jira.json> --project KAN
jira.json: {"summary", "description" (Jira wiki markup), "issuetype", "labels"}
Reads ATLASSIAN_EMAIL, ATLASSIAN_API_TOKEN, ATLASSIAN_SITE from .env. Refuses if the file already has a key.
User review text goes inside {quote} blocks; its wiki markup is escaped so it renders as plain text.
"""
import argparse
import base64
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUOTE = re.compile(r"\{quote\}(.*?)\{quote\}", re.S | re.I)
MARKUP = re.compile(r"([{}\[\]|!*_^~])")


def escape_quotes(desc: str) -> str:
    if len(re.findall(r"\{quote\}", desc, re.I)) % 2:
        sys.exit("Refused: unpaired {quote} tag in the description.")
    return QUOTE.sub(lambda m: "{quote}" + MARKUP.sub(r"\\\1", m.group(1).replace("\\", "")) + "{quote}", desc)


def env() -> dict:
    out = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"')
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jira_json")
    p.add_argument("--project", required=True)
    args = p.parse_args()

    path = Path(args.jira_json)
    t = json.loads(path.read_text())
    if t.get("key"):
        sys.exit(f"Already created: {t['key']} {t.get('url')}")
    e = env()
    site = "https://" + e["ATLASSIAN_SITE"].removeprefix("https://").rstrip("/")
    auth = base64.b64encode(f"{e['ATLASSIAN_EMAIL']}:{e['ATLASSIAN_API_TOKEN']}".encode()).decode()
    body = {"fields": {"project": {"key": args.project}, "summary": t["summary"],
                       "description": escape_quotes(t["description"]), "issuetype": {"name": t.get("issuetype", "Task")},
                       "labels": t.get("labels", [])}}
    req = urllib.request.Request(f"{site}/rest/api/2/issue", data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json",
                                          "Accept": "application/json"})
    try:
        res = json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as err:
        sys.exit(f"Jira refused: {err.code} {err.read().decode()[:500]}")
    t["key"], t["url"] = res["key"], f"{site}/browse/{res['key']}"
    path.write_text(json.dumps(t, indent=1))
    print(t["key"], t["url"])


if __name__ == "__main__":
    main()
