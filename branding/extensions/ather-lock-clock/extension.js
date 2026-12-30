/* Ather OS - the lock screen's clock and date in Arabic-Indic digits.
 *
 * Measured from libshell-51.so in the shipped image: the lock screen's clock is
 * `this._wallClock.clock` (a string the shell formats in C) and its date is
 * `formatDateWithCFormatString(date, '%A %B %-d')`. Both end in GLib's
 * g_date_time_format, which localises weekday and month names and never
 * substitutes digits - so on an Arabic desktop the bar reads ٢٢:٣٧ and the lock
 * screen right under it reads 22:37.
 *
 * The two labels are found by their style classes (unlock-dialog-clock-time and
 * unlock-dialog-clock-date), not by reaching through the dialog's private members:
 * the classes are the contract the theme already depends on, and the dialog's
 * object graph is not. The extension is still its own commit and its own uuid, so
 * removing one line from enabled-extensions is the whole rollback.
 */

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const DIGITS = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];

function toArabicDigits(text) {
    return text.replace(/[0-9]/g, d => DIGITS[Number(d)]);
}

function findClockLabels(root) {
    const found = [];
    const walk = actor => {
        const cls = actor.style_class;
        if (typeof cls === 'string' &&
            (cls.includes('unlock-dialog-clock-time') ||
             cls.includes('unlock-dialog-clock-date')))
            found.push(actor);
        if (actor.get_children) {
            for (const child of actor.get_children())
                walk(child);
        }
    };
    if (root)
        walk(root);
    return found;
}

export default class AtherLockClock extends Extension {
    constructor(metadata) {
        super(metadata);
        this._timer = null;
    }

    _tick() {
        const shield = Main.screenShield;
        if (!shield || !shield.active)
            return;
        let labels = findClockLabels(shield.actor);
        if (labels.length === 0)
            labels = findClockLabels(Main.uiGroup);
        for (const label of labels) {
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
