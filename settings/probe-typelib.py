import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

print("GTK", Gtk.get_major_version(), Gtk.get_minor_version(), Gtk.get_micro_version())
try:
    gi.require_version("WebKit", "6.0")
    from gi.repository import WebKit

    print("WebKit 6.0 ok", WebKit.get_major_version(), WebKit.get_minor_version())
except Exception as exc:  # noqa: BLE001
    print("WebKit 6.0 FAIL", exc)
