"""The countdown window: big clock, color that changes as time runs out, and the right-click menu."""

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from . import power
from .i18n import _
from .timer_core import format_hms, stage

STAGES = ("green", "yellow", "orange", "red", "black")


def build_menu(paused):
    """Same menu for the right click, the ⋮ button (and, with the same actions, the icon near the clock)."""
    menu = Gio.Menu()
    first = Gio.Menu()
    first.append(_("Resume") if paused else _("Pause"), "app.pause")
    first.append(_("Reset timer"), "app.reset")
    first.append(_("Set a new time…"), "app.new-time")
    menu.append_section(None, first)
    more = Gio.Menu()
    for label, seconds in ((_("+15 minutes"), 900), (_("+30 minutes"), 1800), (_("+1 hour"), 3600)):
        item = Gio.MenuItem.new(label, None)
        item.set_action_and_target_value("app.add", GLib.Variant("i", seconds))
        more.append_item(item)
    menu.append_section(None, more)
    last = Gio.Menu()
    last.append(_("Hide (keeps running)"), "app.hide")
    last.append(_("Stop and exit"), "app.stop")
    menu.append_section(None, last)
    return menu


class CountdownWindow(Adw.ApplicationWindow):
    def __init__(self, app, action):
        super().__init__(application=app, title=_("Shutdown Timer"), default_width=420, default_height=340,
                         css_classes=["countdown"])
        self.app = app
        self.set_size_request(360, 320)  # room for the "new time" and password dialogs, which open inside it

        self.title = Adw.WindowTitle(title=power.action_title(action))
        self.menu_button = Gtk.MenuButton(icon_name="view-more-symbolic", tooltip_text=_("Options"))
        header = Adw.HeaderBar(title_widget=self.title)
        header.pack_end(self.menu_button)

        self.time_label = Gtk.Label(css_classes=["countdown-time"], vexpand=True)
        self.hint = Gtk.Label(label=_("Right-click for options"), css_classes=["caption", "countdown-hint"],
                              margin_bottom=12)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(self.time_label)
        body.append(self.hint)

        self.popover = Gtk.PopoverMenu(has_arrow=False)
        self.popover.set_parent(body)
        click = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        click.connect("pressed", self.on_right_click)
        body.add_controller(click)

        toolbar = Adw.ToolbarView(content=body)
        toolbar.add_top_bar(header)
        self.set_content(toolbar)
        self.set_paused(False)
        self.connect("close-request", self.on_close_request)

    def on_right_click(self, gesture, n_press, x, y):
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = int(x), int(y), 1, 1
        self.popover.set_pointing_to(rect)
        self.popover.popup()

    def on_close_request(self, *args):
        self.app.ask_stop(self)
        return True  # never closes by itself: stopping is decided in ask_stop

    def set_paused(self, paused):
        menu = build_menu(paused)
        self.menu_button.set_menu_model(menu)
        self.popover.set_menu_model(menu)
        self.time_label.set_opacity(0.6 if paused else 1.0)

    def update(self, seconds, end_text, paused):
        self.time_label.set_text(format_hms(seconds))
        self.title.set_subtitle(_("Paused") if paused else end_text)
        current = stage(seconds)
        for name in STAGES:
            if name == current:
                self.add_css_class(f"stage-{name}")
            else:
                self.remove_css_class(f"stage-{name}")
