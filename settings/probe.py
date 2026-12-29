"""The smallest possible question: does a GTK4 + WebKit 6.0 window paint Arabic
under Xvfb inside the release we ship? Nothing here is the app."""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("WebKit", "6.0")
from gi.repository import Gtk, WebKit  # noqa: E402

HTML = """<!doctype html><html dir="rtl" lang="ar"><meta charset="utf-8">
<style>
 body{margin:0;background:#0b0b0d;color:#e8e8ea;
      font-family:"IBM Plex Sans Arabic","Noto Sans Arabic",sans-serif;
      display:flex;align-items:center;justify-content:center;height:100vh}
 .card{background:#232429;border:1px solid rgba(255,255,255,.12);
       border-radius:28px;padding:40px 56px;font-size:28px}
 .n{font-variant-numeric:tabular-nums}
</style>
<div class="card">الإعدادات <span class="n">١٥ · ٥ · ١٤:٠٨</span></div></html>"""


def on_activate(app):
    win = Gtk.ApplicationWindow(application=app)
    win.set_default_size(1280, 800)
    view = WebKit.WebView()
    view.load_html(HTML, "file:///")
    win.set_child(view)
    win.present()


app = Gtk.Application(application_id="os.ather.Probe")
app.connect("activate", on_activate)
app.run([])
