// Ather OS: the two cards the approved desktop has and stock GNOME does not.
//
// They are plain shell actors parked in the background group, which puts them above
// the wallpaper and below every window: nothing to click, nothing to focus, and
// they disappear the moment a window covers them, like anything else on a desktop.
// The memory card reads /proc/meminfo and the clock reads the local time; both
// refresh on a timer, so the numbers on screen are the machine's, not a picture.

import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const ARABIC = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];

function toArabic(value) {
    return String(value).replace(/[0-9]/g, d => ARABIC[Number(d)]);
}

function readMemory() {
    const [ok, bytes] = GLib.file_get_contents('/proc/meminfo');
    if (!ok)
        return null;
    const text = new TextDecoder().decode(bytes);
    const field = name => {
        const m = text.match(new RegExp(`^${name}:\\s+(\\d+) kB`, 'm'));
        return m ? Number(m[1]) : 0;
    };
    const total = field('MemTotal');
    const available = field('MemAvailable');
    if (total <= 0)
        return null;
    return {total, used: Math.max(0, total - available)};
}

const Ring = GObject.registerClass(
class Ring extends St.DrawingArea {
    _init(percent, size) {
        super._init({
            style_class: 'ather-ring',
            width: size,
            height: size,
            reactive: false,
        });
        this._percent = percent;
        this.connect('repaint', () => this._draw());
    }

    setPercent(percent) {
        this._percent = percent;
        this.queue_repaint();
    }

    _draw() {
        const cr = this.get_context();
        const [width, height] = this.get_surface_size();
        const cx = width / 2;
        const cy = height / 2;
        const radius = Math.min(width, height) / 2 - 4;

        cr.setLineWidth(3);
        cr.setLineCap(1); // round
        cr.setSourceRGBA(1, 1, 1, 0.12);
        cr.arc(cx, cy, radius, 0, 2 * Math.PI);
        cr.stroke();

        const share = Math.min(1, Math.max(0, this._percent / 100));
        if (share > 0.002) {
            cr.setSourceRGBA(1, 1, 1, 0.88);
            cr.arc(cx, cy, radius, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * share);
            cr.stroke();
        }
        cr.$dispose();
    }
});

const MemoryCard = GObject.registerClass(
class MemoryCard extends St.BoxLayout {
    _init() {
        super._init({
            style_class: 'ather-widget ather-widget-memory',
            vertical: false,
            reactive: false,
            track_hover: false,
        });

        // the mockup's card: 256x153 at 1280 wide, the ring 68 across with its centre
        // 55px from the card's left edge, every line of text right-aligned 22px in
        this._ringBox = new St.Widget({
            layout_manager: new Clutter.BinLayout(),
            width: 68,
            height: 68,
            x_expand: false,
            y_align: Clutter.ActorAlign.CENTER,
        });
        this._ring = new Ring(0, 68);
        this._ringBox.add_child(this._ring);
        this._ringValue = new St.Label({
            style_class: 'ather-ring-value',
            x_align: Clutter.ActorAlign.CENTER,
            y_align: Clutter.ActorAlign.CENTER,
        });
        this._ringBox.add_child(this._ringValue);

        this._words = new St.BoxLayout({
            vertical: true,
            x_expand: true,
            x_align: Clutter.ActorAlign.END,
            y_align: Clutter.ActorAlign.CENTER,
            style_class: 'ather-widget-words',
        });

        const group = (titleText, valueText) => {
            const box = new St.BoxLayout({vertical: true, style_class: 'ather-widget-group'});
            const title = new St.Label({style_class: 'ather-widget-title', text: titleText});
            const value = new St.Label({style_class: 'ather-widget-sub', text: valueText});
            for (const label of [title, value]) {
                label.x_align = Clutter.ActorAlign.END;
                label.x_expand = true;
            }
            box.add_child(title);
            box.add_child(value);
            return {box, value};
        };

        const memory = group('الذاكرة', '');
        const uptime = group('النظام يعمل', '');
        this._memoryValue = memory.value;
        this._uptimeValue = uptime.value;

        this._words.add_child(memory.box);
        this._words.add_child(uptime.box);

        this.add_child(this._ringBox);
        this.add_child(this._words);

        this.refresh();
    }

    refresh() {
        const memory = readMemory();
        if (memory) {
            const totalGb = memory.total / 1024 / 1024;
            const usedGb = memory.used / 1024 / 1024;
            const percent = Math.round(100 * memory.used / memory.total);
            this._ring.setPercent(percent);
            this._ringValue.set_text(toArabic(percent));
            this._memoryValue.set_text(
                `${toArabic(usedGb.toFixed(1))} من ${toArabic(Math.round(totalGb))} جيجا`);
        }

        const [ok, uptime] = GLib.file_get_contents('/proc/uptime');
        if (ok) {
            const seconds = Number(new TextDecoder().decode(uptime).split(' ')[0]);
            const days = Math.floor(seconds / 86400);
            const hours = Math.floor((seconds % 86400) / 3600);
            const minutes = Math.floor((seconds % 3600) / 60);
            const parts = [];
            if (days > 0)
                parts.push(`${toArabic(days)} يوم`);
            if (hours > 0)
                parts.push(`${toArabic(hours)} ساعة`);
            parts.push(`${toArabic(minutes)} دقيقة`);
            this._uptimeValue.set_text(parts.join(' و'));
        }
    }
});

