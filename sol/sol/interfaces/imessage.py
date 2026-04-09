"""iMessage bridge for Sol (macOS only).

Reads incoming iMessages from the local Messages database and responds
via AppleScript. This lets you text your mirror soul from any Apple device.

Requirements:
- macOS with Messages app configured
- Full Disk Access granted to Terminal/Python (System Preferences > Privacy)
- Messages database at ~/Library/Messages/chat.db
"""

from __future__ import annotations

import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console

from sol.agents.mirror import MirrorSoul

console = Console()

CHAT_DB = Path.home() / "Library" / "Messages" / "chat.db"

# Apple's epoch starts at 2001-01-01
APPLE_EPOCH_OFFSET = 978307200


def _check_macos() -> None:
    if sys.platform != "darwin":
        raise RuntimeError("iMessage interface is only available on macOS.")
    if not CHAT_DB.exists():
        raise RuntimeError(
            f"Messages database not found at {CHAT_DB}. "
            "Ensure Messages is set up and grant Full Disk Access to your terminal."
        )


def _apple_timestamp_to_unix(ts: int) -> float:
    """Convert Apple's nanosecond timestamp to unix timestamp."""
    if ts > 1e18:  # nanoseconds
        return ts / 1e9 + APPLE_EPOCH_OFFSET
    elif ts > 1e15:  # microseconds
        return ts / 1e6 + APPLE_EPOCH_OFFSET
    else:
        return ts + APPLE_EPOCH_OFFSET


def _get_recent_messages(since_timestamp: float, allowed_contacts: list[str] | None = None) -> list[dict]:
    """Fetch messages received since the given timestamp."""
    conn = sqlite3.connect(str(CHAT_DB))
    conn.row_factory = sqlite3.Row

    query = """
        SELECT
            m.ROWID,
            m.text,
            m.date as date_val,
            m.is_from_me,
            h.id as sender
        FROM message m
        LEFT JOIN handle h ON m.handle_id = h.ROWID
        WHERE m.is_from_me = 0
          AND m.text IS NOT NULL
          AND m.text != ''
        ORDER BY m.date DESC
        LIMIT 50
    """

    messages = []
    for row in conn.execute(query):
        msg_time = _apple_timestamp_to_unix(row["date_val"])
        if msg_time <= since_timestamp:
            continue

        sender = row["sender"] or ""
        if allowed_contacts and sender not in allowed_contacts:
            continue

        messages.append({
            "id": row["ROWID"],
            "text": row["text"],
            "timestamp": msg_time,
            "sender": sender,
        })

    conn.close()
    return list(reversed(messages))  # chronological order


def _send_imessage(recipient: str, text: str) -> bool:
    """Send an iMessage via AppleScript."""
    # Escape for AppleScript
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    script = f'''
    tell application "Messages"
        set targetService to 1st account whose service type = iMessage
        set targetBuddy to participant "{recipient}" of targetService
        send "{escaped}" to targetBuddy
    end tell
    '''
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            timeout=10,
        )
        return True
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        return False


def imessage_loop(mirror: MirrorSoul, config: dict) -> None:
    """Run the iMessage polling loop."""
    _check_macos()

    imsg_cfg = config["interfaces"]["imessage"]
    poll_interval = imsg_cfg.get("poll_interval", 5)
    allowed = imsg_cfg.get("allowed_contacts", []) or None

    last_check = datetime.now(timezone.utc).timestamp()

    console.print(f"[cyan]Sol iMessage bridge started[/cyan]")
    console.print(f"Polling every {poll_interval}s for new messages...")
    if allowed:
        console.print(f"Responding to: {', '.join(allowed)}")
    else:
        console.print("[yellow]Warning: Responding to ALL incoming messages.[/yellow]")

    try:
        while True:
            messages = _get_recent_messages(last_check, allowed)
            for msg in messages:
                console.print(f"\n[green]{msg['sender']}:[/green] {msg['text']}")

                response = mirror.respond(msg["text"])
                console.print(f"[cyan]Sol:[/cyan] {response}")

                if _send_imessage(msg["sender"], response):
                    console.print("[dim]Sent via iMessage[/dim]")
                else:
                    console.print("[red]Failed to send iMessage[/red]")

                last_check = msg["timestamp"]

            if not messages:
                last_check = datetime.now(timezone.utc).timestamp()

            time.sleep(poll_interval)

    except KeyboardInterrupt:
        console.print("\n[cyan]Sol iMessage bridge stopped.[/cyan]")
