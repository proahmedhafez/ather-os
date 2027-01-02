// Ather OS: the two cards the approved desktop has and stock GNOME does not.
//
// They are plain shell actors parked in the background group, which puts them above
// the wallpaper and below every window: nothing to click, nothing to focus, and
// they disappear the moment a window covers them, like anything else on a desktop.
// The memory card reads /proc/meminfo and the clock reads the local time; both
// refresh on a timer, so the numbers on screen are the machine's, not a picture.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const ARABIC = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];

// the theme's own stylesheet, the one user-theme applies in a session; the greeter
// has to load it by hand because no extension runs user-theme there
const THEME_SHEET = '/usr/share/themes/Ather/gnome-shell/gnome-shell.css';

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
        // the mockup's ring is 68.4 across; the box is 68 and the stroke is 3,
        // so the centre line sits 1.6 inside it rather than 4
        const radius = Math.min(width, height) / 2 - 1.6;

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
            orientation: Clutter.Orientation.HORIZONTAL,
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
            orientation: Clutter.Orientation.VERTICAL,
            x_expand: true,
            // START is the right edge under RTL: the mockup puts every line 22px in
            // from the card's right edge, and END left a 95px gap there
            x_align: Clutter.ActorAlign.START,
            y_align: Clutter.ActorAlign.CENTER,
            style_class: 'ather-widget-words',
        });

        const group = (titleText, valueText) => {
            const box = new St.BoxLayout({
                orientation: Clutter.Orientation.VERTICAL,
                style_class: 'ather-widget-group',
            });
            const title = new St.Label({style_class: 'ather-widget-title', text: titleText});
            const value = new St.Label({style_class: 'ather-widget-sub', text: valueText});
            for (const label of [title, value]) {
                // START is the right edge under RTL, which is where the mockup's
                // lines begin; END had them ragged against the left edge
                label.x_align = Clutter.ActorAlign.START;
                label.x_expand = true;
            }
            box.add_child(title);
            box.add_child(value);
            return {box, value};
        };

        const memory = group('الذاكرة', '');
        // the mockup's second group is a title with a line under it: "النظام يعمل"
        // and "آخر تحديث 12:05". Ours carried the second line's words as the title
        // and dropped the first, which is a difference from the approved desktop
        // even though the time itself was right.
        const updated = group('النظام يعمل', 'آخر تحديث');
        this._memoryValue = memory.value;
        this._updatedValue = updated.value;

        this._words.add_child(memory.box);
        this._words.add_child(updated.box);

        // RTL: the first child of a horizontal box sits on the right. The mockup has
        // the words on the right and the ring on the left, so the words are added
        // first. Build 61 had them the other way round.
        this.add_child(this._words);
        this.add_child(this._ringBox);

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
            // the Arabic decimal separator, not the Latin full stop: the mockup's
            // "1,6" is U+066B and "4.1" with a Latin point is a different character
            this._memoryValue.set_text(
                `${toArabic(usedGb.toFixed(1)).replace('.', '\u066B')} من ` +
                `${toArabic(Math.round(totalGb))} جيجا`);
        }

        const now = GLib.DateTime.new_now_local();
        this._updatedValue?.set_text(`آخر تحديث ${toArabic(now.format('%H:%M'))}`);
    }
});