const ClockCard = GObject.registerClass(
class ClockCard extends St.BoxLayout {
    _init() {
        super._init({
            style_class: 'ather-widget ather-widget-clock',
            vertical: true,
            reactive: false,
            track_hover: false,
        });

        this._time = new St.Label({style_class: 'ather-clock-time', text: ''});
        this._date = new St.Label({style_class: 'ather-clock-date', text: ''});
        this._second = new St.Label({style_class: 'ather-clock-second', text: ''});
        for (const label of [this._time, this._date, this._second]) {
            label.x_align = Clutter.ActorAlign.END;
            label.x_expand = true;
        }

        this._spacer = new St.Widget({y_expand: true});

        this.add_child(this._time);
        this.add_child(this._date);
        this.add_child(this._spacer);
        this.add_child(this._second);
        this.refresh();
    }

    refresh() {
        const now = GLib.DateTime.new_now_local();
        this._time.set_text(toArabic(now.format('%H:%M')));
        this._date.set_text(toArabic(now.format('%A، %e %B')));
        // the small line under the date is a second clock in the mockup; Mecca is the
        // nearest city a desktop in Egypt would carry a second time for
        const mecca = now.to_timezone(new GLib.TimeZone('Asia/Riyadh'));
        this._second.set_text(toArabic(mecca.format('%H:%M')));
    }
});

export default class AtherWidgetsExtension extends Extension {
    enable() {
        this._memory = new MemoryCard();
        this._clock = new ClockCard();

        const group = Main.layoutManager._backgroundGroup ?? Main.uiGroup;
        group.add_child(this._memory);
        group.add_child(this._clock);

        this._place();
        this._monitorsId = Main.layoutManager.connect('monitors-changed', () => this._place());

        this._timerId = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 20, () => {
            this._memory.refresh();
            this._clock.refresh();
            return GLib.SOURCE_CONTINUE;
        });
    }

    _place() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor)
            return;
        const width = monitor.width;
        const height = monitor.height;

        // the mockup, measured on 1440 and scaled: cards 288x172 there, so 20.0% of
        // the width by 19.1% of the height; left edge 56/1440 in, top 94/900 down
        const cardWidth = Math.round(width * 0.200);
        const cardHeight = Math.round(height * 0.191);
        const marginX = Math.round(width * 0.039);
        const marginY = Math.round(height * 0.104);

        for (const card of [this._memory, this._clock])
            card.set_size(cardWidth, cardHeight);

        this._memory.set_position(monitor.x + marginX, monitor.y + marginY);
        this._clock.set_position(
            monitor.x + width - marginX - cardWidth,
            monitor.y + marginY);
    }

    disable() {
        if (this._timerId) {
            GLib.source_remove(this._timerId);
            this._timerId = 0;
        }
        if (this._monitorsId) {
            Main.layoutManager.disconnect(this._monitorsId);
            this._monitorsId = 0;
        }
        for (const actor of [this._memory, this._clock]) {
            actor?.destroy();
        }
        this._memory = null;
        this._clock = null;
    }
}
