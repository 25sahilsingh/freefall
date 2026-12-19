"""GTK 4 fixture app for the Linux end-to-end test (Xvfb, at-spi2-core).

    python3 gtk4_fixture.py STATUS_FILE [--name NAME]

A window with its own title bar, holding a green "Press me" button and a
"More" menu button whose popover holds a red "Remove" button.
GTK 4 reports every position relative to its window, so the test compares
where the client lists the two coloured buttons with where they are drawn.
Every change is written to STATUS_FILE as JSON.
"""

import argparse
import json
import os
import sys

import gi
from gi.repository import GLib

CSS = b"""
button.green, button.red { border: none; border-radius: 0; box-shadow: none; outline: none; }
button.green { background: #00ff00; }
button.red { background: #ff0000; }
"""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("status")
    p.add_argument("--name", default="freefall-gtk4")
    a = p.parse_args()

    # Before GTK starts: WM_CLASS and the AT-SPI application name come from it.
    GLib.set_prgname(a.name)
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    from gi.repository import Gdk, Gtk

    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    state = {"pid": os.getpid(), "pressed": 0, "removed": 0}

    def save():
        tmp = a.status + ".tmp"
        with open(tmp, "w") as f:
            json.dump(state, f)
        os.replace(tmp, a.status)

    def count(key):
        def clicked(_):
            state[key] += 1
            save()

        return clicked

    win = Gtk.Window(title=f"Freefall Fixture {a.name}")
    win.set_default_size(400, 300)
    win.set_titlebar(Gtk.HeaderBar())
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=16, margin_start=16, margin_end=16)
    win.set_child(box)

    press = Gtk.Button(label="Press me", css_classes=["green"])
    press.connect("clicked", count("pressed"))
    remove = Gtk.Button(label="Remove", css_classes=["red"])
    remove.connect("clicked", count("removed"))
    # Without autohide the popover takes no grab, which needs a window manager.
    more = Gtk.MenuButton(label="More", popover=Gtk.Popover(child=remove, autohide=False))
    remove.connect("clicked", lambda _: more.popdown())
    box.append(press)
    box.append(more)

    loop = GLib.MainLoop()
    win.connect("close-request", lambda _: loop.quit())
    win.present()
    save()
    print("READY", flush=True)
    loop.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
