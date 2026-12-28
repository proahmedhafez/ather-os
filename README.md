# Debian 0.4 line (frozen)

This branch is the Debian 12 "bookworm" build of Ather OS, version 0.4.0, kept
as it was when the project moved its base to Fedora. Nothing here is deleted and
nothing here is developed further.

Last known good build: commit `cd5f526` (workflow run 52386599191).

What that build does and does not do, measured in the lab:

- Builds a live ISO: `Ather-OS-0.4.0-amd64.iso`, 987 MB.
- Boots to a login prompt; the splash is drawn and was photographed from a real
  boot (logo, progress bar, «© Ahmed Abdelhafez» in Latin, radial glow).
- The installer's three cases pass: a wrong confirmation is refused with the disk
  byte-identical, a confirmed wipe installs, and the installed disk boots on its
  own with no CD attached, starting gdm and reaching a login prompt as
  `ather-ahmed`; no mode named is refused with the disk untouched.
- The Arabic session, font, store, network, flatpak remotes, Flathub catalogue and
  flatpak install all pass inside the live session.
- NOT verified: a picture of the desktop. The session starts, answers on D-Bus and
  passes every check inside it, but its frames come back one flat colour — the
  shell's own screenshot included. A stock Fedora 45 live image paints a full
  GNOME screen on the same display device in the same lab, so the gap is in this
  image and is not explained yet.

No release was ever published from this line.
