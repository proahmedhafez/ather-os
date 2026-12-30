/* Ather OS — Settings. The page draws what ather_backend answers; it never
   invents a value. Opened with ?demo it draws the mockup's own values instead,
   which is how the approved frames are compared with the built app. */

/* The page is opened from file://, where a ?query is part of the file name and
   the file is then not found: flags live in the hash instead. */
const HASH = location.hash.replace(/^#/, '').split(',').filter(Boolean);
const FLAGS = window.ATHER_FLAGS || {};
const DEMO = FLAGS.demo !== undefined ? FLAGS.demo : HASH.includes('demo');
const OPAQUE = FLAGS.opaque !== undefined ? FLAGS.opaque : HASH.includes('opaque');
const AR = {0:'٠',1:'١',2:'٢',3:'٣',4:'٤',5:'٥',6:'٦',7:'٧',8:'٨',9:'٩'};
const ar = v => String(v).replace(/[0-9]/g, d => AR[d]);
/* A number with the unit it is counted in. `num` is for a unit that is a symbol
   (٪ × · / :), `unit` for a unit that is an Arabic word; both keep the number
   and its unit as one run, so no unit ever flips to the wrong side of its
   number. See .n and .t in style.css. */
const num = (v, u = '٪') => `<span class="n">${ar(v)}${u}</span>`;
const unit = (v, u) => `<span class="t">${ar(v)} ${u}</span>`;

const SECTIONS = [
  {id:'net',        name:'الشبكة',    icon:'i-wifi',    title:'الشبكة',    sub:'الإنترنت والشبكات المحيطة'},
  {id:'bt',         name:'بلوتوث',    icon:'i-bt',      title:'بلوتوث',    sub:'الأجهزة القريبة والاتصال'},
  {id:'display',    name:'الشاشات',   icon:'i-display', title:'الشاشات',   sub:'الدقة والمعدل والمقياس'},
  {id:'sound',      name:'الصوت',     icon:'i-vol',     title:'الصوت',     sub:'مستوى الصوت ومخارج الصوت'},
  {id:'power',      name:'الطاقة',    icon:'i-bat',     title:'الطاقة',    sub:'البطارية وأداء النظام'},
  {id:'appearance', name:'المظهر',    icon:'i-appear',  title:'المظهر',    sub:'شكل النظام والألوان'},
  {id:'apps',       name:'التطبيقات', icon:'i-apps',    title:'التطبيقات', sub:'المثبتة على النظام'},
  {id:'accounts',   name:'الحسابات',  icon:'i-user',    title:'الحسابات',  sub:'المستخدمون على الجهاز'},
  {id:'privacy',    name:'الخصوصية',  icon:'i-shield',  title:'الخصوصية',  sub:'ما يشاركه النظام وما يحتفظ به'}
];

/* ------------------------------------------------------------------ bridge */
let seq = 0;
const pending = new Map();

function call(cmd, args) {
  if (DEMO) {
    const key = cmd.split('.')[0];
    const table = {net:'net', appearance:'appearance', shell:'appearance', bluetooth:'bt',
                   sound:'sound', power:'power', display:'display', apps:'apps',
                   accounts:'accounts', privacy:'privacy'};
    const data = (window.ATHER_DEMO_DATA || {})[table[key]] ?? null;
    if (data) return Promise.resolve(JSON.parse(JSON.stringify(data)));
  }
  if (!window.webkit || !window.webkit.messageHandlers.ather) return Promise.reject(new Error('لا يوجد اتصال بالنظام'));
  const id = ++seq;
  return new Promise((resolve, reject) => {
    pending.set(id, {resolve, reject});
    window.webkit.messageHandlers.ather.postMessage(JSON.stringify({id, cmd, args: args || {}}));
  });
}

window.atherReply = (id, payload) => {
  const slot = pending.get(id);
  if (!slot) return;
  pending.delete(id);
  if (payload && payload.ok) slot.resolve(payload.data);
  else slot.reject(new Error((payload && payload.error) || 'خطأ غير معروف'));
};

/* --------------------------------------------------------------- fragments */
const svg = (id, cls, extra) => `<svg class="ic ${cls||''}" ${extra||''}><use href="#${id}"/></svg>`;
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const head = (title, sub) => `<div class="c-head"><div class="c-title">${title}</div><div class="c-sub">${sub}</div></div>`;
const strength = s => s >= 70 ? 'قوي' : s >= 45 ? 'متوسط' : 'ضعيف';

function toggle(on, cls) {
  return `<div class="tg ${on ? 'on' : 'off'} ${cls || ''}"><i></i></div>`;
}

/* ------------------------------------------------------------------ network */
function netRow(n) {
  const bits = [n.secure ? 'محمية بكلمة سر' : 'مفتوحة'];
  if (n.band) bits.push(n.band);
  if (n.signal < 45) bits.push('إشارة ضعيفة');
  const pill = n.active ? '<span class="pill">متصل</span>'
             : (!n.secure ? '<span class="pill ghost">مفتوحة</span>' : '');
  const lock = n.secure ? `<svg class="ic li-lock"><use href="#i-lock"/></svg>` : '';
  return `<div class="li${n.active ? '' : ' click'}" data-ssid="${esc(n.ssid)}" data-secure="${n.secure ? 1 : 0}">
    ${svg('i-signal', 'li-ic')}
    <div class="li-txt"><div class="li-name">${esc(n.ssid)}${lock}</div><div class="li-sub">${bits.join(' · ')}</div></div>
    ${pill}</div>`;
}

function renderNet(d) {
  const rows = d.networks.slice(0, 5).map(netRow).join('');
  const hero = d.active
    ? `<div class="hero-name">متصل بـ ${esc(d.active.ssid)}</div>
       <div class="hero-meta"><span>${strength(d.active.signal)}</span>${d.active.band ? `<i class="dot"></i><span>${esc(d.active.band)}</span>` : ''}${d.active.rate ? `<i class="dot"></i>${unit(d.active.rate, 'ميغابت في الثانية')}` : ''}</div>`
    : `<div class="hero-name">${d.wifi ? 'مش متصل بشبكة' : 'الواي فاي مقفول'}</div>
       <div class="hero-meta"><span>${d.wifi ? 'اختار شبكة من اللي تحت' : 'شغّله عشان تشوف الشبكات'}</span></div>`;
  const wired = d.wired && d.wired.length
    ? d.wired.map(w => `<div class="li" style="border-top:0">${svg('i-plug','li-ic')}
        <div class="li-txt"><div class="li-name">كابل الشبكة</div>
        <div class="li-sub">${w.connected ? 'موصول' : 'غير موصول'}${w.named ? ' · ' + esc(w.label) : ''}</div></div>
        ${toggle(w.connected, 'locked')}</div>`).join('')
    : `<div class="li" style="border-top:0">${svg('i-plug','li-ic')}
        <div class="li-txt"><div class="li-name">كابل الشبكة</div><div class="li-sub">مفيش كارت شبكة سلكية</div></div>
        ${toggle(false,'locked')}</div>`;
  return head('الشبكة', 'الإنترنت والشبكات المحيطة') + `<div class="cards">
    <div class="card hero">
      <div class="hero-ic">${svg('i-wifi')}</div>
      <div class="hero-txt">${hero}</div>
      ${toggle(d.wifi, 'act-wifi')}
    </div>
    <div class="card">
      <div class="card-head"><div class="card-t">شبكات متاحة</div><div class="card-t" style="color:rgba(255,255,255,.3)">${unit(d.networks.length, 'شبكات')}</div></div>
      <div class="list">${rows || `<div class="li" style="border-top:0"><div class="li-txt"><div class="li-sub">مفيش شبكات ظاهرة</div></div></div>`}</div>
    </div>
    <div class="card">
      <div class="card-t" style="margin-bottom:2px">الشبكات السلكية</div>
      ${wired}
    </div></div>`;
}

/* --------------------------------------------------------------- appearance */
function renderAppearance(d) {
  const mode = d.mode || 'auto';
  const seg = [['dark','غامق'],['light','فاتح'],['auto','تلقائي']]
    .map(([key,label]) => `<span class="${key === mode ? 'on' : ''}" data-mode="${key}">${label}</span>`).join('');
  const walls = (d.wallpapers || []).slice(0, 3).map((src, i) =>
    `<div class="thumb ${i === d.wallpaperIndex ? 'on' : ''}" data-wall="${i}" style="background-image:url('${esc(src)}')">
      <div class="chk"><svg viewBox="0 0 24 24"><path d="M5 12.5 10 17.5 19 7"/></svg></div></div>`).join('');
  const pct = d.knobPct !== undefined ? d.knobPct
    : Math.max(0, Math.min(100, ((d.scale || 100) - SCALE_MIN) / (SCALE_MAX - SCALE_MIN) * 100));
  return head('المظهر', 'شكل النظام والألوان') + `<div class="cards">
    <div class="card">
      <div class="card-t">النمط</div>
      <div class="seg" style="margin-top:10px">${seg}</div>
    </div>
    <div class="card">
      <div class="card-t">الخلفية</div>
      <div class="thumbs">${walls}</div>
    </div>
    <div class="card">
      <div class="card-t">حجم الواجهة</div>
      <div class="slider">
        <div class="track drag" id="scale-track"><div class="fill" style="width:${pct}%"></div>
          <div class="knob" style="right:${pct}%"></div></div>
        <div class="ticks"><span>${ar(SCALE_MIN)}٪</span><span class="now">${ar(d.scale || 100)}٪</span><span>${ar(SCALE_MAX)}٪</span></div>
      </div>
    </div>
    <div class="card">
      <div class="card-t" style="margin-bottom:4px">الشريط السفلي</div>
      <div class="split"><div class="split-l" id="autohide-row"><div class="split-n">إخفاء تلقائي</div>
        <div class="split-s">يختفي لما المؤشر يبعد عن تحت الشاشة</div></div>
        ${toggle(d.autohide, 'act-autohide')}</div>
      <div class="timing" id="timing" hidden>
        <div class="split"><div class="split-l"><div class="split-n">مدة الظهور</div>
          <div class="split-s">قد إيه الشريطين يفضلوا ظاهرين بعد ما يطلعوا</div></div>
          <div class="stepper"><span class="step" data-key="hold" data-d="-1">−</span><b id="hold">${ar(d.hold)}</b><span class="step" data-key="hold" data-d="1">+</span></div></div>
        <div class="split"><div class="split-l"><div class="split-n">مهلة الإخفاء</div>
          <div class="split-s">قد إيه يستنوا بعد ما المؤشر يبعد</div></div>
          <div class="stepper"><span class="step" data-key="hideDelay" data-d="-1">−</span><b id="hideDelay">${ar(d.hideDelay)}</b><span class="step" data-key="hideDelay" data-d="1">+</span></div></div>
      </div>
      <div class="split"><div class="split-l"><div class="split-n">تكبير الأيقونة</div>
        <div class="split-s">الأيقونة اللي تحت المؤشر تكبر شوية</div></div>
        ${toggle(d.iconBoost, 'act-boost')}</div>
    </div></div>`;
}

/* --------------------------------------------------------------- other pages */
function renderBt(d) {
  const rows = (d.devices || []).slice(0, 4).map(dev => `<div class="li">${svg('i-bt','li-ic')}
      <div class="li-txt"><div class="li-name">${esc(dev.name)}</div>
      <div class="li-sub">${dev.connected ? 'موصول' : dev.paired ? 'مقترن' : 'مش مقترن'}</div></div>
      ${dev.connected ? '<span class="pill">موصول</span>' : ''}</div>`).join('');
  return head('بلوتوث', 'الأجهزة القريبة والاتصال') + `<div class="cards">
    <div class="card hero">
      <div class="hero-ic">${svg('i-bt')}</div>
      <div class="hero-txt"><div class="hero-name">${d.powered ? 'بلوتوث مفعّل' : 'بلوتوث مقفول'}</div>
        <div class="hero-meta"><span>${d.powered ? unit((d.devices || []).length, 'جهاز معروف') : 'شغّله عشان تبحث عن الأجهزة'}</span></div></div>
      ${toggle(d.powered, 'act-bt')}
    </div>
    <div class="card"><div class="card-t" style="margin-bottom:2px">الأجهزة</div>
      <div class="list">${rows || `<div class="li" style="border-top:0"><div class="li-txt"><div class="li-sub">مفيش أجهزة مسجلة</div></div></div>`}</div>
    </div></div>`;
}

function renderDisplay(d) {
  const rows = (d.monitors || []).map(m => `
    <div class="split"><div class="split-l"><div class="split-n">${esc(m.product || m.connector)}</div>
      <div class="split-s">${esc(m.connector)}</div></div>
      <div class="split-v"><span class="n">${ar(m.width)} × ${ar(m.height)}</span> · <span class="t">${ar(String(m.rate).replace(/\.0+$/, ''))} هرتز</span></div></div>`).join('');
  return head('الشاشات', 'الدقة والمعدل والمقياس') + `<div class="cards">
    <div class="card"><div class="card-t" style="margin-bottom:4px">الشاشة الحالية</div>
      ${rows || `<div class="split"><div class="split-l"><div class="split-n">مفيش شاشة مقروءة</div>
        <div class="split-s">النظام ماردّش على استعلام الشاشات</div></div></div>`}
      <div class="split"><div class="split-l"><div class="split-n">مقياس الواجهة</div>
        <div class="split-s">تكبير النظام كله</div></div><div class="split-v">${num(Math.round((d.scale || 1) * 100))}</div></div>
    </div>
    <div class="card"><div class="soon">${svg('i-display')}<span>تغيير الدقة من هنا لسه مش مبني — بيتظبط دلوقتي من شاشة جنوم.</span></div></div></div>`;
}

function renderSound(d) {
  const rows = (d.outputs || []).slice(0, 4).map(o => `<div class="li">${svg('i-vol','li-ic')}
      <div class="li-txt"><div class="li-name">${esc(o.name)}</div><div class="li-sub">مخرج صوت</div></div>
      ${o.default ? '<span class="pill">افتراضي</span>' : ''}</div>`).join('');
  return head('الصوت', 'مستوى الصوت ومخارج الصوت') + `<div class="cards">
    <div class="card"><div class="card-t">مستوى الصوت</div>
      <div class="slider"><div class="track drag" id="vol-track"><div class="fill" style="width:${Math.min(100, d.volume)}%"></div>
        <div class="knob" style="right:${Math.min(100, d.volume)}%"></div></div>
        <div class="ticks"><span>٠٪</span><span>${ar(d.volume)}٪</span><span>١٠٠٪</span></div></div>
    </div>
    <div class="card"><div class="card-t" style="margin-bottom:2px">مخارج الصوت</div>
      <div class="list">${rows || `<div class="li" style="border-top:0"><div class="li-txt"><div class="li-sub">مفيش مخرج صوت</div></div></div>`}</div></div></div>`;
}

function renderPower(d) {
  const seg = [['performance','أداء'],['balanced','متوازن'],['power-saver','توفير']]
    .map(([k,l]) => `<span class="${k === d.profile ? 'on' : ''}" data-profile="${k}">${l}</span>`).join('');
  const hero = d.hasBattery
    ? `<div class="hero-name">البطارية ${num(d.battery)}</div><div class="hero-meta"><span>${d.state === 'Charging' ? 'بتتشحن' : d.state === 'Discharging' ? 'بتفضى' : 'مستقرة'}</span></div>`
    : `<div class="hero-name">مفيش بطارية</div><div class="hero-meta"><span>الجهاز على الكهربا</span></div>`;
  return head('الطاقة', 'البطارية وأداء النظام') + `<div class="cards">
    <div class="card hero"><div class="hero-ic">${svg('i-bat')}</div><div class="hero-txt">${hero}</div></div>
    <div class="card"><div class="card-t">نمط الأداء</div><div class="seg" style="margin-top:10px">${seg}</div></div></div>`;
}

function renderApps(d) {
  const rows = (d.apps || []).slice(0, 6).map(a => `<div class="li">${svg('i-apps','li-ic')}
      <div class="li-txt"><div class="li-name">${esc(a.name)}</div></div></div>`).join('');
  return head('التطبيقات', 'المثبتة على النظام') + `<div class="cards">
    <div class="card"><div class="card-head"><div class="card-t">التطبيقات</div>
      <div class="card-t" style="color:rgba(255,255,255,.3)">${unit(d.count, 'تطبيق')}</div></div>
      <div class="list">${rows || `<div class="li" style="border-top:0"><div class="li-txt"><div class="li-sub">مفيش تطبيقات</div></div></div>`}</div></div></div>`;
}

function renderAccounts(d) {
  const rows = (d.users || []).slice(0, 3).map(u => `<div class="li">${svg('i-user','li-ic')}
      <div class="li-txt"><div class="li-name">${esc(u.name)}</div><div class="li-sub">${esc(u.user)}</div></div></div>`).join('');
  return head('الحسابات', 'المستخدمون على الجهاز') + `<div class="cards">
    <div class="card"><div class="card-t" style="margin-bottom:2px">المستخدمون</div>
      <div class="list">${rows || `<div class="li" style="border-top:0"><div class="li-txt"><div class="li-sub">مفيش مستخدمين</div></div></div>`}</div></div></div>`;
}

function renderPrivacy(d) {
  const rows = (d.rows || []).map(r => `<div class="split"><div class="split-l">
      <div class="split-n">${esc(r.label)}</div></div>${toggle(r.on, 'act-privacy')}${''}</div>`).join('');
  return head('الخصوصية', 'ما يشاركه النظام وما يحتفظ به') + `<div class="cards">
    <div class="card">${rows}</div></div>`;
}

/* -------------------------------------------------------------------- shell */
const RENDER = {net:renderNet, appearance:renderAppearance, bt:renderBt, display:renderDisplay,
                sound:renderSound, power:renderPower, apps:renderApps, accounts:renderAccounts,
                privacy:renderPrivacy};

let current = 0;

function buildNav() {
  const nav = document.getElementById('nav');
  nav.innerHTML = SECTIONS.map((s, i) => {
    const sep = i === 5 ? '<div class="nav-sep"></div>' : '';
    return `${sep}<div class="row${i === current ? ' on' : ''}" data-i="${i}">${svg(s.icon)}<span>${s.name}</span></div>`;
  }).join('');
}

async function show(index) {
  current = index;
  document.querySelectorAll('.nav .row').forEach(r => r.classList.toggle('on', +r.dataset.i === index));
  const section = SECTIONS[index];
  const box = document.getElementById('content');
  box.innerHTML = head(section.title, section.sub) + `<div class="cards"></div>`;
  try {
    const data = await call(section.id === 'net' ? 'net.status'
      : section.id === 'appearance' ? 'appearance.get'
      : section.id === 'bt' ? 'bluetooth.status'
      : section.id === 'sound' ? 'sound.status'
      : section.id === 'power' ? 'power.status'
      : section.id === 'display' ? 'display.status'
      : section.id === 'apps' ? 'apps.list'
      : section.id === 'accounts' ? 'accounts.list' : 'privacy.status');
    if (current !== index) return;
    box.innerHTML = RENDER[section.id](data || {});
    wire(section.id, data || {});
  } catch (error) {
    if (current !== index) return;
    box.innerHTML = head(section.title, section.sub) +
      `<div class="cards"><div class="card"><div class="err">${esc(error.message || error)}</div></div></div>`;
  }
}

/* ------------------------------------------------------------------ actions */
function wire(id, data) {
  const box = document.getElementById('content');

  if (id === 'net') {
    const hero = box.querySelector('.act-wifi');
    if (hero) hero.onclick = async () => {
      hero.classList.toggle('on'); hero.classList.toggle('off');
      await call('net.wifi', {on: hero.classList.contains('on')});
      show(current);
    };
    box.querySelectorAll('.li.click').forEach(row => {
      row.onclick = () => {
        const ssid = row.dataset.ssid;
        const secure = row.dataset.secure === '1';
        if (!secure) { call('net.connect', {ssid}).then(() => show(current)); return; }
        askPassword(ssid);
      };
    });
  }

  if (id === 'appearance') {
    box.querySelectorAll('.seg span[data-mode]').forEach(span => {
      span.onclick = async () => { await call('appearance.mode', {mode: span.dataset.mode}); show(current); };
    });
    box.querySelectorAll('.thumb').forEach(thumb => {
      thumb.onclick = async () => { await call('appearance.wallpaper', {index: +thumb.dataset.wall}); show(current); };
    });
    const auto = box.querySelector('.act-autohide');
    if (auto) auto.onclick = async () => {
      auto.classList.toggle('on'); auto.classList.toggle('off');
      await call('shell.set', {autohide: auto.classList.contains('on')});
    };
    const autohideRow = box.querySelector('#autohide-row');
    if (autohideRow) autohideRow.onclick = () => {
      const panel = box.querySelector('#timing');
      if (panel) panel.hidden = !panel.hidden;
    };
    let timings = {hold: data.hold, hideDelay: data.hideDelay};
    box.querySelectorAll('.stepper .step').forEach(step => {
      step.onclick = async event => {
        event.stopPropagation();
        const key = step.dataset.key;
        const next = Math.max(0, Math.min(60, (timings[key] || 0) + Number(step.dataset.d)));
        timings[key] = next;
        const label = box.querySelector('#' + key);
        if (label) label.textContent = ar(next);
        await call('shell.set', {[key]: next});
      };
    });
    const boost = box.querySelector('.act-boost');
    if (boost) boost.onclick = async () => {
      boost.classList.toggle('on'); boost.classList.toggle('off');
      await call('shell.set', {iconBoost: boost.classList.contains('on')});
    };
    dragScale(box.querySelector('#scale-track'));
  }

  if (id === 'bt') {
    const power = box.querySelector('.act-bt');
    if (power) power.onclick = async () => {
      power.classList.toggle('on'); power.classList.toggle('off');
      await call('bluetooth.power', {on: power.classList.contains('on')});
      show(current);
    };
  }

  if (id === 'sound') dragVolume(box.querySelector('#vol-track'), data);

  if (id === 'power') {
    box.querySelectorAll('.seg span[data-profile]').forEach(span => {
      span.onclick = async () => { await call('power.profile', {profile: span.dataset.profile}); show(current); };
    });
  }

  if (id === 'privacy') {
    const rows = box.querySelectorAll('.split');
    rows.forEach((row, i) => {
      const tg = row.querySelector('.tg');
      if (!tg) return;
      tg.onclick = async () => {
        tg.classList.toggle('on'); tg.classList.toggle('off');
        await call('privacy.set', {key: data.rows[i].key, on: tg.classList.contains('on')});
      };
    });
  }
}

const SCALE_MIN = 90;
const SCALE_MAX = 110;

function dragScale(track) {
  if (!track) return;
  const set = async event => {
    const rect = track.getBoundingClientRect();
    const ratio = 1 - Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
    const percent = Math.round((SCALE_MIN + ratio * (SCALE_MAX - SCALE_MIN)) / 5) * 5;
    track.querySelector('.fill').style.width = ratio * 100 + '%';
    track.querySelector('.knob').style.right = ratio * 100 + '%';
    await call('appearance.scale', {percent});
  };
  track.onpointerdown = event => {
    track.setPointerCapture(event.pointerId);
    track.onpointermove = move => { if (move.buttons) set(move); };
    track.onpointerup = () => { track.onpointermove = null; show(current); };
    set(event);
  };
}

function dragVolume(track, data) {
  if (!track) return;
  const set = async event => {
    const rect = track.getBoundingClientRect();
    const ratio = 1 - Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
    track.querySelector('.fill').style.width = ratio * 100 + '%';
    track.querySelector('.knob').style.right = ratio * 100 + '%';
    await call('sound.set', {volume: Math.round(ratio * 100)});
  };
  track.onpointerdown = event => {
    track.setPointerCapture(event.pointerId);
    track.onpointermove = move => { if (move.buttons) set(move); };
    track.onpointerup = () => { track.onpointermove = null; show(current); };
    set(event);
  };
}

/* ------------------------------------------------------------------- prompt */
function askPassword(ssid) {
  const overlay = document.createElement('div');
  overlay.className = 'modal';
  overlay.innerHTML = `<div class="modal-card">
    <div class="c-title">${esc(ssid)}</div>
    <div class="c-sub">اكتب كلمة السر عشان تتصل بالشبكة</div>
    <input id="pw" type="password" autocomplete="off">
    <div class="modal-actions"><div class="btn ghost" id="cancel">إلغاء</div><div class="btn" id="ok">اتصل</div></div>
  </div>`;
  document.body.appendChild(overlay);
  const input = overlay.querySelector('#pw');
  input.focus();
  const close = () => overlay.remove();
  overlay.querySelector('#cancel').onclick = close;
  const submit = async () => {
    const password = input.value;
    close();
    const answer = await call('net.connect', {ssid, password});
    if (answer && answer.ok === false) { show(current); }
    else show(current);
  };
  overlay.querySelector('#ok').onclick = submit;
  input.onkeydown = event => { if (event.key === 'Enter') submit(); if (event.key === 'Escape') close(); };
}

/* --------------------------------------------------------------------- boot */
function boot() {
  if (DEMO) {
    const script = document.createElement('script');
    script.src = 'demo.js';
    script.onload = start;
    document.body.appendChild(script);
    return;
  }
  start();
}

function start() {
  if (OPAQUE) document.documentElement.classList.add('opaque');
  buildNav();
  document.getElementById('nav').addEventListener('click', event => {
    const row = event.target.closest('.row');
    if (row) show(+row.dataset.i);
  });
  const query = document.getElementById('q');
  query.addEventListener('input', () => {
    const text = query.value.trim();
    document.querySelectorAll('.nav .row').forEach(row => {
      const name = SECTIONS[+row.dataset.i].name;
      row.style.display = !text || name.includes(text) ? '' : 'none';
    });
  });
  document.getElementById('btn-close').onclick = () => window.close();
  document.getElementById('btn-search').onclick = () => query.focus();
  document.addEventListener('keydown', event => { if (event.key === 'Escape') window.close(); });

  const token = HASH.find(item => /^s\d+$/.test(item));
  const wanted = FLAGS.section !== undefined ? FLAGS.section : (token ? +token.slice(1) : 0);
  const index = Math.min(SECTIONS.length - 1, Math.max(0, wanted));
  show(index);

  const wall = document.getElementById('wall');
  call('appearance.get').then(data => {
    const src = (data && data.wallpapers && data.wallpapers[data.wallpaperIndex || 0]) || 'assets/bg.png';
    wall.style.backgroundImage = `url('${src}')`;
  }).catch(() => {});
}

document.addEventListener('DOMContentLoaded', boot);
