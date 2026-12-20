"""PreToolUse guard: in this project email is drafted, never sent. Aman sends every email himself.

Blocks (exit 2, fail closed):
1. Any tool whose name sends, replies or forwards mail (Gmail connector, Outlook, any mail MCP).
2. Any Bash command or MCP call whose input names a mail send, reply or forward action
   (Composio slugs, Gmail API send endpoints), including inside Composio multi-execute calls.
3. Browser and computer-use tools pointed at Gmail or Outlook web, or at a desktop mail app.
4. Writing a file that contains a mail send action, so a script cannot be used to get around 1 and 2.
5. Changing or removing this guard: edits to .claude/hooks/, .claude/settings*.json, and any
   text that turns hooks off.
Creating, reading and listing drafts stays allowed.
"""
import json
import re
import sys

SEND = re.compile(
    r"(GMAIL|OUTLOOK|MAIL)\w*_(SEND|REPLY|FORWARD)\w*"      # Composio slugs
    r"|\bSEND_(DRAFT|EMAIL|MAIL|MESSAGE)\b"
    r"|/messages/send\b|/drafts/send\b|/sendMail\b"           # Gmail and Graph API endpoints
    r"|users\.(messages|drafts)\.send",
    re.I,
)
MAIL_TOOL_NAME = re.compile(r"(gmail|mail|outlook)[^ ]*__(send|reply|forward)|__(send_message|send_email|send_draft|reply|forward)$", re.I)
WEB_MAIL = re.compile(r"mail\.google\.com|outlook\.(live|office)\.com|outlook\.office365\.com|\bMicrosoft Outlook\b|com\.apple\.mail|\"Mail\"", re.I)
SCREEN_TOOL = re.compile(r"browser|chrome|computer-use|playwright|devtools", re.I)
PROTECTED = re.compile(r"\.claude/hooks/|\.claude/settings(\.local)?\.json|disableAllHooks", re.I)
BASH_WRITE = re.compile(r"(^|[\s;&|])(rm|mv|cp|tee|chmod|truncate|ln)\s|>|sed\s+-i|perl\s+-i|open\([^)]*['\"][wa]", re.I)


def block(reason: str) -> None:
    print(f"Blocked by no-send-guard: {reason} In this project emails are only saved as drafts. "
          "Aman reviews and sends every email himself in Gmail.", file=sys.stderr)
    sys.exit(2)


def main() -> None:
    event = json.load(sys.stdin)
    name = event.get("tool_name", "")
    tool_input = event.get("tool_input", {}) or {}
    text = json.dumps(tool_input)

    if MAIL_TOOL_NAME.search(name):
        block(f"{name} sends mail.")
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = str(tool_input.get("file_path", ""))
        if PROTECTED.search(path) or "disableAllHooks" in text:
            block("this would change the guard that stops emails being sent.")
        if SEND.search(text):
            block("this file would contain a mail send action.")
        return
    if name == "Bash":
        cmd = str(tool_input.get("command", ""))
        if SEND.search(cmd):
            block("this command names a mail send action.")
        if PROTECTED.search(cmd) and BASH_WRITE.search(cmd):
            block("this command would change the guard that stops emails being sent.")
        return
    if SCREEN_TOOL.search(name) and WEB_MAIL.search(text):
        block("browser or screen control on a mail app is not allowed here.")
    if SEND.search(text):
        block(f"{name} was asked to run a mail send action.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # fail closed: a guard that crashes must block, not allow
        print(f"no-send-guard could not check this call ({e}), so it is blocked.", file=sys.stderr)
        sys.exit(2)
