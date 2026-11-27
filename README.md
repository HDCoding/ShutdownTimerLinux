# Shutdown Timer Linux

Pick a time and let the computer **shut down, restart, suspend or lock** by itself. A simple window for people who
do not use the terminal.

Inspired by [ShutdownTimerClassic](https://github.com/lukaslangrock/ShutdownTimerClassic) by Lukas Langrock, a
shutdown timer for Windows. No code was copied: only the ideas, rewritten for Linux.

- After a time (e.g. 3 h 2 min) or at a time of day
- **Save as default**: next time just open it and press Start
- Countdown window that changes color as time runs out (green, yellow, orange, red)
- Notifications at 2 h, 1 h, 30 min, 5 min and 30 s left
- Right-click menu: pause, reset, set a new time, +15 min, +30 min, +1 hour, hide, stop
- Icon near the clock (needs the AppIndicator extension, already on in Ubuntu)
- Optional password to stop or change the timer
- English, Português (Brasil) and Español: follows the system, or pick one in the menu (⋮ → Language)

## Screenshots

| Choose what and when | Countdown | Less than 10 minutes left |
| :---: | :---: | :---: |
| <img src="docs/screenshots/main-window.png" width="280" alt="Main window"> | <img src="docs/screenshots/countdown.png" width="280" alt="Countdown window, green"> | <img src="docs/screenshots/countdown-orange.png" width="280" alt="Countdown window, orange"> |

| Set a new time (right-click) | Language (⋮ menu) |
| :---: | :---: |
| <img src="docs/screenshots/new-time.png" width="280" alt="New time dialog"> | <img src="docs/screenshots/language.png" width="280" alt="Language dialog"> |

## Install

Download the `.deb` file from the [Releases](https://github.com/HDCoding/ShutdownTimerLinux/releases) page and
double-click it, or:

```sh
sudo apt install ./shutdown-timer-linux_1.1.0_all.deb
```

Works on Ubuntu 24.04 or newer and on distributions based on it (Linux Mint 22+, Pop!_OS, Zorin...).

### Why does it install a permission (polkit rule)?

The desktop session keeps a lock that makes the system ask for the administrator password before shutting down
while you are logged in. The timer would stop at zero waiting for a password nobody is there to type. The package
adds `/usr/share/polkit-1/rules.d/50-shutdown-timer-linux.rules`, which lets **only the person sitting at the
computer** shut down or restart without that password — the same thing the system menu already allows.

## Run from the source folder

The app is written in Python, which does not need to be compiled: Ubuntu runs the `.py` files directly.

```sh
git clone https://github.com/HDCoding/ShutdownTimerLinux.git
cd ShutdownTimerLinux
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-ayatanaappindicator3-0.1 gettext
tools/translations.sh compile
cd src && python3 -m shutdown_timer
```

Try it without turning anything off: `SHUTDOWN_TIMER_DRY_RUN=1 python3 -m shutdown_timer`.

## Build the .deb package

A `.deb` is not a compiled program: it is a box (like a `.zip`) with the app's `.py` files, the icon, the menu
shortcut, the translations, the shutdown permission and a label saying the name, the version and what else must be
installed. When someone installs it, Ubuntu opens the box and puts each file in its place.

The only thing that gets "compiled" is the translations: the `.po` files (text people can read) become `.mo` files
(a format the app reads fast). It takes less than a second.

```sh
sudo apt install gettext        # only once
packaging/build-deb.sh
```

The package is created as `build/shutdown-timer-linux_<version>_all.deb`. The `all` means the same file works on
any computer (Intel, AMD or ARM), precisely because nothing is compiled.

## Tests

```sh
python3 -m unittest discover -s tests   # countdown and settings
tests/run-selftest.sh pt_BR             # opens the windows without a screen (nothing is turned off)
```

The second one needs `gtk4-broadwayd` (package `libgtk-4-bin`).

## Translate it into your language

The texts live in the `po/` folder, one file per language. To add one (e.g. French, `fr`):

1. Add `fr` on a new line in `po/LANGUAGES`
2. Run `tools/translations.sh` (creates `po/fr.po`)
3. Fill in the `msgstr ""` lines in `po/fr.po` (Poedit or any text editor). For `msgid "English"`, write the
   name of your language in your language (e.g. `Français`): it is what appears in the app's language list
4. Open a pull request

When texts change in the code, `tools/translations.sh` updates every `.po` file.

## License

MIT — see [LICENSE](LICENSE).
