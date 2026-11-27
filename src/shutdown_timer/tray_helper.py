#!/usr/bin/python3
"""Icon near the clock for Shutdown Timer Linux (separate process: GTK 3 + AyatanaAppIndicator).

Reads JSON lines on stdin: {"labels": {...}, "icon": "..."} once, then {"time": "01:02:03", "paused": false,
"visible": true} (any of these keys).
Writes JSON lines on stdout when a menu item is clicked: {"cmd": "show" | "hide" | "pause" | "stop"} or
{"cmd": "add", "seconds": 900}. Exits when stdin closes (the app ended).
"""

import json
import sys
import threading

try:
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
    from gi.repository import GLib, Gtk
except (ImportError, ValueError):
    sys.exit(3)


def send(message):
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


class Indicator:
    def __init__(self, labels, icon):
        self.labels = labels
        self.indicator = AppIndicator.Indicator.new("shutdown-timer-linux", icon,
                                                    AppIndicator.IndicatorCategory.APPLICATION_STATUS)
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.indicator.set_title(labels["title"])

        menu = Gtk.Menu()
        self.time_item = Gtk.MenuItem(label="--:--:--", sensitive=False)
        menu.append(self.time_item)
        menu.append(Gtk.SeparatorMenuItem())
        self.visible = True
        self.window_item = Gtk.MenuItem(label=labels["hide"])
        self.window_item.connect("activate", lambda *_: send({"cmd": "hide" if self.visible else "show"}))
        menu.append(self.window_item)
        self.pause_item = self._item(menu, labels["pause"], {"cmd": "pause"})
        for key, seconds in (("add15", 900), ("add30", 1800), ("add60", 3600)):
            self._item(menu, labels[key], {"cmd": "add", "seconds": seconds})
        menu.append(Gtk.SeparatorMenuItem())
        self._item(menu, labels["stop"], {"cmd": "stop"})
        menu.show_all()
        self.indicator.set_menu(menu)

    def _item(self, menu, label, message):
        item = Gtk.MenuItem(label=label)
        item.connect("activate", lambda *_: send(message))
        menu.append(item)
        return item

    def update(self, data):
        if "time" in data:
            self.time_item.set_label(data["time"])
            self.indicator.set_label(data["time"], "00:00:00")
        if "visible" in data:
            self.visible = bool(data["visible"])
            self.window_item.set_label(self.labels["hide" if self.visible else "show"])
        if "paused" in data:
            self.pause_item.set_label(self.labels["resume" if data["paused"] else "pause"])
        return False


def main():
    first = sys.stdin.readline()
    if not first:
        return
    setup = json.loads(first)
    indicator = Indicator(setup["labels"], setup.get("icon", "system-shutdown-symbolic"))
    send({"cmd": "ready"})

    def reader():
        for line in sys.stdin:
            try:
                data = json.loads(line)
            except ValueError:
                continue
            GLib.idle_add(indicator.update, data)
        GLib.idle_add(Gtk.main_quit)

    threading.Thread(target=reader, daemon=True).start()
    Gtk.main()


if __name__ == "__main__":
    main()
