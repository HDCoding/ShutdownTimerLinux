"""The application: owns the timer and connects the windows, the notifications and the tray icon."""

import datetime
import os
import sys

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from . import APP_ID, VERSION, WEBSITE, dialogs, i18n, power, settings
from .countdown_window import CountdownWindow
from .i18n import _, ngettext
from .main_window import MainWindow
from .timer_core import Countdown, crossed_marks, format_hms
from .tray import Tray

CSS = """
.countdown-time { font-size: 56px; font-weight: 800; font-feature-settings: "tnum"; }
.countdown-hint { opacity: 0.75; }
window.countdown headerbar { background: transparent; box-shadow: none; color: inherit; }
window.countdown.stage-green  { background-color: #26a269; color: #ffffff; }
window.countdown.stage-yellow { background-color: #f5c211; color: #241f31; }
window.countdown.stage-orange { background-color: #e66100; color: #ffffff; }
window.countdown.stage-red    { background-color: #c01c28; color: #ffffff; }
window.countdown.stage-black  { background-color: #000000; color: #ffffff; }
"""

SOURCE_ICONS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data",
                                             "icons"))


class Application(Adw.Application):
    def __init__(self):
        flags = Gio.ApplicationFlags.DEFAULT_FLAGS
        if os.environ.get("SHUTDOWN_TIMER_SELFTEST") == "1":
            flags |= Gio.ApplicationFlags.NON_UNIQUE  # never talk to a copy the user has open
        super().__init__(application_id=APP_ID, flags=flags)
        self.timer = None
        self.action = None
        self.salted = None
        self.window = None
        self.main_window = None
        self.tray = None
        self.tick_id = 0
        self.inhibit_cookie = 0
        self.last_seconds = None
        self.selftest = os.environ.get("SHUTDOWN_TIMER_SELFTEST") == "1"

    # --- startup ----------------------------------------------------------------------------------------------

    def do_startup(self):
        Adw.Application.do_startup(self)
        i18n.set_language(settings.load().language)
        GLib.set_application_name(_("Shutdown Timer"))
        provider = Gtk.CssProvider()
        provider.load_from_string(CSS)
        display = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        if os.path.isdir(SOURCE_ICONS):  # running from the source folder
            Gtk.IconTheme.get_for_display(display).add_search_path(SOURCE_ICONS)

        self._action("about", self.on_about)
        self._action("language", self.on_language)
        self._action("show", lambda *_: self.show_countdown())
        self._action("pause", lambda *_: self.guarded(self.toggle_pause))
        self._action("reset", lambda *_: self.guarded(self.reset))
        self._action("new-time", lambda *_: self.guarded(self.ask_new_time))
        self._action("add", lambda a, v: self.guarded(lambda: self.add(v.get_int32())), GLib.VariantType("i"))
        self._action("hide", lambda *_: self.hide_countdown())
        self._action("stop", lambda *_: self.ask_stop(self.window))
        self.set_accels_for_action("app.stop", ["<Ctrl>q"])

    def _action(self, name, callback, parameter_type=None):
        action = Gio.SimpleAction.new(name, parameter_type)
        action.connect("activate", callback)
        self.add_action(action)

    def do_activate(self):
        if self.timer:
            self.show_countdown()
            return
        if not self.main_window:
            self.main_window = MainWindow(self)
            self.main_window.connect("close-request", self._forget_main)
        self.main_window.present()
        if self.selftest:
            GLib.timeout_add(300, self._selftest_start)

    def _forget_main(self, *args):
        self.main_window = None
        return False

    # --- timer ------------------------------------------------------------------------------------------------

    def start_timer(self, action, seconds, salted):
        self.action, self.salted = action, salted
        self.timer = Countdown(seconds)
        self.last_seconds = None
        self.hold()
        self.window = CountdownWindow(self, action)
        self.window.connect("notify::visible", self._on_visible)
        if self.main_window:
            main, self.main_window = self.main_window, None
            main.destroy()
        self.window.present()
        # Keeps the computer awake until the end (except when the action itself is suspending)
        if action != "suspend":
            self.inhibit_cookie = self.inhibit(self.window, Gtk.ApplicationInhibitFlags.SUSPEND,
                                               _("A shutdown timer is running"))
        self.tray = None if self.selftest else Tray(self.on_tray_command, {
            "title": _("Shutdown Timer"), "show": _("Show countdown"), "hide": _("Hide countdown"), "pause": _("Pause"),
            "resume": _("Resume"), "add15": _("+15 minutes"), "add30": _("+30 minutes"), "add60": _("+1 hour"),
            "stop": _("Stop and exit"),
        }, "system-shutdown-symbolic")
        self.tick()
        self.tick_id = GLib.timeout_add(200, self.tick)

    def end_text(self):
        end = self.timer.end_time()
        if end.date() == datetime.date.today():
            return _("at %s") % end.strftime("%H:%M")
        return _("on %(date)s at %(time)s") % {"date": end.strftime("%d/%m"), "time": end.strftime("%H:%M")}

    def tick(self):
        if not self.timer:
            return False
        seconds = self.timer.remaining_seconds()
        if seconds != self.last_seconds:
            if self.last_seconds is not None:
                for mark in crossed_marks(self.last_seconds, seconds):
                    self.notify_left(mark)
            self.last_seconds = seconds
            self.window.update(seconds, self.end_text(), self.timer.paused)
            if self.tray:
                self.tray.send({"time": format_hms(seconds), "paused": self.timer.paused})
        if self.timer.finished():
            self.finish()
            return False
        return True

    def refresh(self):
        self.last_seconds = None
        self.window.set_paused(self.timer.paused)
        if self.tray:
            self.tray.send({"paused": self.timer.paused})
        self.tick()

    def toggle_pause(self):
        if self.timer.paused:
            self.timer.resume()
        else:
            self.timer.pause()
        self.refresh()

    def reset(self):
        self.timer.reset()
        self.refresh()

    def add(self, seconds):
        self.timer.add(seconds)
        self.refresh()

    def ask_new_time(self):
        self.show_countdown()
        dialogs.ask_new_time(self.window, lambda seconds: (self.timer.replace(seconds), self.refresh()))

    def finish(self):
        action = self.action
        self._stop_running()
        ok, message = power.execute(action)
        if ok:
            GLib.timeout_add(1500, self.quit_now)
            return
        self.window.present()
        dialogs.message(self.window, _("It did not work: %s") % (message or _("unknown error")))

    def _stop_running(self):
        if self.tick_id:
            GLib.source_remove(self.tick_id)
            self.tick_id = 0
        if self.inhibit_cookie:
            self.uninhibit(self.inhibit_cookie)
            self.inhibit_cookie = 0
        if self.tray:
            self.tray.close()
            self.tray = None
        self.timer = None

    def quit_now(self):
        self.release()
        self.quit()
        return False

    # --- stopping, hiding, password ---------------------------------------------------------------------------

    def guarded(self, callback):
        """Runs callback, asking the start password first when the timer is protected."""
        if not self.timer:
            return
        if not self.salted:
            callback()
            return
        self.show_countdown()
        dialogs.ask_password(self.window, self.salted, callback)

    def ask_stop(self, parent):
        if not self.timer:
            self.quit_now()
            return
        self.show_countdown()
        dialogs.confirm(parent or self.window, _("Stop the timer?"),
                        _("The computer will not be turned off."), _("Stop"),
                        lambda: self.guarded(self.stop))

    def stop(self):
        self._stop_running()
        self.notify(_("Timer stopped"), _("Nothing will happen to the computer."))
        self.window.destroy()
        self.quit_now()

    def hide_countdown(self):
        """Hides the window when the icon near the clock is there to bring it back; otherwise only minimizes it, so
        it stays in the dock / Alt+Tab and never gets lost."""
        if not self.window:
            return
        if self.tray and self.tray.ready:
            self.window.set_visible(False)
            self.notify(_("Still counting"), _("Click the icon near the clock to see the countdown again."))
        else:
            self.window.minimize()
            self.notify(_("Still counting"), _("The countdown was minimized. Click its icon in the dock to see it."))

    def _on_visible(self, window, _param):
        """Tells the icon near the clock whether its menu should offer "Show" or "Hide"."""
        if self.tray:
            self.tray.send({"visible": window.get_visible()})

    def show_countdown(self):
        if self.window:
            self.window.present()

    def on_tray_command(self, command):
        name = command.get("cmd")
        if name == "show":
            self.show_countdown()
        elif name == "hide":
            self.hide_countdown()
        elif name == "pause":
            self.guarded(self.toggle_pause)
        elif name == "add":
            self.guarded(lambda: self.add(int(command.get("seconds", 0))))
        elif name == "stop":
            self.ask_stop(self.window)

    # --- notifications ----------------------------------------------------------------------------------------

    def notify(self, title, body):
        notification = Gio.Notification.new(title)
        notification.set_body(body)
        self.send_notification(None, notification)

    def notify_left(self, mark):
        if mark >= 3600:
            text = ngettext("%d hour left", "%d hours left", mark // 3600) % (mark // 3600)
        elif mark >= 60:
            text = ngettext("%d minute left", "%d minutes left", mark // 60) % (mark // 60)
        else:
            text = ngettext("%d second left", "%d seconds left", mark) % mark
        notification = Gio.Notification.new(power.action_title(self.action) + " " + format_hms(mark))
        notification.set_body(text)
        notification.add_button(_("+15 minutes"), "app.add(900)")
        notification.add_button(_("Show"), "app.show")
        self.send_notification("left", notification)

    # --- language ---------------------------------------------------------------------------------------------

    def on_language(self, *args):
        parent = self.get_active_window()
        dialogs.ask_language(parent, i18n.available_languages(), settings.load().language,
                             WEBSITE + "#translate-it-into-your-language", self.change_language)

    def change_language(self, code):
        saved = settings.load()
        saved.language = code
        settings.save(saved)
        i18n.set_language(code)
        GLib.set_application_name(_("Shutdown Timer"))
        if self.main_window and not self.timer:  # rebuild the window in the new language, at the same place
            old, self.main_window = self.main_window, None
            self.main_window = MainWindow(self)
            self.main_window.connect("close-request", self._forget_main)
            self.main_window.present()
            old.destroy()

    # --- about ------------------------------------------------------------------------------------------------

    def on_about(self, *args):
        about = Adw.AboutDialog(
            application_name=_("Shutdown Timer"), application_icon=APP_ID, version=VERSION,
            developer_name="HDCoding", license_type=Gtk.License.MIT_X11, website=WEBSITE,
            issue_url=WEBSITE + "/issues",
            comments=_("Pick a time and let the computer shut down, restart, suspend or lock by itself."),
            translator_credits=_("translator-credits"))
        about.present(self.get_active_window())

    # --- self test (SHUTDOWN_TIMER_SELFTEST=1, used by tests/run-selftest.sh) ---------------------------------

    def _selftest_start(self):
        names = dict(i18n.available_languages())
        assert names.get("pt_BR") == "Português (Brasil)" and names.get("es") == "Español", names
        dialog, dropdown = dialogs.ask_language(self.main_window, i18n.available_languages(), "", WEBSITE, print)
        dialog.force_close()
        self.change_language("es")
        assert self.main_window.action_row.get_title() == "Acción", self.main_window.action_row.get_title()
        self.change_language("en")
        assert self.main_window.action_row.get_title() == "Action", self.main_window.action_row.get_title()
        self.change_language("")
        assert settings.load().language == ""
        print("SELFTEST language ok " + ", ".join(names.values()), flush=True)
        self.start_timer("poweroff", 3, None)
        self.add(60)
        self.toggle_pause()
        self.toggle_pause()
        self.timer.replace(2)
        self.refresh()
        assert self.window.time_label.get_text() == "00:00:02", self.window.time_label.get_text()
        assert self.window.has_css_class("stage-red") or self.window.has_css_class("stage-black")
        dialog, entry = dialogs.ask_new_time(self.window, lambda s: None)
        GLib.timeout_add(800, self._selftest_dialog, dialog, entry)
        return False

    def _selftest_dialog(self, dialog, entry):
        ok, bounds = entry.compute_bounds(self.window)
        height = self.window.get_height()
        assert ok and bounds.get_height() >= 24, "new-time field has no size"
        assert bounds.get_y() >= 0 and bounds.get_y() + bounds.get_height() <= height, \
            f"new-time field outside the window: y={bounds.get_y():.0f} h={bounds.get_height():.0f} window={height}"
        scroller = entry.get_ancestor(Gtk.ScrolledWindow)
        if scroller:  # the dialog text scrolls when there is no room: the field must not be scrolled out of view
            ok, inner = entry.compute_bounds(scroller)
            assert ok and inner.get_y() >= 0 and inner.get_y() + inner.get_height() <= scroller.get_height(), \
                f"new-time field hidden by scrolling: y={inner.get_y():.0f} visible={scroller.get_height()}"
        print(f"SELFTEST dialog ok (field y={bounds.get_y():.0f} h={bounds.get_height():.0f} window={height})",
              flush=True)
        dialog.force_close()
        self.timer.replace(2)
        print("SELFTEST windows ok", flush=True)
        return False


def main():
    app = Application()
    return app.run(sys.argv)