const ClockCard = GObject.registerClass(
class ClockCard extends St.BoxLayout {
    _init() {
        super._init({
            style_class: 'ather-widget ather-widget-clock',
            orientation: Clutter.Orientation.VERTICAL,
            reactive: false,
            track_hover: false,
        });

        // One label for the whole time, drawn the way the bar draws its own clock.
        // The card used to hold one cell per digit so the width would not move with
        // the digits; measured on run 93's frame that put 126px of ink where the
        // mockup has 86, spread the digits apart, and pushed the colon off its line
        // (a diagonal 32px by 11px). A single label in LTR is the path that already
        // renders correctly in the top bar, so the card uses it too.
        this._time = new St.Label({
            style_class: 'ather-clock-time',
            text: '',
            x_align: Clutter.ActorAlign.START,
            x_expand: true,
        });
        try {
            this._time.set_text_direction(Clutter.TextDirection.LTR);
        } catch (e) {
            logError(e, 'ather-widgets: the clock card could not be pinned to LTR');
        }

        this._date = new St.Label({style_class: 'ather-clock-date', text: ''});
        this._second = new St.Label({style_class: 'ather-clock-second', text: ''});
        // every line is aligned to the card's right edge, including the small second
        // clock: the mockup puts its right edge at x1204, which is the card's own
        // margin, not the opposite corner
        for (const label of [this._time, this._date, this._second]) {
            label.x_align = Clutter.ActorAlign.START;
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
        const digits = toArabic(now.format('%H:%M'));
        this._time.set_text(digits);
        // one line a minute, in ASCII, so a frame that looks wrong can be checked
        // against what the card actually holds instead of against a guess
        const stamp = now.format('%H:%M');
        if (stamp !== this._stamp) {
            this._stamp = stamp;
            console.log(`ather-widgets: clock card ${stamp} label ${digits}`);
        }
        this._date.set_text(toArabic(now.format('%A، %e %B')));
        // the small line under the date is a second clock in the mockup; Riyadh is the
        // nearest city a desktop in Egypt would carry a second time for. The plain
        // TimeZone constructor threw "argument should be a hash with fields to set" in
        // this shell and took the whole extension down with it, so the identifier form
        // is used and the line falls back to local time instead of throwing again.
        let second = now;
        try {
            const tz = GLib.TimeZone.new_identifier
                ? GLib.TimeZone.new_identifier('Asia/Riyadh')
                : new GLib.TimeZone('Asia/Riyadh');
            second = now.to_timezone(tz);
        } catch (e) {
            logError(e, 'ather-widgets: the second clock stays local');
        }
        this._second.set_text(toArabic(second.format('%H:%M')));
    }
});


// ---- the bar and the dock -------------------------------------------------
// The owner's model: while a window is open neither is on screen; the pointer
// reaching the screen edge brings both back; they stay for the hold time and go
// again the hide delay after the pointer leaves them. Both times are gsettings keys
// so the settings app can drive them later - nothing here is a magic number.
const DOCK_UUID = 'dash-to-dock@micxgx.gmail.com';

class Chrome {
    constructor(settings, dock, hairline) {
        this._settings = settings;
        this._dock = dock;
        this._hairline = hairline ?? null;
        this._panelBox = Main.layoutManager.panelBox;
        this._holdUntil = 0;
        this._timers = new Set();
        this._visible = true;
        this._edges = [];
        this._signals = [];
        this._cards = [];
    }

    // the two cards belong to the same model as the bar: while a window is open
    // they are not on screen either. Run 85's installer frame has them floating
    // over the installer, because they were never told to leave.
    setCards(cards) {
        this._cards = cards;
    }

    enable() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor)
            return;

        // two hot edges, three pixels tall: the pointer has somewhere to arrive
        for (const y of [monitor.y, monitor.y + monitor.height - 3]) {
            const edge = new St.Widget({
                style_class: 'ather-hot-edge',
                reactive: true,
                track_hover: true,
                x: monitor.x,
                y,
                width: monitor.width,
                height: 3,
            });
            Main.layoutManager.addChrome(edge);
            edge.connect('enter-event', () => {
                this.reveal();
                return Clutter.EVENT_PROPAGATE;
            });
            this._edges.push(edge);
        }

        // the pointer leaving the bar itself starts the hide countdown
        this._signals.push([Main.panel, Main.panel.connect('leave-event', () => {
            this._scheduleHide();
            return Clutter.EVENT_PROPAGATE;
        })]);

        // a window opening is what hides them, and closing the last one brings the
        // bar back: an empty desktop with no bar has no way to reach anything
        this._signals.push([global.display, global.display.connect('window-created',
            () => this._onWindowCreated())]);
        this._signals.push([global.workspace_manager, global.workspace_manager.connect(
            'active-workspace-changed', () => this._onWindowsChanged())]);

        this._onWindowsChanged();
    }

    _windows() {
        const workspace = global.workspace_manager.get_active_workspace();
        if (!workspace)
            return 0;
        return workspace.list_windows().filter(w =>
            !w.is_skip_taskbar() && w.get_window_type() === 0).length;
    }

    _onWindowCreated() {
        // a window opening is the trigger the owner described: both go at once
        const count = this._windows();
        console.log(`ather-widgets: window created, ${count} on this workspace`);
        if (count > 0)
            this.hide();
    }

    _onWindowsChanged() {
        if (this._windows() === 0)
            this.reveal(true);
        else if (this._visible && Date.now() >= this._holdUntil)
            this._scheduleHide();
    }

    reveal(stay = false) {
        this._clearTimers();
        this._visible = true;
        const hold = this._settings.get_int('reveal-hold');
        this._holdUntil = Date.now() + hold * 1000;

        if (this._panelBox) {
            this._panelBox.show();
            this._panelBox.ease({
                translation_y: 0,
                duration: 180,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
            });
        }
        for (const card of this._cards)
            card?.show();
        if (this._hairline) {
            this._hairline.show();
            this._hairline.ease({
                translation_y: 0,
                duration: 180,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
            });
        }
        // and the reverse: autohide off first, so intellihide does not pull it back
        // out of sight behind showDock(), then the dash back where it belongs
        try {
            this._dockMode(false);
            const dash = this._dock?.dash ?? null;
            if (dash) {
                dash.ease({
                    translation_y: 0,
                    duration: 180,
                    mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                });
            }
            this._dock?.showDock?.();
        } catch (e) {
            logError(e, 'ather-widgets: the dock would not come back');
        }

        // when the hold is over, the pointer being elsewhere starts the delay
        this._after(hold * 1000, () => this._scheduleHide());
        if (stay)
            this._holdUntil = Number.MAX_SAFE_INTEGER;
    }

    _scheduleHide() {
        if (this._windows() === 0)
            return;
        const wait = Math.max(0, this._holdUntil - Date.now());
        this._after(wait, () => {
            const delay = this._settings.get_int('hide-delay');
            this._after(delay * 1000, () => this.hide());
        });
    }

    hide() {
        const open = this._windows();
        console.log(`ather-widgets: hide asked with ${open} windows`);
        if (open === 0)
            return;
        this._clearTimers();
        this._visible = false;
        if (this._panelBox) {
            this._panelBox.ease({
                translation_y: -this._panelBox.height,
                duration: 180,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                onComplete: () => this._panelBox?.hide(),
            });
        }
        for (const card of this._cards)
            card?.hide();
        // the hairline is an actor of its own, so it has to travel with the bar
        if (this._hairline) {
            this._hairline.ease({
                translation_y: -(this._panelBox?.height ?? 30),
                duration: 180,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                onComplete: () => this._hairline?.hide(),
            });
        }
        // Build 65 asked dash-to-dock to hide and the frame still shows the dock, with
        // nothing in the journal to say which of the three steps failed. So each one is
        // reported here, and the dash is moved as well as asked: the actor is the one
        // thing that cannot disagree with the picture.
        try {
            const before = this._dockMode(true);
            const dash = this._dock?.dash ?? null;
            console.log(`ather-widgets: dock hide - manager ${this._dock ? 'yes' : 'no'}, ` +
                        `state ${this._dock?.dockState ?? 'n/a'}, ` +
                        `dash ${dash ? `${dash.width}x${dash.height}` : 'none'}, ` +
                        `mode set ${before}`);
            this._dock?.hideDock?.();
            if (dash) {
                dash.ease({
                    translation_y: dash.height,
                    duration: 180,
                    mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                });
            }
            // and what it looks like a second later: dash-to-dock's own visibility
            // pass runs on a timer, so the state at the moment of asking proves nothing
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, () => {
                const d = this._dock?.dash ?? null;
                console.log(`ather-widgets: dock a second after hiding - state ` +
                            `${this._dock?.dockState ?? 'n/a'}, ` +
                            `translation ${d ? d.translation_y : 'n/a'}, ` +
                            `visible ${d ? d.visible : 'n/a'}`);
                return GLib.SOURCE_REMOVE;
            });
        } catch (e) {
            logError(e, 'ather-widgets: the dock would not hide');
        }
    }

    // dash-to-dock's own visibility code decides what the dock does, and it throws
    // the answer away when the dock is fixed:
    //   if (DockManager.settings.dockFixed || manualhide) {
    //       this.autohideEnabled = false;
    //       this.intellihideEnabled = false;
    //   }
    //   ... else if (dockFixed) this._animateIn(...)
    // The image ships dock-fixed=true, so every autohide key set so far was ignored -
    // which is exactly what build 68 shows: "dash-to-dock autohide on", dock still on
    // screen. So the dock is switched between its two honest modes instead: fixed on
    // an empty desktop, autohiding (and not intellihiding) once a window opens.
    _dockMode(hidden) {
        try {
            if (!this._dockSettings) {
                this._dockSettings = new Gio.Settings({
                    schema_id: 'org.gnome.shell.extensions.dash-to-dock',
                });
            }
            const s = this._dockSettings;
            if (hidden) {
                s.set_boolean('dock-fixed', false);
                s.set_boolean('intellihide', false);
                s.set_boolean('autohide', true);
            } else {
                s.set_boolean('autohide', false);
                s.set_boolean('dock-fixed', true);
            }
            console.log(`ather-widgets: dock mode ${hidden ? 'autohide' : 'fixed'} - ` +
                        `fixed ${s.get_boolean('dock-fixed')}, ` +
                        `intellihide ${s.get_boolean('intellihide')}, ` +
                        `autohide ${s.get_boolean('autohide')}`);
            return true;
        } catch (e) {
            logError(e, 'ather-widgets: the dock settings');
            return false;
        }
    }

    _after(ms, fn) {
        const id = GLib.timeout_add(GLib.PRIORITY_DEFAULT, Math.max(1, Math.round(ms)), () => {
            this._timers.delete(id);
            fn();
            return GLib.SOURCE_REMOVE;
        });
        this._timers.add(id);
    }

    _clearTimers() {
        for (const id of this._timers)
            GLib.source_remove(id);
        this._timers.clear();
    }

    destroy() {
        this._clearTimers();
        for (const [object, id] of this._signals)
            object.disconnect(id);
        this._signals = [];
        for (const edge of this._edges)
            edge.destroy();
        this._edges = [];
        if (this._panelBox) {
            this._panelBox.show();
            this._panelBox.translation_y = 0;
        }
    }
}

