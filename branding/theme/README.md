# The Ather theme

What is here, and what is deliberately not here yet. The approved desktop mockup is
the specification: near-black surfaces, a fine light edge, glass with its own light,
our type, a white accent, the floating dock.

## Files

- `Ather/index.theme` — the metatheme entry, so GTK and the shell agree on a name.
- `Ather/gtk-3.0/gtk.css` — GTK 3 surfaces, buttons, entries, menus, scrollbars.
- `Ather/gtk-4.0/gtk.css` — GTK 4 and libadwaita. The `@define-color` block is the
  part that reaches every window: libadwaita reads its named colours from here, so
  the dark surfaces arrive without a patch to any application.
- `Ather/gnome-shell/gnome-shell.css` — the shell's own chrome: the 30px bar with its
  hairline, popups, quick settings, calendar, notifications, search, the overview and
  the dock's glass.

Installed to `/usr/share/themes/Ather`, with `/etc/gtk-4.0/gtk.css` and
`/etc/gtk-3.0/settings.ini` so a program that never reads the theme name still gets
the colours. Switched on through dconf, not left for the user to select.

## Extensions this depends on

- **User Themes** (`gnome-shell-extension-user-theme`) — the only supported way to
  draw a shell theme. Without it the shell ignores `gnome-shell.css` entirely and the
  desktop is stock GNOME with our wallpaper, which is exactly what build 37 shipped.
- **dash-to-dock** (`gnome-shell-extension-dash-to-dock`) — a dock that stays on
  screen is not stock GNOME. Configured for a floating bottom dock, app grid first.
- **Blur my Shell** (`blur-my-shell@aunetx`, v81, pinned by sha256 in
  `branding/extensions/`) — real blur behind the shell's surfaces needs a compositor
  effect, which a stylesheet cannot provide. The VM is the judge: if the shell comes
  up clean and the blur is visible in a capture it stays, otherwise it comes out and
  the panels are translucent without blur.

## Known gaps, and what closes them

- **A brand mark at the head of the dock and a menu at its tail.** The mockup has
  both. dash-to-dock can only draw launchers, so this needs either a pinned launcher
  of our own that draws the mark, or a dock we write ourselves. Not faked in the
  meantime.
- **The abbreviated weekday and month in the clock.** The mockup reads «السبت ٢٦ ديسمبر ٢١:٤٠»; the
  shell formats the month through the locale's abbreviated form, so it says «ديس».
  Two routes: patch the locale data, or write our own clock widget. `clock-show-weekday`
  is set, so the weekday, the day and the 24-hour time are right; what the shell gives
  is «ث 29 ديس 13:53» instead of «السبت ٢٦ ديسمبر ٢١:٤٠», and both abbreviations come
  from the same place.
- **The bar is 32px on screen and asks for 30.** The shell does not take the panel's
  height from the theme in this version; the rule is in the sheet and the rendered bar
  is stock's 32. Two pixels is not worth a shell patch, so it is recorded rather than
  chased.
- **Latin digits in the clock.** The mockup reads «٢١:٤٠»; the shell draws Latin
  numerals and there is no setting for it. Arabic-Indic digits need our own clock
  widget, which is a piece of work rather than a fix.
- **The icon set.** Theme 04 draws 146 names: every app in the image, the whole
  Settings panel family, the status marks the bar uses, the bluetooth and network
  states, and the marks from the sheet. It replaced theme 03 (same 146 names, lighter app marks), theme 02 (129 names)
  and theme 01 (52 names, 72 of the image's Icon= names on Adwaita). Every
  -symbolic name carries a raster as well as its SVG, because the shell asks for the
  raster at runtime and a symbol-only name falls back silently. One name the desktop
  asks for under a prefix the theme does not use, org.gnome.goa-daemon-symbolic, is
  installed as an alias of goa-daemon-symbolic. What is still inherited from Adwaita
  is mimetypes, folder and drive variants and most action icons.
- **Desktop widget cards.** The mockup's two cards (storage ring, clock card) are not
  something GNOME Shell draws. They need a widget layer of their own.
