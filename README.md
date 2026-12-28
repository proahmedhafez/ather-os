<p align="center"><img src="branding/ather-logo.svg" alt="Ather OS" width="320"></p>

<h3 align="center">A lean, dark, Debian-based Linux desktop</h3>

<p align="center">
<a href="https://github.com/proahmedhafez/ather-os/releases/latest"><b>Download the ISO</b></a> ·
<a href="../../actions/workflows/build-iso.yml">Build status</a> ·
<a href="../../issues">Issues</a>
</p>

---

Ather OS (from **أثر**) is a Linux distribution: Debian's stable base with a
dark, quiet desktop on top, its own boot splash, and an app store that actually
installs apps. Every ISO in [Releases](../../releases) is built here, in public,
by GitHub Actions — nothing is uploaded by hand.

## Download

Get the latest ISO from **[Releases →](../../releases/latest)**. One file,
`Ather-OS-<version>-amd64.iso`, plus its `SHA256SUMS`.

Write it to a USB stick (8 GB or more) with balenaEtcher, Rufus, or:

```sh
sudo dd if=Ather-OS-<version>-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

Boot from the stick. The session runs entirely from the stick — nothing on your
disk is touched. BIOS and UEFI machines are both supported (the image is a
hybrid ISO with syslinux and GRUB-EFI).

## What's inside

| | |
|---|---|
| **Base** | Debian GNU/Linux 12 "bookworm", amd64, live-build |
| **Desktop** | GNOME, dark by default, bottom dock, Papirus-Dark icons |
| **Boot** | Ather plymouth splash — logo, breathing glow, hairline bar, `© Ahmed Abdelhafez` |
| **Wallpaper** | Ather galaxy |
| **Store** | Ather Store — «تطبيقات أثر» first, backed by his own Flatpak repo, then **Flathub** |
| **Apps** | Firefox, Files, Terminal, Text Editor, Calculator, Disk Utility, Archive Manager, Document Viewer |
| **Language** | Arabic (ar_EG) is the system language out of the box — RTL, Arabic keyboard first, English one Alt+Shift away. System font: IBM Plex Sans Arabic |
| **Firmware** | Intel, Atheros, Realtek and Broadcom Wi-Fi firmware included |
| **Boot entry** | Live user `ahmed`, autologin, timezone Africa/Cairo |

## The store

**Ather Store** is a real store, not a mockup — its own GTK4 app, Arabic UI.
It has two sections:

1. **تطبيقات أثر** — his own apps, read from his Flatpak repository
   ([ather-apps](https://github.com/proahmedhafez/ather-apps), served from
   GitHub Pages). It is the first thing on screen and refreshes its catalogue
   every time the store opens, so a freshly published build shows up by itself.
2. **من فلاهَب** — the Flathub catalogue, searchable.

Flathub is baked into the image at build time
(`/etc/flatpak/remotes.d/flathub.flatpakrepo`), and installs run as user-level
Flatpak — real sandboxed installs, no root prompt.

```sh
flatpak remote-list --system     # flathub
flatpak search gimp
flatpak install flathub org.gimp.GIMP
```

Any app of your own can be added the same way later: export it as a
`.flatpak` bundle and either install it locally (`flatpak install ./App.flatpak`)
or publish it to a repository and add that repository as a second remote.

## How the ISO is built

```
build.sh                 live-build config (lb config) + build
live/config/             package list, hooks that do the branding
branding/                logo, icons, plymouth theme, wallpapers
ci/boot-test.sh          boots the finished ISO in QEMU and screenshots it
.github/workflows/       the pipeline: build → check → boot test → release
```

The workflow runs on every push to `main` and on demand. It builds the ISO,
refuses to publish anything over GitHub's 2 GiB release-asset limit, boots the
image in QEMU to prove it reaches a live session, captures a screenshot of the
desktop, and only then attaches the ISO to a release.

To build locally on Debian or Ubuntu:

```sh
sudo apt-get install live-build debootstrap xorriso squashfs-tools mtools dosfstools
sudo ./build.sh          # writes build/Ather-OS-<version>-amd64.iso
```

## What has been verified, and what has not

This matters more than anything else on this page, so it comes before the
features.

**Verified in the build pipeline, every run:** the ISO builds from a clean
Debian 12 base and its size and SHA256 are recorded; the live system boots in
QEMU to a login prompt on the serial console; the system checks run inside the
live session (locale, font, wallpapers, plymouth theme, store, network, both
Flatpak remotes, a real Flatpak install from Flathub).

**Verified by photographing the desktop, with a caveat:** the desktop pictures
in the release are taken in a software-rendered studio session inside the
virtual machine — the same GNOME Shell, the same theme, the same apps, running
on a headless X server rather than on a display driver. The reason is in
`ci/control.py`: the same test lab, with the same QEMU machine, shows Debian's
own GNOME live image failing with "Oh no! Something has gone wrong". GNOME
does not survive this virtual display for any distribution, so the desktop has
**not** been proven on real hardware. That is the main open question about
this image.

**Not verified at all:** UEFI boot on real firmware (the image is hybrid, but
only the BIOS path is exercised), suspend and resume, audio output on real
hardware, and any laptop-specific hardware.

## Status

Early alpha. What works today: boots to a GNOME live session, branded boot
splash, working Flathub-backed store, Wi-Fi, Arabic input and fonts.

There is an installer, and it is proven end to end on throwaway disks in the
same run as every build: a wrong confirmation is refused with the disk
byte-identical, a confirmed wipe installs the system and the installed disk
boots on its own, and a run that names no mode at all refuses rather than
wiping. The default is non-destructive: it only installs alongside an existing
system, and it will not touch a disk it cannot install to.

Not there yet:

- the installer is Arabic and GTK4, but its six screens are still being
  reviewed against the mockups
- Arabic covers Ather's own surfaces and the GNOME/app stack that ships Arabic
  translations; upstream apps without an Arabic translation still show English
- no Ather-specific kernel, theme pack or first-run setup yet
- UEFI boot is produced but only the BIOS path is exercised in CI
- no persistence partition

## Licence and credits

Ather OS's own branding, build scripts and desktop defaults: © Ahmed Abdelhafez.
Everything it is built from — Debian, GNOME, the Linux kernel, Flatpak and every
package on the ISO — keeps its own licence and copyright. The plymouth theme and
icon set in `branding/` were designed for this project.