export default class AtherWidgetsExtension extends Extension {
    enable() {
        console.log('ather-widgets: enable');

        // The theme's own sheet first, then ours. user-theme is supposed to apply it and
        // does not: capture run 52929096005 measured the stock (111,131,150) accent on
        // the session's checked tiles, and build d53ae56's log shows the rebuild of
        // gnome-shell-theme.gresource never ran because the image has no
        // glib-compile-resources. Loading it here is the same result without a tool:
        // the sheet's rules (the charcoal .quick-toggle:checked among them) reach the
        // session, and ours still load on top of them.
        try {
            const themeSheet = Gio.File.new_for_path(THEME_SHEET);
            if (themeSheet.query_exists(null)) {
                this._theme = St.ThemeContext.get_for_stage(global.stage).get_theme();
                this._themeSheet = themeSheet;
                this._theme.load_stylesheet(themeSheet);
                console.log(`ATHER: session theme loaded ${themeSheet.get_path()}`);
            }
        } catch (e) {
            logError(e, 'ather-widgets: the session theme');
        }

        // A system extension's stylesheet is not loaded by itself in this shell, and
        // without it the cards draw with no surface at all: build 61's frame has the
        // right text in the right place over bare wallpaper, while the stylesheet asks
        // for rgba(20,20,24,0.55) and a 10% white edge. So it is loaded here by hand
        // and unloaded again on disable.
        try {
            this._theme = St.ThemeContext.get_for_stage(global.stage).get_theme();
            this._css = this.dir.get_child('stylesheet.css');
            if (this._css.query_exists(null)) {
                this._theme.load_stylesheet(this._css);
                console.log(`ATHER: stylesheet loaded ${this._css.get_path()}`);
            } else {
                console.log('ATHER: no stylesheet.css beside the extension');
            }
        } catch (e) {
            this._theme = null;
            this._css = null;
            logError(e, 'ather-widgets: the stylesheet');
        }

        // The login screen is the same shell in a different session mode, and it needs
        // the THEME's sheet, not the one above. The cards are not drawn there, and the
        // rule that paints the wallpaper (#lockDialogGroup) lives in
        // /usr/share/themes/Ather/gnome-shell/gnome-shell.css - which user-theme loads
        // in a session and nothing loads in the greeter. Loading the extension's own
        // sheet there, as the previous pass did, put the cards' rules on a screen that
        // has no cards and left #lockDialogGroup at the stock #222226 (capture run
        // 52918050127 measured exactly that, and the log line said which sheet it was).
        // One sheet only: the theme's in the greeter, the extension's in the session.
        if (Main.sessionMode.isGreeter) {
            this._greeter = true;
            try {
                const themeSheet = Gio.File.new_for_path(THEME_SHEET);
                if (themeSheet.query_exists(null)) {
                    this._theme = St.ThemeContext.get_for_stage(global.stage).get_theme();
                    this._themeSheet = themeSheet;
                    this._theme.load_stylesheet(themeSheet);
                    console.log(`ATHER: greeter theme loaded ${themeSheet.get_path()}`);
                } else {
                    console.log(`ATHER: no theme sheet at ${THEME_SHEET}`);
                }
            } catch (e) {
                this._theme = null;
                this._css = null;
                logError(e, 'ather-widgets: the greeter theme');
            }
            this._arabizeClock();
            console.log('ather-widgets: greeter mode, the theme sheet and the clock digits');
            return;
        }
        // One line, no screen: did the NetworkManager dispatcher leave its marker?
        // The session's log reaches the lab's serial console; /var/log does not, and the
        // dispatcher's own console line can be silent for reasons that have nothing to do
        // with whether it ran.
        try {
            const marker = Gio.File.new_for_path('/var/log/ather-dispatcher.ran');
            console.log(`ATHER: dispatcher marker ${marker.query_exists(null) ? 'present' : 'absent'}`);
        } catch (e) {
            console.log(`ATHER: dispatcher marker unreadable: ${e}`);
        }

        // One line about the wired tile's icon, and nothing else. Build 53137276262 read
        // the whole tree: the tile's colour and the icon's colour both arrive at the node
        // (bg 255,255,255,23 unchecked and 69,71,74 checked; icon 233,233,238 and
        // 255,255,255), and the glyph still paints dark - so the icon is drawn with its
        // own colours instead of the colour the theme resolved. The two things this line
        // has to say are its name and the icon style the theme resolved, because those
        // decide whether -st-icon-style: symbolic can reach it at all. The tree dump is
        // gone, and the quick settings menu is no longer opened: the last run's Super
        // press hit an open menu instead of the desktop.
        this._iconDiag = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 12, () => {
            this._iconDiag = 0;
            console.log('ATHER: icon probe fired');
            try {
                const box = Main.panel.statusArea.quickSettings?.menu?.box;
                const find = (node, depth) => {
                    if (!node || depth > 8)
                        return null;
                    if ((node.get_style_class_name?.() ?? '').includes('quick-toggle-has-menu') &&
                        node.constructor?.name === 'NMWiredToggle')
                        return node;
                    for (const kid of node.get_children?.() ?? []) {
                        const hit = find(kid, depth + 1);
                        if (hit)
                            return hit;
                    }
                    return null;
                };
                const tile = box ? find(box, 0) : null;
                if (!tile) {
                    console.log('ATHER: icon probe found no wired tile');
                    return GLib.SOURCE_REMOVE;
                }
                const icons = [];
                const collect = (node, depth) => {
                    if (!node || depth > 6)
                        return;
                    if (node.constructor?.name === 'St_Icon')
                        icons.push(node);
                    for (const kid of node.get_children?.() ?? [])
                        collect(kid, depth + 1);
                };
                collect(tile, 0);
                console.log(`ATHER: icon probe tile cls=[${tile.get_style_class_name()}] icons=${icons.length}`);
                // Is the sheet in this image the sheet in the repository? A build that
                // installs an older theme and a build that installs the current one look
                // identical from outside and behave differently, and the difference
                // between two runs of the same commit was exactly that shape. The hash
                // and the number of checked rules are read from the file the session
                // actually loaded, not from the repository.
                try {
                    const [ok, bytes] = GLib.file_get_contents(THEME_SHEET);
                    if (ok) {
                        const sum = GLib.compute_checksum_for_data(GLib.ChecksumType.SHA256, bytes);
                        const text = new TextDecoder().decode(bytes);
                        const checked = (text.match(/quick-toggle:checked/g) || []).length;
                        const typed = (text.match(/StButton\.quick-toggle:checked/g) || []).length;
                        console.log(`ATHER: theme sheet sha256=${sum} bytes=${bytes.length} ` +
                                    `checked-rules=${checked} typed=${typed}`);
                    } else {
                        console.log(`ATHER: theme sheet unreadable ${THEME_SHEET}`);
                    }
                } catch (e) {
                    console.log(`ATHER: theme sheet error ${e}`);
                }
                try {
                    const w = global.display.focus_window;
                    console.log(`ATHER: focus window ${w ? `${w.get_wm_class() ?? '?'} "${w.get_title() ?? ''}"` : 'none'}`);
                } catch (e) {
                    console.log(`ATHER: focus window unreadable: ${e}`);
                }
                for (const icon of icons) {
                    let line = `ATHER: icon probe cls=[${icon.get_style_class_name?.() ?? ''}]`;
                    try {
                        line += ` icon-name=${icon.icon_name ?? ''} gicon=${icon.gicon ? 'yes' : 'no'}`;
                        // A GIcon decides for itself whether it can be recoloured: a
                        // GThemedIcon carries names that -st-icon-style can pick a
                        // symbolic variant from, a GFileIcon carries pixels and ignores
                        // both the style and the colour. The type and its names are what
                        // separate the two, so they are printed rather than guessed at.
                        const g = icon.gicon;
                        if (g) {
                            line += ` gicon-type=${g.constructor?.name ?? typeof g}`;
                            try {
                                line += ` gicon-string=${g.to_string()}`;
                            } catch (e) {
                                line += ' gicon-string=?';
                            }
                            if (typeof g.get_names === 'function')
                                line += ` gicon-names=${g.get_names().join(',')}`;
                        }
                    } catch (e) {
                        line += ' name=?';
                    }
                    try {
                        const n = icon.get_theme_node();
                        const c = n.get_color('color');
                        line += ` color=(${c.red},${c.green},${c.blue},${c.alpha})`;
                        try {
                            line += ` icon-style=${n.get_string('-st-icon-style')}`;
                        } catch (e) {
                            line += ' icon-style=not-a-string';
                        }
                    } catch (e) {
                        line += ` theme=err(${e})`;
                    }
                    console.log(line);
                }
            } catch (e) {
                logError(e, 'ather-widgets: the icon probe');
            }
            // Whether anything on screen holds the keyboard at all. libinput shows the
            // keys reaching the guest (run 53154869712: KEY_LEFTCTRL and KEY_A as one
            // chord, KEY_A alone, KEY_LEFTMETA and KEY_UP), so a shortcut that does
            // nothing is consumed or delivered to a surface that does not want it. This
            // names the actor that has the key focus while the lab works.
            for (let i = 0; i < 14; i++) {
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, 12000 + i * 9000, () => {
                    try {
                        const focus = global.stage.get_key_focus();
                        const name = focus
                            ? `${focus.constructor?.name ?? '?'}[${focus.get_style_class_name?.() ?? ''}]`
                            : 'none';
                        console.log(`ATHER: key focus ${name}`);
                    } catch (e) {
                        console.log(`ATHER: key focus unreadable: ${e}`);
                    }
                    return GLib.SOURCE_REMOVE;
                });
            }

            for (const t of [33, 48])
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, (12 + t) * 1000, () => {
                    this._logWiredIconGeometry(`t+${12 + t}s`);
                    return GLib.SOURCE_REMOVE;
                });

