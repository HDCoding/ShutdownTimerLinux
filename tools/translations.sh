#!/bin/sh
# Translations: refreshes po/shutdown-timer-linux.pot from the code, updates each po/<language>.po with the new
# texts and compiles them to build/locale (used when running from this folder and by the .deb).
#   tools/translations.sh          update + compile
#   tools/translations.sh compile  only compile
set -eu
cd "$(dirname "$0")/.."
DOMAIN=shutdown-timer-linux

if [ "${1:-}" != "compile" ]; then
    xgettext --language=Python --from-code=UTF-8 --keyword=_ --keyword=N_ --keyword=ngettext:1,2 \
        --add-comments=TRANSLATORS --package-name="Shutdown Timer Linux" --package-version=1.1.0 \
        --msgid-bugs-address=https://github.com/HDCoding/ShutdownTimerLinux/issues \
        --output=po/$DOMAIN.pot src/shutdown_timer/*.py
    for lang in $(cat po/LANGUAGES); do
        if [ -f "po/$lang.po" ]; then
            msgmerge --quiet --update --backup=none --no-fuzzy-matching "po/$lang.po" "po/$DOMAIN.pot"
            msgattrib --no-obsolete --output-file="po/$lang.po" "po/$lang.po"
        else
            msginit --no-translator --locale="$lang.UTF-8" --input="po/$DOMAIN.pot" --output-file="po/$lang.po"
        fi
    done
fi

for lang in $(cat po/LANGUAGES); do
    mkdir -p "build/locale/$lang/LC_MESSAGES"
    msgfmt --check --output-file="build/locale/$lang/LC_MESSAGES/$DOMAIN.mo" "po/$lang.po"
done
echo "translations: $(cat po/LANGUAGES | tr '\n' ' ')"
