"""Check an email.json against the draft-email rules. Exit 1 on any failure.

Usage: check_email.py emails/<folder>/email.json
Links must be written as [words](https://...). A bare URL fails.
Writes email.txt beside it (subject + body, links as "words (url)") and runs ~/.claude/scripts/slop_check.py on it.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SLOP = Path.home() / ".claude" / "scripts" / "slop_check.py"
AUDIENCES = {p.stem for p in (SKILL / "references" / "audiences").glob("*.md")}
GOALS = {p.stem for p in (SKILL / "references" / "goals").glob("*.md")}
MULTI_QUESTION_GOALS = {"negotiate", "bad-news", "sell"}
GREETING = re.compile(r"^(hi|hello|hey|dear|good (morning|afternoon|evening))\b", re.I)
CONTRACTION = re.compile(r"\b\w+(n['’]t|['’](re|ve|ll|m|d))\b|\b(it|that|what|there|here|let|he|she|who|where)['’]s\b", re.I)
NUMBER = re.compile(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)*(?:-\d{2}-\d{4})?")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
EMAIL = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")


def word_limit(audience: str) -> int:
    m = re.search(r"Word limit: (\d+)", (SKILL / "references" / "audiences" / f"{audience}.md").read_text())
    return int(m.group(1))


def sentences(text: str) -> list[str]:
    flat = re.sub(r"\s+", " ", text).strip()
    return [s for s in re.split(r"(?<=[.?!:])\s+(?=[A-Z0-9])", flat) if s]


def main() -> None:
    path = Path(sys.argv[1])
    e = json.loads(path.read_text(encoding="utf-8"))
    fails, warns = [], []

    aud, goal = e.get("audience"), e.get("goal")
    if aud not in AUDIENCES:
        sys.exit(f"audience must be one of {sorted(AUDIENCES)}")
    if goal not in GOALS:
        sys.exit(f"goal must be one of {sorted(GOALS)}")
    subject, body, ask = e.get("subject", "").strip(), e.get("body", "").strip(), e.get("ask", "").strip()

    for a in e.get("to", []) + e.get("cc", []):
        if not EMAIL.match(a):
            fails.append(f"not an email address: {a!r}")

    if not subject:
        fails.append("subject is empty")
    elif len(subject) > 70:
        fails.append(f"subject is {len(subject)} characters, limit 70")

    lines = body.splitlines()
    personal = e.get("voice") == "personal"
    if not personal and not re.search(r"\n\s*Best,\s*\n\s*Aman\s*$", body):
        fails.append('body must end with "Best," then "Aman"')
    core_lines = lines[1:] if lines and GREETING.match(lines[0].strip()) else lines
    core = "\n".join(core_lines)
    core = re.sub(r"\n\s*Best,\s*\n\s*Aman\s*$", "", core)
    core = LINK.sub(r"\1", core)
    words = len(re.findall(r"\S+", core))
    limit = word_limit(aud)
    if words > limit:
        fails.append(f"body is {words} words, limit for {aud} is {limit}")

    if ask:
        flat_body = re.sub(r"\s+", " ", body)
        if re.sub(r"\s+", " ", ask) not in flat_body:
            fails.append("ask is not in the body word for word")
        else:
            first_two = " ".join(sentences(core)[:2])
            if re.sub(r"\s+", " ", ask)[:60] not in first_two:
                fails.append("ask is not in the first 2 sentences after the greeting")
    elif goal != "inform":
        fails.append(f"goal {goal} needs an ask")

    bare = re.findall(r"https?://\S+", LINK.sub(" ", body))
    if bare:
        fails.append("bare link, write it as [words](url) so it shows as a hyperlink: " + ", ".join(bare))

    q = body.count("?")
    if q > (3 if goal in MULTI_QUESTION_GOALS else 1):
        fails.append(f"{q} question marks: keep one ask per email")

    text = subject + "\n" + body
    for name, pat in [("contraction", CONTRACTION), ("em or en dash", re.compile(r"[—–]")),
                      ("semicolon", re.compile(r";")),
                      ("ISO date", re.compile(r"\b\d{4}-\d{2}-\d{2}\b")),
                      ("US date", re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"))]:
        hits = [m.group(0) for m in pat.finditer(text)]
        if hits:
            fails.append(f"{name}: {', '.join(sorted(set(hits)))}")

    src_text = ""
    for s in e.get("sources", []):
        p = Path(s)
        if not p.exists():
            fails.append(f"source not found: {s}")
        else:
            src_text += p.read_text(encoding="utf-8", errors="ignore")
    src_norm = src_text.replace(",", "")
    ok = " ".join(str(x) for x in e.get("numbers_ok", [])).replace(",", "")
    unsourced = []
    for m in NUMBER.finditer(re.sub(r"https?://\S+", " ", text)):
        n = m.group(0).rstrip(".,").replace(",", "")
        if not n or (n.isdigit() and int(n) < 10):
            continue
        if n not in src_norm and n not in ok:
            unsourced.append(m.group(0).rstrip(".,"))
    if unsourced:
        fails.append("numbers not in any source or numbers_ok: " + ", ".join(sorted(set(unsourced))))

    txt = path.parent / "email.txt"
    txt.write_text(f"Subject: {subject}\n\n{LINK.sub(r'\1 (\2)', body)}\n", encoding="utf-8")
    if SLOP.exists():
        r = subprocess.run([sys.executable, str(SLOP), str(txt)], capture_output=True, text=True)
        if r.returncode != 0:
            fails.append("slop_check failed:\n" + r.stdout.strip())
        elif "warn" in r.stdout.lower():
            warns.append(r.stdout.strip())
    else:
        warns.append(f"{SLOP} not found, style check skipped")

    print(f"{aud} / {goal}: subject {len(subject)} chars, body {words}/{limit} words, {q} question mark(s)")
    for w in warns:
        print("WARN", w)
    if fails:
        for f in fails:
            print("FAIL", f)
        sys.exit(1)
    print(f"PASS, wrote {txt}")


if __name__ == "__main__":
    main()
