"""
core/store.py — small on-disk memory (bot_state.json) for things that must
survive a restart: AFK, reminders, AI cooldowns, EPL scheduler state, the
current box channel and the stream guard switch.

    store.get("afk", {})      -> last saved value
    store.put("afk", {...})   -> saved right away (only written if it changed)

Values must be plain JSON (dict keys become strings). Deliberately NOT saved:
confession authors and deleted messages (/snipe), which are private.
"""
import copy
import json
import os
from datetime import datetime, timezone

STATE_FILE = "bot_state.json"
_data: dict = {}


def _load() -> None:
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict):
            raise ValueError("not a JSON object")
        _data.update(loaded)
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        print(f"⚠️  Couldn't read {STATE_FILE}: {e} — starting fresh.")
        try:
            os.replace(STATE_FILE, STATE_FILE + ".bad")     # keep it for a look
        except OSError:
            pass


def get(name: str, default=None):
    return copy.deepcopy(_data.get(name, default))


def put(name: str, value) -> None:
    value = json.loads(json.dumps(value))       # a plain copy, as it will be read back
    if name in _data and _data[name] == value:
        return
    _data[name] = value
    tmp = STATE_FILE + ".tmp"
    try:
        # Write a new file, then swap it in: a crash mid-write can't corrupt it.
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_data, f, indent=1, ensure_ascii=False)
        os.replace(tmp, STATE_FILE)
    except OSError as e:
        print(f"⚠️  Couldn't save {STATE_FILE}: {e}")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def is_recent(iso: str | None, hours: float) -> bool:
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() < hours * 3600
    except (TypeError, ValueError):
        return False


_load()
