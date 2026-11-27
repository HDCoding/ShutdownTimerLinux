"""Small dialogs: password and new time."""

import hashlib
import hmac
import os

from gi.repository import Adw, Gtk

from .i18n import _
from .timer_core import parse_hms


def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    return salt, hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def check_password(password, salted):
    salt, digest = salted
    return hmac.compare_digest(hash_password(password, salt)[1], digest)


def _entry_dialog(heading, body, entries, ok_label):
    dialog = Adw.AlertDialog(heading=heading, body=body)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    for entry in entries:
        box.append(entry)
    dialog.set_extra_child(box)
    dialog.add_response("cancel", _("Cancel"))
    dialog.add_response("ok", ok_label)
    dialog.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
    dialog.set_default_response("ok")
    dialog.set_close_response("cancel")
    for entry in entries:
        entry.set_property("activates-default", True)
    return dialog


def ask_new_password(parent, on_done):
    """Asks for a password twice; calls on_done(salted_hash) or nothing when cancelled."""
    first = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=_("Password"))
    second = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=_("Repeat the password"))
    dialog = _entry_dialog(_("Protect with a password"),
                           _("Stopping, pausing or changing the timer will ask for this password."),
                           [first, second], _("Start"))

    def on_response(dialog, response):
        if response != "ok":
            return
        if not first.get_text():
            _message(parent, _("The password is empty."))
        elif first.get_text() != second.get_text():
            _message(parent, _("The passwords are different."))
        else:
            on_done(hash_password(first.get_text()))

    dialog.connect("response", on_response)
    dialog.present(parent)


def ask_password(parent, salted, on_ok):
    """Asks the password set at start; calls on_ok() only when it is right."""
    entry = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=_("Password"))
    dialog = _entry_dialog(_("Password"), _("This timer is protected. Type the password to continue."),
                           [entry], _("Unlock"))

    def on_response(dialog, response):
        if response != "ok":
            return
        if check_password(entry.get_text(), salted):
            on_ok()
        else:
            _message(parent, _("Wrong password. The timer was not changed."))

    dialog.connect("response", on_response)
    dialog.present(parent)


def ask_new_time(parent, on_done):
    """Asks for a new time ("1:30" or "90" minutes); calls on_done(seconds)."""
    entry = Gtk.Entry(placeholder_text=_("e.g. 1:30 or 90"))
    dialog = _entry_dialog(_("New time"),
                           _("Hours and minutes (1:30) or only minutes (90). It replaces the current time."),
                           [entry], _("Change"))

    def on_response(dialog, response):
        if response != "ok":
            return
        seconds = parse_hms(entry.get_text())
        if seconds is None:
            _message(parent, _("That is not a valid time."))
        else:
            on_done(seconds)

    dialog.connect("response", on_response)
    dialog.present(parent)


def confirm(parent, heading, body, yes_label, on_yes, destructive=True):
    dialog = Adw.AlertDialog(heading=heading, body=body)
    dialog.add_response("no", _("No"))
    dialog.add_response("yes", yes_label)
    dialog.set_response_appearance(
        "yes", Adw.ResponseAppearance.DESTRUCTIVE if destructive else Adw.ResponseAppearance.SUGGESTED)
    dialog.set_default_response("no")
    dialog.set_close_response("no")
    dialog.connect("response", lambda d, r: on_yes() if r == "yes" else None)
    dialog.present(parent)


def _message(parent, text):
    dialog = Adw.AlertDialog(heading=text)
    dialog.add_response("ok", _("OK"))
    dialog.present(parent)


message = _message
