"""Translations (gettext). The texts live in po/<language>.po; the compiled .mo files are looked up in the
installed system folder or, when running from the source folder, in build/locale.

The language follows the system unless the person picks one in the app (saved in the settings)."""

import gettext
import glob
import locale
import os

from . import GETTEXT_DOMAIN

_HERE = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES = [
    os.environ.get("SHUTDOWN_TIMER_LOCALE_DIR", ""),
    os.path.normpath(os.path.join(_HERE, "..", "..", "build", "locale")),
    "/usr/share/locale",
]
_SYSTEM_LANGUAGE = os.environ.get("LANGUAGE")

LANGUAGE_NAME_KEY = "English"  # its translation is the language's own name (see the end of this file)


def locale_dir():
    for path in _CANDIDATES:
        if path and os.path.isdir(path) and glob.glob(os.path.join(path, "*", "LC_MESSAGES",
                                                                   GETTEXT_DOMAIN + ".mo")):
            return path
    return None


try:
    locale.setlocale(locale.LC_ALL, "")
except locale.Error:
    pass

_translation = gettext.translation(GETTEXT_DOMAIN, localedir=locale_dir(), fallback=True)


def set_language(code):
    """code = "" follows the system; "en" forces English; otherwise a folder name in the locale dir ("pt_BR")."""
    global _translation
    if code:
        os.environ["LANGUAGE"] = code  # also used by GTK for its own few texts
        languages = [code]
    else:
        if _SYSTEM_LANGUAGE is None:
            os.environ.pop("LANGUAGE", None)
        else:
            os.environ["LANGUAGE"] = _SYSTEM_LANGUAGE
        languages = None
    _translation = gettext.translation(GETTEXT_DOMAIN, localedir=locale_dir(), languages=languages, fallback=True)


def available_languages():
    """[(code, name in its own language)], English first, then the installed translations by name."""
    found = [("en", "English")]
    folder = locale_dir()
    if folder:
        for mo in glob.glob(os.path.join(folder, "*", "LC_MESSAGES", GETTEXT_DOMAIN + ".mo")):
            code = mo.split(os.sep)[-3]
            name = gettext.translation(GETTEXT_DOMAIN, localedir=folder, languages=[code],
                                       fallback=True).gettext(LANGUAGE_NAME_KEY)
            found.append((code, code if name == LANGUAGE_NAME_KEY else name))
    return found[:1] + sorted(found[1:], key=lambda item: item[1].lower())


def _(message):
    return _translation.gettext(message)


def ngettext(singular, plural, n):
    return _translation.ngettext(singular, plural, n)


def N_(message):
    """Marks a text for translation without translating it yet (translated later with _())."""
    return message


# TRANSLATORS: write the name of YOUR language, in your language (e.g. "Português (Brasil)", "日本語").
# It is shown in the language list of the app.
N_("English")
