"""Which service the kit generates with: "backend" is "flow" (Google Flow) or "vizcom".

config.json holds the shared defaults and is tracked by git. What belongs to one person (the chosen service, their Vizcom
file links and IDs) goes in config.local.json, which git ignores."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config.json")
LOCAL = os.path.join(ROOT, "config.local.json")
NAMES = {"flow": "Google Flow", "vizcom": "Vizcom"}
VIZCOM_KEYS = ("org_id", "file_url", "studio_url", "video_url")


def _read(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{os.path.basename(path)} must hold a JSON object")
    return data


def load_local():
    """This computer's own settings ({} before setup)."""
    return _read(LOCAL) if os.path.exists(LOCAL) else {}


def load():
    """config.json with this computer's settings on top."""
    base, local = _read(CONFIG), load_local()
    return {**base, **local, "vizcom": {**(base.get("vizcom") or {}), **(local.get("vizcom") or {})}}


def _save_local(changes):
    tmp = f"{LOCAL}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({**load_local(), **changes}, f, indent=1)
    os.replace(tmp, LOCAL)


def active():
    """The provider the user has set. An unreadable config is an error, never a silent switch to the other service."""
    p = load().get("backend", "flow")
    if p not in NAMES:
        raise ValueError(f'config.json "backend" is {p!r}: it must be one of {", ".join(NAMES)}')
    return p


def missing_setup(p):
    """The config keys provider p still needs."""
    if p != "vizcom":
        return []
    viz = load().get("vizcom") or {}
    return [k for k in VIZCOM_KEYS if not viz.get(k)]


def switch(p):
    """Make p the active provider."""
    if p not in NAMES:
        raise ValueError(f"unknown provider {p!r}: choose {' or '.join(NAMES)}")
    _save_local({"backend": p})


def save_vizcom(values):
    """Store the Vizcom file links and IDs that setup found."""
    unknown = set(values) - set(VIZCOM_KEYS)
    if unknown:
        raise ValueError(f"unknown Vizcom settings: {', '.join(sorted(unknown))}")
    _save_local({"vizcom": {**(load_local().get("vizcom") or {}), **values}})
