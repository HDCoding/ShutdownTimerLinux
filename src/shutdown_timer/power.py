"""The power actions (shut down, restart, suspend, lock) and what this computer allows.

Why not "shutdown -h +X": the GNOME session keeps a "block" inhibitor (to ask about open apps), and newer systemd
refuses a scheduled shutdown because of it. So the app counts down by itself and, at zero, asks logind for an
immediate shutdown that skips inhibitors (`systemctl poweroff --check-inhibitors=no`). For a normal user that needs
the polkit permission "...-ignore-inhibit"; the package installs a rule that grants it to the user sitting at the
computer (data/50-shutdown-timer-linux.rules). Without the rule, it falls back to asking GNOME to shut down.
"""

import os
import subprocess

from gi.repository import Gio, GLib

from .i18n import _

LOGIND = ("org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager")

# Set SHUTDOWN_TIMER_DRY_RUN=1 to try the app without really turning anything off
DRY_RUN = os.environ.get("SHUTDOWN_TIMER_DRY_RUN") == "1"


def action_label(action):
    return {
        "poweroff": _("Shut down"),
        "reboot": _("Restart"),
        "suspend": _("Suspend"),
        "lock": _("Lock screen"),
    }[action]


def action_title(action):
    """Title of the countdown window ("Shutting down in")."""
    return {
        "poweroff": _("Shutting down in"),
        "reboot": _("Restarting in"),
        "suspend": _("Suspending in"),
        "lock": _("Locking in"),
    }[action]


def _logind(method):
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        reply = bus.call_sync(LOGIND[0], LOGIND[1], LOGIND[2], method, None, GLib.VariantType("(s)"),
                              Gio.DBusCallFlags.NONE, 3000, None)
        return reply.unpack()[0]
    except GLib.Error:
        return "na"


def available_actions():
    """Actions this computer can do ("lock" always; suspend only when the hardware allows it)."""
    actions = ["poweroff", "reboot"]
    if _logind("CanSuspend") in ("yes", "challenge"):
        actions.append("suspend")
    actions.append("lock")
    return actions


def runs_without_password(action):
    """True when shutting down/restarting will not stop to ask for a password (the polkit rule is installed or there
    is no session blocking it)."""
    if action not in ("poweroff", "reboot"):
        return True
    return _logind("CanPowerOff" if action == "poweroff" else "CanReboot") == "yes"


def _run(command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)
    return result.returncode == 0, (result.stderr or result.stdout).strip()


def _gnome_session(method):
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync("org.gnome.SessionManager", "/org/gnome/SessionManager", "org.gnome.SessionManager",
                      method, None, None, Gio.DBusCallFlags.NONE, 10000, None)
        return True, ""
    except GLib.Error as error:
        return False, error.message


def _lock():
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver", "Lock",
                      None, None, Gio.DBusCallFlags.NONE, 5000, None)
        return True, ""
    except GLib.Error:
        pass
    session = os.environ.get("XDG_SESSION_ID")
    if session:
        return _run(["loginctl", "lock-session", session])
    return _run(["xdg-screensaver", "lock"])


def execute(action):
    """Does the action now. Returns (worked, message)."""
    if DRY_RUN:
        print(f"[dry run] {action}", flush=True)
        return True, ""
    if action == "lock":
        return _lock()
    if action == "suspend":
        return _run(["systemctl", "suspend", "--check-inhibitors=no", "--no-ask-password"])
    verb = "poweroff" if action == "poweroff" else "reboot"
    ok, message = _run(["systemctl", verb, "--check-inhibitors=no", "--no-ask-password"])
    if ok:
        return ok, message
    # No permission to skip the session's inhibitor: let GNOME close the apps and do it
    ok_gnome, message_gnome = _gnome_session("Shutdown" if action == "poweroff" else "Reboot")
    return (True, "") if ok_gnome else (False, message or message_gnome)
