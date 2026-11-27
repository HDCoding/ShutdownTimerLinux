"""The first window: what to do, when, and the Start button. Opens with the saved defaults, so the usual time
(e.g. 3 h 2 min) only needs a click on Start."""

import datetime

from gi.repository import Adw, Gio, Gtk

from . import dialogs, power, settings
from .i18n import _
from .timer_core import seconds_until


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_("Shutdown Timer"), default_width=420, resizable=False)
        self.app = app
        self.actions = power.available_actions()
        self.saved = settings.load()

        header = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append(_("Language"), "app.language")
        menu.append(_("About Shutdown Timer"), "app.about")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                       tooltip_text=_("Menu")))

        self.banner = Adw.Banner(title=_("Shutting down will ask for your password (the permission from the "
                                         "installer is missing)."))

        page = Adw.PreferencesPage()

        what = Adw.PreferencesGroup(title=_("What to do?"))
        self.action_row = Adw.ComboRow(title=_("Action"),
                                       model=Gtk.StringList.new([power.action_label(a) for a in self.actions]))
        what.add(self.action_row)
        page.add(what)

        when = Adw.PreferencesGroup(title=_("When?"))
        self.mode_row = Adw.ComboRow(title=_("Mode"),
                                     model=Gtk.StringList.new([_("After a time"), _("At a time of day")]))
        self.hours_row = Adw.SpinRow.new_with_range(0, 99, 1)
        self.hours_row.set_title(_("Hours"))
        self.minutes_row = Adw.SpinRow.new_with_range(0, 59, 1)
        self.minutes_row.set_title(_("Minutes"))
        self.minutes_row.set_wrap(True)
        self.when_label = Gtk.Label(css_classes=["dim-label"], margin_top=6)
        for row in (self.mode_row, self.hours_row, self.minutes_row):
            when.add(row)
        page.add(when)

        options = Adw.PreferencesGroup()
        self.password_row = Adw.SwitchRow(title=_("Protect with a password"),
                                          subtitle=_("Asks for a password to stop or change the timer"))
        options.add(self.password_row)
        page.add(options)

        save_button = Gtk.Button(label=_("Save as default"), css_classes=["flat"],
                                 tooltip_text=_("Opens with these values next time"))
        save_button.connect("clicked", self.on_save)
        start_button = Gtk.Button(label=_("Start"), css_classes=["suggested-action", "pill"], hexpand=True)
        start_button.connect("clicked", self.on_start)
        buttons = Gtk.Box(spacing=12, margin_start=24, margin_end=24, margin_bottom=24, margin_top=6)
        buttons.append(save_button)
        buttons.append(start_button)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.append(self.banner)
        content.append(page)
        content.append(self.when_label)
        content.append(buttons)

        toolbar = Adw.ToolbarView(content=content)
        toolbar.add_top_bar(header)
        self.toast = Adw.ToastOverlay(child=toolbar)
        self.set_content(self.toast)
        self.set_default_widget(start_button)

        self.load(self.saved)
        for row in (self.action_row, self.mode_row):
            row.connect("notify::selected", self.on_changed)
        for row in (self.hours_row, self.minutes_row):
            row.connect("notify::value", self.on_changed)
        self.on_changed()
        start_button.grab_focus()

    # --- values -----------------------------------------------------------------------------------------------

    def load(self, values):
        action = values.action if values.action in self.actions else self.actions[0]
        self.action_row.set_selected(self.actions.index(action))
        self.mode_row.set_selected(settings.MODES.index(values.mode))
        self.set_hour_limit(values.mode)
        self.hours_row.set_value(values.hours)
        self.minutes_row.set_value(values.minutes)
        self.password_row.set_active(values.use_password)

    def current(self):
        return settings.Settings(
            action=self.actions[self.action_row.get_selected()],
            mode=settings.MODES[self.mode_row.get_selected()],
            hours=int(self.hours_row.get_value()),
            minutes=int(self.minutes_row.get_value()),
            use_password=self.password_row.get_active(),
            language=settings.load().language,
        ).clean()

    def set_hour_limit(self, mode):
        self.hours_row.get_adjustment().set_upper(23 if mode == "time_of_day" else 99)
        self.hours_row.set_wrap(mode == "time_of_day")

    def seconds(self, values):
        if values.mode == "time_of_day":
            return seconds_until(values.hours, values.minutes)
        return values.hours * 3600 + values.minutes * 60

    # --- events -----------------------------------------------------------------------------------------------

    def on_changed(self, *args):
        values = self.current()
        self.set_hour_limit(values.mode)
        self.banner.set_revealed(not power.runs_without_password(values.action))
        seconds = self.seconds(values)
        if seconds <= 0:
            self.when_label.set_text(_("Choose a time greater than zero"))
            return
        end = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
        hours, minutes = divmod((seconds + 59) // 60, 60)
        self.when_label.set_text(_("%(action)s at %(time)s (in %(hours)d h %(minutes)02d min)") % {
            "action": power.action_label(values.action), "time": end.strftime("%H:%M"),
            "hours": hours, "minutes": minutes})

    def on_save(self, *args):
        settings.save(self.current())
        self.toast.add_toast(Adw.Toast(title=_("Saved. The window will open with these values.")))

    def on_start(self, *args):
        values = self.current()
        seconds = self.seconds(values)
        if seconds <= 0:
            self.toast.add_toast(Adw.Toast(title=_("Choose a time greater than zero")))
            return
        if values.use_password:
            dialogs.ask_new_password(self, lambda salted: self.app.start_timer(values.action, seconds, salted))
        else:
            self.app.start_timer(values.action, seconds, None)
