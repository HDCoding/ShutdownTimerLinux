"""Translations (gettext). The texts live in po/<language>.po; the compiled .mo files are looked up in the
installed system folder or, when running from the source folder, in build/locale."""

import gettext
import locale
import os

from . import GETTEXT_DOMAIN

_HERE = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES = [
    os.environ.get("SHUTDOWN_TIMER_LOCALE_DIR", ""),
    os.path.normpath(os.path.join(_HERE, "..", "..", "build", "locale")),
    "/usr/share/locale",
]


def locale_dir():
    for path in _CANDIDATES:
        if path and os.path.isdir(path):
            return path
    return None


try:
    locale.setlocale(locale.LC_ALL, "")
except locale.Error:
    pass

_translation = gettext.translation(GETTEXT_DOMAIN, localedir=locale_dir(), fallback=True)
_ = _translation.gettext
ngettext = _translation.ngettext


def N_(message):
    """Marks a text for translation without translating it yet (translated later with _())."""
    return message
