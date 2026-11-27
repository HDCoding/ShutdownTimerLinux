#!/bin/sh
# Opens the app without a screen (GTK "broadway" backend), runs a 2-second countdown in dry-run mode (nothing is
# turned off) and checks that it ends by itself. Usage: tests/run-selftest.sh [language, e.g. pt_BR]
set -eu
cd "$(dirname "$0")/.."
tools/translations.sh compile >/dev/null
DISPLAY_NUM=:57
gtk4-broadwayd "$DISPLAY_NUM" >/dev/null 2>&1 &
BROADWAY=$!
trap 'kill $BROADWAY 2>/dev/null' EXIT
sleep 1
CONFIG=$(mktemp -d)
OUT=$(cd src && LANGUAGE="${1:-en}" XDG_CONFIG_HOME="$CONFIG" SHUTDOWN_TIMER_SELFTEST=1 SHUTDOWN_TIMER_DRY_RUN=1 \
    GDK_BACKEND=broadway BROADWAY_DISPLAY="$DISPLAY_NUM" GSETTINGS_BACKEND=memory \
    timeout 30 /usr/bin/python3 -m shutdown_timer 2>&1) || { echo "$OUT"; echo "SELFTEST FAILED"; exit 1; }
rm -rf "$CONFIG"
echo "$OUT"
echo "$OUT" | grep -q "SELFTEST windows ok" && echo "$OUT" | grep -q "\[dry run\] poweroff" && echo "SELFTEST OK"
