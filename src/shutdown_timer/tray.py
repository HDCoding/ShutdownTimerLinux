"""Icon near the clock (system tray). GTK 4 has no tray icon, so a tiny helper (tray_helper.py, GTK 3 +
AyatanaAppIndicator) runs as a separate process and talks to the app through JSON lines on stdin/stdout. When the
library or the GNOME extension is missing, the app simply works without the icon."""

import json
import os
import sys

from gi.repository import Gio, GLib

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tray_helper.py")


class Tray:
    def __init__(self, on_command, labels, icon):
        self.on_command = on_command
        self.process = None
        self.stdin = None
        self.ready = False  # True once the icon is really showing near the clock
        try:
            self.process = Gio.Subprocess.new(
                [sys.executable, HELPER],
                Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE)
        except GLib.Error:
            return
        self.stdin = self.process.get_stdin_pipe()
        self.stdout = Gio.DataInputStream.new(self.process.get_stdout_pipe())
        self.send({"labels": labels, "icon": icon})
        self._read()

    def _read(self):
        self.stdout.read_line_async(GLib.PRIORITY_DEFAULT, None, self._on_line)

    def _on_line(self, stream, result):
        try:
            line, _length = stream.read_line_finish_utf8(result)
        except GLib.Error:
            line = None
        if line is None:  # helper ended (no tray support)
            self.process = None
            self.ready = False
            self.on_command({"cmd": "gone"})
            return
        try:
            command = json.loads(line)
        except ValueError:
            command = {}
        if command.get("cmd") == "ready":
            self.ready = True
        self.on_command(command)
        self._read()

    def send(self, message):
        if not self.process or not self.stdin:
            return
        try:
            self.stdin.write_all((json.dumps(message) + "\n").encode(), None)
        except GLib.Error:
            self.process = None

    def close(self):
        if self.process:
            self.process.force_exit()
            self.process = None
