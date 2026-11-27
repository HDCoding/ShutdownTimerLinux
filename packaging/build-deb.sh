#!/bin/sh
# Builds the .deb package: build/shutdown-timer-linux_<version>_all.deb
set -eu
umask 022
cd "$(dirname "$0")/.."
NAME=shutdown-timer-linux
APP_ID=io.github.hdcoding.ShutdownTimerLinux
VERSION=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' src/shutdown_timer/__init__.py)
ROOT=build/deb

tools/translations.sh compile >/dev/null
rm -rf "$ROOT"
mkdir -p "$ROOT/DEBIAN" "$ROOT/usr/bin" "$ROOT/usr/share/$NAME/shutdown_timer" \
    "$ROOT/usr/share/applications" "$ROOT/usr/share/icons/hicolor/scalable/apps" "$ROOT/usr/share/metainfo" \
    "$ROOT/usr/share/polkit-1/rules.d" "$ROOT/usr/share/doc/$NAME"

install -m 755 data/$NAME "$ROOT/usr/bin/$NAME"
install -m 644 src/shutdown_timer/*.py "$ROOT/usr/share/$NAME/shutdown_timer/"
install -m 644 data/$APP_ID.desktop "$ROOT/usr/share/applications/"
install -m 644 data/icons/hicolor/scalable/apps/$APP_ID.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/"
install -m 644 data/$APP_ID.metainfo.xml "$ROOT/usr/share/metainfo/"
install -m 644 data/50-$NAME.rules "$ROOT/usr/share/polkit-1/rules.d/"
for lang in $(cat po/LANGUAGES); do
    mkdir -p "$ROOT/usr/share/locale/$lang/LC_MESSAGES"
    install -m 644 "build/locale/$lang/LC_MESSAGES/$NAME.mo" "$ROOT/usr/share/locale/$lang/LC_MESSAGES/"
done
install -m 644 LICENSE "$ROOT/usr/share/doc/$NAME/copyright"

SIZE=$(du -sk --exclude=DEBIAN "$ROOT" | cut -f1)
cat > "$ROOT/DEBIAN/control" <<EOF
Package: $NAME
Version: $VERSION
Architecture: all
Maintainer: HDCoding <juaorok@hotmail.com>
Installed-Size: $SIZE
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.5), gir1.2-ayatanaappindicator3-0.1, systemd, polkitd | policykit-1
Recommends: gnome-shell-extension-appindicator
Section: utils
Priority: optional
Homepage: https://github.com/HDCoding/ShutdownTimerLinux
Description: shut down, restart, suspend or lock the computer after a time
 Pick what to do and when, and let the computer do it by itself: after a
 time (e.g. 3 h 2 min) or at a time of day. Saves your usual time, shows a
 countdown that changes color, notifies before the end and has a right-click
 menu to pause, add time, set a new time or stop. Optional password.
EOF

mkdir -p build
dpkg-deb --root-owner-group -Zxz --build "$ROOT" "build/${NAME}_${VERSION}_all.deb" >/dev/null
echo "build/${NAME}_${VERSION}_all.deb"
