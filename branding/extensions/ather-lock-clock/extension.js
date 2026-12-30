/* Ather OS - the lock screen's clock and date in Arabic-Indic digits.
 *
 * Measured from libshell-51.so in the shipped image: the lock screen's clock is
 * `this._wallClock.clock` (a string the shell formats in C) and its date is
 * `formatDateWithCFormatString(date, '%A %B %-d')`. Both end in GLib's
 * g_date_time_format, which localises weekday and month names and never
 * substitutes digits - so on an Arabic desktop the bar reads ٢٢:٣٧ and the lock
 * screen right under it reads 22:37.
 *
 * This rewrites the two labels' text after the shell writes it. It reaches into
 * the shell's own unlock dialog, so it is kept as its own extension and its own
 * commit: removing one uuid from enabled-extensions is the whole rollback.
 */

import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const DIGITS = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];

function toArabicDigits(text) {
    return text.replace(/[0-9]/g, d => DIGITS[Number(d)]);
}

export default class AtherLockClock {
    constructor() {
        this._timer = null;
    }

    _tick() {
        const shield = Main.screenShield;
        if (!shield || !shield.active)
            return;
        const dialog = shield._dialog;
        if (!dialog)
            return;
        for (const label of [dialog._time, dialog._date]) {
            if (!label)
                continue;
            const current = label.text;
            if (!current)
                continue;
            const arabic = toArabicDigits(current);
            if (arabic !== current)
                label.text = arabic;
        }
    }

    enable() {
        this._timer = setInterval(() => this._tick(), 500);
    }

    disable() {
        if (this._timer) {
            clearInterval(this._timer);
            this._timer = null;
        }
    }
}
