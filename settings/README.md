# Ather OS — settings

The settings window of Ather OS. It is the approved mockup, built: the same
page, the same measurements, and every value on it read from the machine.

```
ather-settings              the app (GTK4 + WebKit 6, Python 3)
ather_backend.py            every question and every change, per subsystem
ui/index.html               the window
ui/style.css                the mockup's measurements, as CSS
ui/app.js                   drawing and the bridge
ui/demo.js                  the mockup's own values, only for ?demo
ui/assets/                  the three wallpapers
install.sh                  install into a root (honours DESTDIR)
ather-settings.spec         the same tree as an rpm
ks-snippet.ks               the lines the kickstart needs
```

## What is real

| section | how |
|---|---|
| الشبكة | `nmcli` — the live scan, the active link, connect and disconnect (password goes straight to nmcli, never through a file) |
| المظهر | `gsettings` — colour-scheme, wallpaper, text-scaling-factor; the dock switch and the icon zoom |
| الشريط السفلي | `org.gnome.shell.extensions.ather.shell` — autohide, reveal-hold (15), hide-delay (5) |
| بلوتوث | `bluetoothctl` |
| الصوت | `wpctl` (WirePlumber) |
| الطاقة | `/sys/class/power_supply` and `powerprofilesctl` |
| الشاشات | `org.gnome.Mutter.DisplayConfig` — read only; changing a mode is not built yet and the page says so |
| التطبيقات | the `.desktop` files on the system |
| الحسابات | `/etc/passwd`, uid 1000 and up |
| الخصوصية | four real `gsettings` keys |

## The window and the desktop behind it

The mockup is a glass window over the wallpaper: 8.5% white gradient over a
blurred starfield. The app paints the same thing, but with the wallpaper the
desktop is actually using, so the window stays part of the desktop instead of
being a picture of one. The page is transparent outside its 26px radius.

## Frames

`ather-settings --demo --section 0 --capture /tmp/f.png` paints the mockup's
own values and saves the window, which is what the comparison against the
approved frames uses. Without `--demo` the page shows the machine.

## Not built yet

Changing display modes from الشاشات, and a settings search that searches
values rather than section names. Both are visible as such in the window.
