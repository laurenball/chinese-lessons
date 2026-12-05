"""Runs in the background every 30 min (via launchd).

- From the morning hour on, makes sure today's lesson exists (generates it if not), unless the last
  lesson hasn't been opened yet: then that one is offered again instead of writing a new one.
- Shows a reminder: "Open" / "Later" (2 h) / "Not today".
  If you ignore the reminder it counts as "Later".
- Stays quiet once you've opened today's lesson, or after the quiet hour.
"""
import datetime as dt
import subprocess
import sys

import core


def dialog(title, text):
    script = f'''display dialog "{text}" with title "{title}" buttons {{"Not today", "Later", "好! Let’s go"}} default button "好! Let’s go" giving up after 900'''
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    out = r.stdout
    if "Let’s go" in out:
        return "open"
    if "Not today" in out:
        return "dismiss"
    return "later"  # "Later", ignored, or dialog failed


def main(force=False):
    cfg = core.config()
    now = dt.datetime.now()
    if not force and not (cfg["morning_hour"] <= now.hour < cfg["quiet_hour"]):
        return
    date = core.current_lesson_id()

    lesson = core.generate(date)  # no-op if it already exists
    if not lesson:
        return  # still generating elsewhere; next tick will catch it

    con = core.db()
    row = con.execute("SELECT opened_at FROM lessons WHERE date=?", (date,)).fetchone()
    if row and row["opened_at"]:
        return
    if core.get_state(con, "dismissed") == core.today():
        return
    snooze = core.get_state(con, "snooze_until")
    if not force and snooze and dt.datetime.fromisoformat(snooze) > now:
        return

    t = lesson.get("title", {})
    title = f"{t.get('h', '')} · {t.get('en', '')}".replace('"', "'").replace("\\", "")
    intro = "早上好 zǎoshang hǎo!\\nYour last conversation is still waiting for you:" if date[:10] != core.today() else "早上好 zǎoshang hǎo!\\nToday’s conversation is ready:"
    choice = dialog("Chinese 🍵", f"{intro}\\n\\n{title}\\n\\nShall we?")
    if choice == "open":
        subprocess.run(["open", f"http://localhost:{cfg['port']}"])
    elif choice == "dismiss":
        core.set_state(con, "dismissed", core.today())
    else:
        until = dt.datetime.now() + dt.timedelta(minutes=cfg["snooze_minutes"])
        core.set_state(con, "snooze_until", until.isoformat(timespec="seconds"))


if __name__ == "__main__":
    main(force="--force" in sys.argv)
