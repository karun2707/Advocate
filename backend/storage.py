"""Optional durable state snapshot (JSON file).

State survives a restart when STATE_FILE points to a writable path. The
default is data/state.json inside the project; set STATE_FILE=off to disable
(the test suite and ephemeral deploys can disable it). A failed write never
crashes a request — it prints a warning and the app keeps running in memory.
"""
import json
import os
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_OFF = {"", "0", "off", "none", "false", "no"}


def state_path() -> Path | None:
    raw = os.getenv("STATE_FILE", "data/state.json").strip()
    if raw.lower() in _OFF:
        return None
    path = Path(raw)
    return path if path.is_absolute() else _ROOT / path


def save_state(data: dict) -> bool:
    path = state_path()
    if path is None:
        return False
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)
        return True
    except Exception as e:  # pragma: no cover - disk errors are environment specific
        print(f"State save warning: {e}")
        return False


def load_state() -> dict | None:
    path = state_path()
    if path is None or not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception as e:
        print(f"State load warning: {e}")
        return None
