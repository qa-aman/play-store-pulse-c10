"""Add one comment to an existing Jira issue from a jira_comment.json file, and record the comment id in it.

Usage: comment_jira.py <path/to/jira_comment.json>
jira_comment.json: {"key": "KAN-6", "body": "<Jira wiki markup>"}
Reads ATLASSIAN_EMAIL, ATLASSIAN_API_TOKEN, ATLASSIAN_SITE from .env. Refuses if the file already has a comment_id.
User review text goes inside {quote} blocks and is escaped as in create_jira.py.
"""
import base64
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from create_jira import env, escape_quotes  # noqa: E402


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    c = json.loads(path.read_text())
    if c.get("comment_id"):
        sys.exit(f"Already posted: {c['key']} comment {c['comment_id']}")
    e = env()
    site = "https://" + e["ATLASSIAN_SITE"].removeprefix("https://").rstrip("/")
    auth = base64.b64encode(f"{e['ATLASSIAN_EMAIL']}:{e['ATLASSIAN_API_TOKEN']}".encode()).decode()
    req = urllib.request.Request(f"{site}/rest/api/2/issue/{c['key']}/comment",
                                 data=json.dumps({"body": escape_quotes(c["body"])}).encode(), method="POST",
                                 headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json",
                                          "Accept": "application/json"})
    try:
        res = json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as err:
        sys.exit(f"Jira refused: {err.code} {err.read().decode()[:500]}")
    c["comment_id"] = res["id"]
    c["url"] = f"{site}/browse/{c['key']}?focusedCommentId={res['id']}"
    path.write_text(json.dumps(c, indent=1))
    print(c["key"], c["url"])


if __name__ == "__main__":
    main()
