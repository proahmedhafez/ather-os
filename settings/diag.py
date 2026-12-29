"""One question: can this container paint a colour at all?"""
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib  # noqa: E402

CSS = b"window{background:#c81e1e;} label{color:#ffffff;font-size:40px;}"


def activate(app):
    win = Gtk.ApplicationWindow(application=app)
    win.set_default_size(600, 300)
    win.add_css_class("diag")
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_display(win.get_display(), provider,
                                              Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    win.set_child(Gtk.Label(label="ATHER DIAG"))
    win.present()

    def shot():
        paintable = Gtk.WidgetPaintable.new(win)
        snap = Gtk.Snapshot()
        paintable.snapshot(snap, win.get_width(), win.get_height())
        node = snap.to_node()
        texture = win.get_renderer().render_texture(node, None)
        path = "/work/out/diag.png"
        texture.save_to_png(path)
        print("ATHER-DIAG: wrote", path, "size", texture.get_width(), texture.get_height(),
              "format", texture.get_format(), flush=True)
        app.quit()
        return False

    GLib.timeout_add(2500, shot)


app = Gtk.Application(application_id="os.ather.Diag")
app.connect("activate", activate)
app.run([])
