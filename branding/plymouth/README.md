# Ather OS — Plymouth boot splash

Black screen, the lockup centered at 44% height, a soft glow that breathes
in and out (4s cycle at 60Hz), and a 3px hairline with a light sweeping
along it.

## Files
- `ather.plymouth` — theme registration (script plugin)
- `ather.script` — the animation: opacity + position only
- `logo.png` — the lockup, white on transparent, 560px wide
- `glow.png` — the same lockup blurred, used as the pulsing glow
- `bar-bg.png` — the 3px track
- `bar-sweep.png` — the 90px light that sweeps along the track
- `footer.png` — `© Ahmed Abdelhafez`, baked image (active)
- `footer-ar.png` — `© أحمد عبد الحافظ`, IBM Plex Sans Arabic (alternative)

## Install
    sudo sh install.sh

Want the Arabic footer instead of the Latin one?

    sudo sh install.sh --arabic

Then reboot, or preview without rebooting:

    sudo sh test.sh

## Footer
The name under the bar is a PNG, not live text: plymouth in the initramfs
only has a few fonts and no letter-spacing, so a baked image is the only way
to keep the exact Plex rendering. `install.sh --arabic` copies `footer-ar.png`
over `footer.png`. To change the wording, edit `mkfooter.py` and re-run it.

## Performance
The glow is a pre-rendered image whose opacity changes each frame. Nothing is
blurred, scaled or recomputed at runtime, so it runs on integrated graphics.

## Tuning
- Glow cycle: `period` in `ather.script` (frames). 240 ≈ 4s at 60Hz.
- Glow strength: the two `SetOpacity` lines (`0.12 + 0.73 * s`).
- Want no animation at all? Delete the two `SetOpacity` lines and the
  `glow.sprite` block; the logo and the hairline stay.
- For a 1366×768 panel the 560px logo is fine. For 4K, re-export `logo.png`
  at ~1100px wide.

## Known limits
Written against the plymouth script plugin API (`Sprite.SetOpacity`,
`Sprite.SetX`, `Plymouth.SetRefreshFunction`). Not yet run on a real machine:
if a call is missing in your plymouth version, the splash falls back to the
default text theme — run `test.sh` and send me the log.