            for (const t of [0, 10, 20, 35, 50, 70, 100])
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, (12 + t) * 1000, () => {
                    this._accentProbe(`t+${12 + t}s`);
                    return GLib.SOURCE_REMOVE;
                });

            // and then keep it clear: the toggle's own binding can put the GIcon back
            // when NetworkManager reports a change, so it is cleared again a few times
            // across the window in which the lab takes its frames
            for (const delay of [0, 8, 16, 26, 40, 60]) {
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, delay * 1000, () => {
                    const fixed = this._fixWiredIcon();
                    console.log(`ATHER: wired icon fixed=${fixed}`);
                    return GLib.SOURCE_REMOVE;
                });
            }

            // Every one of those passes ran with the panel shut: at t+45s the icon's own
            // box was still 'visible=true mapped=false', so nothing that was applied to
            // the icon before the menu opened can be what the frame shows. The tile is
            // also free to build a new icon when it opens. So the fix runs again the
            // moment the panel opens, and the tree is read out at that point - every
            // actor in the tile with its size and whether it is drawn, so the glyph in
            // the frame can be named instead of guessed at.
            try {
                const qsMenu = Main.panel.statusArea.quickSettings?.menu;
                if (qsMenu) {
                    qsMenu.connect('open-state-changed', (menu, open) => {
                        if (!open)
                            return;
                        for (const delay of [0, 150, 500, 1200, 2500]) {
                            GLib.timeout_add(GLib.PRIORITY_DEFAULT, delay, () => {
                                const fixed = this._fixWiredIcon();
                                console.log(`ATHER: wired icon on-open +${delay}ms fixed=${fixed}`);
                                return GLib.SOURCE_REMOVE;
                            });
                        }
                        for (const delay of [200, 1500]) {
                            GLib.timeout_add(GLib.PRIORITY_DEFAULT, delay, () => {
                                this._dumpWiredTree(`on-open +${delay}ms`);
                                return GLib.SOURCE_REMOVE;
                            });
                        }
                    });
                }
            } catch (e) {
                console.log(`ATHER: wired icon open hook refused: ${e}`);
            }
            return GLib.SOURCE_REMOVE;
        });

        // the bar: the Activities button is the only thing in it that is not the
        // clock or the system status, and the approved desktop has neither; the
        // clock itself moves to the side the owner asked for
        this._activities = Main.panel.statusArea.activities ?? null;
        this._activities?.hide();
        this._moveClock();

        // The mockup centres the date and leaves the time alone at the right. The
        // panel's own clock draws them as one line, so the date is a label of ours in
        // the panel's centre box and the clock is told to show the time only.
        try {
            this._barDate = new St.Label({
                style_class: 'ather-bar-date',
                text: toArabic(GLib.DateTime.new_now_local().format('%A %e %B')),
                y_align: Clutter.ActorAlign.CENTER,
            });
            Main.panel._centerBox?.add_child(this._barDate);
            console.log(`ather-widgets: bar date in ${Main.panel._centerBox ? 'the centre box' : 'nothing'}`);
        } catch (e) {
            this._barDate = null;
            logError(e, 'ather-widgets: the bar date');
        }

        // A card that throws must cost only that card. Both cards used to be built in
        // one unguarded run, so the first bad property took the rest of enable() with
        // it - and with it the bar and dock model below, which is a separate feature.
        try {
            this._memory = new MemoryCard();
        } catch (e) {
            this._memory = null;
            logError(e, 'ather-widgets: the memory card');
        }
        try {
            this._clock = new ClockCard();
        } catch (e) {
            this._clock = null;
            logError(e, 'ather-widgets: the clock card');
        }

        // above the wallpaper, below every window. _backgroundGroup is a
        // Meta.BackgroundGroup and does not paint plain actors, so the cards go into
        // the window group and are pinned directly above the background instead.
        const cards = [this._memory, this._clock].filter(Boolean);
        if (cards.length) {
            try {
                const group = global.window_group;
                for (const card of cards) {
                    group.add_child(card);
                    if (Main.layoutManager._backgroundGroup)
                        group.set_child_above_sibling(card, Main.layoutManager._backgroundGroup);
                }
                console.log(`ather-widgets: cards added (${cards.length} of 2), parent ${group.constructor.name}, ` +
                            `monitor ${Main.layoutManager.primaryMonitor?.width}x${Main.layoutManager.primaryMonitor?.height}`);
            } catch (e) {
                logError(e, 'ather-widgets: the cards could not be added');
            }
        } else {
            console.log('ather-widgets: no card survived its constructor');
        }

        // The hairline under the bar is an actor, not a stylesheet rule. The theme
        // asked for it with box-shadow: inset 0 -1px 0 0 #141414 on #panel, and the
        // captures say that shadow is not painted at all: rows 0-45 of build 59's
        // desktop frame carry no row anywhere near (20,20,20). A one-pixel widget in
        // the chrome layer does draw, and it is measured rather than assumed.
        try {
            this._hairline = new St.Widget({
                style_class: 'ather-hairline',
                reactive: false,
            });
            Main.layoutManager.addChrome(this._hairline);
        } catch (e) {
            this._hairline = null;
            logError(e, 'ather-widgets: the hairline');
        }

        // The panel's own clock formats its text inside the shell, and the shell's
        // numeric locale is not ours to set: LC_NUMERIC made our label Arabic and left
        // the clock's digits Latin. So the clock's text is rewritten whenever it
        // changes, which fixes the digits without touching how the clock works.
        this._arabizeClock();

        this._place();
        this._monitorsId = Main.layoutManager.connect('monitors-changed', () => this._place());

        // The cards used to refresh on a plain 20-second timer, which is up to 20
        // seconds of the previous minute on screen: capture run 52870090634 shot frame
        // 02 at 02:27:05 and the card still read ٠٢:٢٦ while the bar clock read ٠٢:٢٧.
        // So the timer is aligned to the minute instead - it sleeps until just past the
        // next boundary, refreshes, and sleeps again.
        const tick = () => {
            try {
                this._memory?.refresh();
                this._clock?.refresh();
                this._barDate?.set_text(
                    toArabic(GLib.DateTime.new_now_local().format('%A %e %B')));
            } catch (e) {
                logError(e, 'ather-widgets: refresh');
            }
            const now = GLib.DateTime.new_now_local();
            const ms = (60 - now.get_seconds()) * 1000 -
                Math.round(now.get_microsecond() / 1000) + 50;
            this._timerId = GLib.timeout_add(GLib.PRIORITY_DEFAULT,
                Math.max(500, ms), tick);
            return GLib.SOURCE_REMOVE;
        };
        tick();

        // the bar and the dock follow the owner's autohide model, driven by keys
        try {
            this._settings = this.getSettings('org.gnome.shell.extensions.ather.shell');
        } catch (e) {
            this._settings = null;
            logError(e, 'ather: no settings schema, autohide is off');
        }
        if (this._settings?.get_boolean('autohide')) {
            this._chrome = new Chrome(this._settings, null, this._hairline ?? null);
            this._chrome.setCards([this._memory, this._clock].filter(Boolean));
            try {
                this._chrome.enable();
            } catch (e) {
                logError(e, 'ather-widgets: the bar and dock model');
            }
            // dash-to-dock exports its manager; reach it without making our load
            // depend on its file existing
            // The dock has to follow the same model as the bar, and dash-to-dock
            // exports its manager for exactly this. The import used to swallow its own
            // failure, so a null dock looked identical to a dock that refused to hide;
            // build 63's frame kept the dock on screen with nothing in the journal to
            // say why. It reports now, retries once, and falls back to the extension's
            // own autohide key if the manager never arrives.
            this._findDock(0);
        }

        this._watchAppGrid();
    }

    // The app grid keeps the workspace's window previews above it. That is stock
    // behaviour, not a stray actor: in the APP_GRID state ControlsManagerLayout
    // allocates the workspaces display the top 15% of the overview
    // (SMALL_WORKSPACE_RATIO in overviewControls.js), and the display draws the real
    // WindowPreviews of the current workspace. They are windows, not workspace
    // thumbnails - the thumbnails are a separate actor, the ThumbnailsBox. The
    // approved desktop has no previews over the grid, so the display is hidden while
    // the grid is up and comes back on the way out. Nothing is patched: the actor is
    // only told not to draw, and the grid's own box is unchanged.
    _watchAppGrid() {
        const controls = Main.overview?._overview?.controls;
        const adjustment = controls?._stateAdjustment;
        const display = controls?._workspacesDisplay;
        if (!adjustment || !display) {
            console.log('ATHER: no overview controls, the grid keeps its previews');
            return;
        }
        this._gridAdjustment = adjustment;
        this._gridDisplay = display;
        // ControlsState: HIDDEN 0, WINDOW_PICKER 1, APP_GRID 2
        this._gridStateId = adjustment.connect('notify::value', () => {
            display.visible = adjustment.value < 1.5;
        });
        console.log('ATHER: the app grid hides the workspace previews');
    }

    _findDock(attempt) {
        const path = `file:///usr/share/gnome-shell/extensions/${DOCK_UUID}/extension.js`;
        import(path)
            .then(module => {
                if (module.dockManager && this._chrome) {
                    this._chrome._dock = module.dockManager;
                    console.log('ather-widgets: dash-to-dock manager found, the dock follows the bar');
                    // dash-to-dock loads its own stylesheet when it enables, and its
                    // rules for the dock's background have the same specificity as
                    // ours - so whichever loaded last wins, and the frame showed a
                    // zero-pixel change in the dock's region. Ours is loaded again
                    // here, after it, so our edge line and padding are the ones that
                    // apply.
                    try {
                        if (this._theme && this._css) {
                            this._theme.unload_stylesheet(this._css);
                            this._theme.load_stylesheet(this._css);
                            console.log('ather-widgets: stylesheet loaded again after dash-to-dock');
                        }
                    } catch (e) {
                        logError(e, 'ather-widgets: the stylesheet would not reload');
                    }
                    return;
                }
                throw new Error('the module has no dockManager export');
            })
            .catch(e => {
                if (attempt < 2) {
                    GLib.timeout_add(GLib.PRIORITY_DEFAULT, 3000, () => {
                        this._findDock(attempt + 1);
                        return GLib.SOURCE_REMOVE;
                    });
                } else {
                    logError(e, 'ather-widgets: no dock manager, the dock uses its own autohide key');
                }
            });
    }

    _arabizeClock() {
        const menu = Main.panel.statusArea.dateMenu;
        if (!menu) {
            console.log('ather-widgets: no date menu to arabize');
            return;
        }
        const labels = [];
        const walk = actor => {
            if (actor instanceof St.Label)
                labels.push(actor);
            for (const child of actor.get_children())
                walk(child);
        };
        walk(menu);
        console.log(`ather-widgets: clock labels found: ${labels.length}`);
        for (const label of labels) {
            const fix = () => {
                if (this._arabizing)
                    return;
                const text = label.get_text();
                const arabic = toArabic(text);
                if (arabic === text)
                    return;
                this._arabizing = true;
                label.set_text(arabic);
                this._arabizing = false;
            };
            label.connect('notify::text', fix);
            fix();
        }
    }

    _moveClock() {
        // the date menu lives in the panel's centre box; the owner wants it at the
        // side, so it is reparented to the box that renders there
        const dateMenu = Main.panel.statusArea.dateMenu;
        const box = Main.panel._leftBox;
        if (!dateMenu || !box) {
            console.log('ather-widgets: no date menu or no left box');
            return;
        }
        try {
            const parent = dateMenu.get_parent();
            parent?.remove_child(dateMenu);
            box.add_child(dateMenu);
            console.log(`ather-widgets: clock moved from ${parent?.name ?? 'nothing'} to ${box.name}`);
        } catch (e) {
            logError(e, 'ather-widgets: could not move the clock');
        }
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

        const memoryX = monitor.x + marginX;
        const memoryY = monitor.y + marginY;
        const clockX = monitor.x + width - marginX - cardWidth;

        for (const card of [this._memory, this._clock])
            card?.set_size(cardWidth, cardHeight);

        this._memory?.set_position(memoryX, memoryY);
        this._clock?.set_position(clockX, memoryY);

        // the hairline sits on the bar's last row, so it is one pixel above the
        // height the panel actually reports rather than the 30 the theme asks for
        const panelHeight = Main.panel?.height ?? 30;
        if (this._hairline) {
            this._hairline.set_position(monitor.x, monitor.y + panelHeight - 1);
            this._hairline.set_size(width, 1);
        }

        // the geometry is printed so a frame can be checked against numbers rather
        // than against an impression of where the cards look like they sit
        console.log(`ather-widgets: geometry ${width}x${height} card ${cardWidth}x${cardHeight} ` +
                    `memory ${this._memory ? `${memoryX},${memoryY}` : 'none'} ` +
                    `clock ${this._clock ? `${clockX},${memoryY}` : 'none'} ` +
                    `hairline ${this._hairline ? `${width}x1 at y${panelHeight - 1}` : 'none'}`);
    }

    // What the quick settings panel is actually made of. One line per actor that can
    // carry a colour, with the class the shell gave it, its checked state and the
    // background its theme node resolves to, so the checked tile's real selector is a
    // measured name and not another guess.
    // The wired tile's icon is a GIcon as well as a symbolic name, and a GIcon is drawn
    // with its own colours: the node resolves color (255,255,255) and the glyph paints
    // (46,52,54) on a (69,71,74) tile. Clearing the GIcon leaves the symbolic name, which
    // the theme's colour does reach. Wired tile only - the wireless and bluetooth tiles
    // use their GIcon to show connection state, and taking it away there would break more
    // than a colour.
    // The wired tile's device icon is drawn from a GIcon, and the GIcon path does not
    // tint: build 53218085746 (e0c0769) put -st-icon-style on an icon of our own and the
    // glyph stayed (46,52,54) on the checked tile. The probe in that same run names the
    // node the forced-regular lookup really happens on: the tile's own icon already holds
    // the white colour and the symbolic name -
    //   cls=[quick-toggle-icon] icon-name=network-wired-symbolic
    //   gicon-names=network-wired-symbolic,network-symbolic,network-wired,network
    //   color=(255,255,255,255)
    // - and it is still painted with the SVG's own #2e3436, which is what a forced-regular
    // lookup does. So the style goes on that node, and nothing of ours is inserted: one
    // icon, one property, and the frame says whether it took. Wired tile only: the wireless
    // and bluetooth tiles use their GIcon to show connection state.
    _fixWiredIcon() {
        try {
            const box = Main.panel.statusArea.quickSettings?.menu?.box;
            const find = (node, depth) => {
                if (!node || depth > 8)
                    return null;
                if (node.constructor?.name === 'NMWiredToggle')
                    return node;
                for (const kid of node.get_children?.() ?? []) {
                    const hit = find(kid, depth + 1);
                    if (hit)
                        return hit;
                }
                return null;
            };
            const tile = box ? find(box, 0) : null;
            if (!tile)
                return false;
            let icon = null;
            const walk = (node, depth) => {
                if (!node || depth > 6 || icon)
                    return;
                if (node.constructor?.name === 'St_Icon') {
                    const cls = node.get_style_class_name?.() ?? '';
                    const parentCls = node.get_parent?.()?.get_style_class_name?.() ?? '';
                    if (cls.includes('quick-toggle-icon') &&
                        !parentCls.includes('icon-button') &&
                        !parentCls.includes('menu-button'))
                        icon = node;
                }
                for (const kid of node.get_children?.() ?? [])
                    walk(kid, depth + 1);
            };
            walk(tile, 0);
            if (!icon)
                return false;
            try {
                icon.set_style('-st-icon-style: symbolic;');
            } catch (e) {
                console.log(`ATHER: wired icon style refused: ${e}`);
            }
            // st-icon.c, st_icon_style_changed: the icon is only reloaded when the shadow,
            // the icon colours or the icon size change. A change to -st-icon-style alone
            // leaves the texture that was loaded under the old style in place - which is
            // why 53229303513 showed the same (46,52,54) glyph with
            // style=[-st-icon-style: symbolic;] read back off the node. Dropping the gicon
            // and setting it again runs st_icon_update, and that is the call that asks
            // st_theme_node_get_icon_style which way to look the icon up.
            // ...and the node has to exist before the reload can use it. set_style takes
            // the theme node away (st-widget.c, st_widget_style_changed_internal steals
            // priv->theme_node and only rebuilds it when the actor is mapped), and
            // st_icon_update returns at its first line when peek_theme_node gives NULL -
            // so 53238081882's reload ran against no node and changed nothing. Building the
            // node first is what lets the reload see the style.
            try {
                const node = icon.get_theme_node?.() ?? null;
                const gicon = icon.get_gicon?.() ?? null;
                let names = 'none';
                if (gicon) {
                    const n = gicon.get_names?.();
                    names = Array.isArray(n) && n.length ? n.join(',') : String(gicon.to_string?.() ?? '?');
                    icon.set_gicon(null);
                    icon.set_gicon(gicon);
                }
                console.log(`ATHER: wired icon reload node=${node ? 'built' : 'null'} names=${names}`);
            } catch (e) {
                console.log(`ATHER: wired icon reload refused: ${e}`);
            }
            this._wiredIcon = icon;
            return true;
        } catch (e) {
            logError(e, 'ather-widgets: the wired icon');
            return false;
        }
    }

    // What the tile's own icon is doing at the moment the lab has the menu open - its
    // allocation, whether it is drawn at all, the style string that is actually on it, and
    // every other actor in the same box, so a second icon cannot be mistaken for it.
    _logWiredIconGeometry(tag) {
        try {
            const icon = this._wiredIcon;
            let line = icon
                ? `ATHER: wired icon ${tag} tile-icon ${icon.get_width()}x${icon.get_height()} ` +
                  `visible=${icon.visible} mapped=${icon.mapped} ` +
                  `style=[${icon.get_style?.() ?? ''}]`
                : `ATHER: wired icon ${tag} tile-icon absent`;
            const holder = icon?.get_parent?.();
            if (holder) {
                const others = (holder.get_children?.() ?? [])
                    .filter(k => k !== icon)
                    .map(k => `${k.constructor?.name} ${k.get_width()}x${k.get_height()} ` +
                              `visible=${k.visible} mapped=${k.mapped}`);
                line += ` box=[${others.join(' | ')}]`;
            }
            console.log(line);
        } catch (e) {
            console.log(`ATHER: wired icon geometry failed: ${e}`);
        }
    }


    // Every actor in the wired tile, at the moment the panel is open: name, class, size
    // and whether it is drawn. The glyph in the frame is a dark plug and none of the
    // changes made to the tile's own icon moved a pixel of it, so the actor that paints
    // it is named here rather than assumed to be the icon that was found.
    _dumpWiredTree(tag) {
        try {
            const box = Main.panel.statusArea.quickSettings?.menu?.box;
            const find = (node, depth) => {
                if (!node || depth > 8)
                    return null;
                if (node.constructor?.name === 'NMWiredToggle')
                    return node;
                for (const kid of node.get_children?.() ?? []) {
                    const hit = find(kid, depth + 1);
                    if (hit)
                        return hit;
                }
                return null;
            };
            const tile = box ? find(box, 0) : null;
            if (!tile) {
                console.log(`ATHER: wired tree ${tag} no tile`);
                return;
            }
            const lines = [];
            const walk = (node, depth) => {
                if (!node || depth > 5)
                    return;
                let line = `${'  '.repeat(depth)}${node.constructor?.name ?? '?'}` +
                    `[${node.get_style_class_name?.() ?? ''}] ` +
                    `${node.get_width?.() ?? '?'}x${node.get_height?.() ?? '?'} ` +
                    `vis=${node.visible} map=${node.mapped}`;
                try {
                    const g = node.get_gicon?.();
                    if (g) {
                        const n = g.get_names?.();
                        line += ` gicon=${Array.isArray(n) && n.length ? n.join(',') : String(g.to_string?.() ?? '?')}`;
                    }
                } catch (e) { /* not an icon */ }
                lines.push(line);
                for (const kid of node.get_children?.() ?? [])
                    walk(kid, depth + 1);
            };
            walk(tile, 0);
            for (const line of lines)
                console.log(`ATHER: wired tree ${tag} ${line}`);
        } catch (e) {
            console.log(`ATHER: wired tree failed: ${e}`);
        }
    }

    // The same sheet produced (69,71,74) on a checked tile in one run and the slate accent
    // (111,131,150) in the next, with nothing in the sheet different. A colour that
    // changes between runs is a question about who painted last, so this prints, at the
    // moment the lab takes its frames, the tile's resolved background and the accent the
    // theme resolves - and, if the accent cannot be read, it says so instead of throwing.
    _accentProbe(tag) {
        try {
            const box = Main.panel.statusArea.quickSettings?.menu?.box;
            const rgba = c => c ? `${c.red},${c.green},${c.blue},${c.alpha}` : 'null';
            const findChecked = (node, depth) => {
                if (!node || depth > 8)
                    return null;
                const cls = node.get_style_class_name?.() ?? '';
                if (cls.includes('quick-toggle') && !cls.includes('has-menu') && node.checked)
                    return node;
                for (const kid of node.get_children?.() ?? []) {
                    const hit = findChecked(kid, depth + 1);
                    if (hit)
                        return hit;
                }
                return null;
            };
            const tile = box ? findChecked(box, 0) : null;
            let line = `ATHER: accent ${tag}`;
            if (tile) {
                const n = tile.get_theme_node();
                line += ` tile-bg=(${rgba(n.get_background_color())})`;
                try {
                    line += ` accent=(${rgba(n.get_color('-st-accent-color'))})`;
                } catch (e) {
                    line += ' accent=unreadable';
                }
            } else {
                line += ' no-checked-tile';
            }
            console.log(line);
        } catch (e) {
            console.log(`ATHER: accent probe failed: ${e}`);
        }
    }

    disable() {
        try {
            if (this._theme && this._themeSheet)
                this._theme.unload_stylesheet(this._themeSheet);
        } catch (e) {
            logError(e, 'ather-widgets: the theme sheet would not unload');
        }
        this._themeSheet = null;
        try {
            if (this._theme && this._css)
                this._theme.unload_stylesheet(this._css);
        } catch (e) {
            logError(e, 'ather-widgets: the stylesheet would not unload');
        }
        this._theme = null;
        this._css = null;
        this._chrome?.destroy();
        this._chrome = null;
        if (this._gridAdjustment && this._gridStateId) {
            this._gridAdjustment.disconnect(this._gridStateId);
            if (this._gridDisplay)
                this._gridDisplay.visible = true;
        }
        this._gridAdjustment = null;
        this._gridDisplay = null;
        this._gridStateId = 0;
        this._activities?.show();
        this._activities = null;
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
        this._hairline?.destroy();
        this._hairline = null;
        this._barDate?.destroy();
        this._barDate = null;
    }
}
