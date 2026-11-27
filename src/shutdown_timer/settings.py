"""Saved settings: what the window shows when it opens (the user's usual time, e.g. 3 h 2 min)."""

import dataclasses
import json
import os

from . import GETTEXT_DOMAIN

ACTIONS = ("poweroff", "reboot", "suspend", "lock")
MODES = ("countdown", "time_of_day")


@dataclasses.dataclass
class Settings:
    action: str = "poweroff"
    mode: str = "countdown"
    hours: int = 1
    minutes: int = 0
    use_password: bool = False
    language: str = ""  # "" = same as the system

    def clean(self):
        if self.action not in ACTIONS:
            self.action = "poweroff"
        if self.mode not in MODES:
            self.mode = "countdown"
        limit = 23 if self.mode == "time_of_day" else 99
        self.hours = min(max(int(self.hours), 0), limit)
        self.minutes = min(max(int(self.minutes), 0), 59)
        self.use_password = bool(self.use_password)
        self.language = str(self.language or "")
        if not all(c.isalnum() or c in "_@-" for c in self.language):
            self.language = ""
        return self


def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, GETTEXT_DOMAIN, "settings.json")


def load(path=None):
    path = path or config_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return Settings()
    known = {field.name for field in dataclasses.fields(Settings)}
    try:
        return Settings(**{k: v for k, v in data.items() if k in known}).clean()
    except (TypeError, ValueError):
        return Settings()


def save(settings, path=None):
    path = path or config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dataclasses.asdict(settings.clean()), f, indent=2)
    os.replace(tmp, path)
