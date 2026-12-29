/* Ather OS — Files. The window is the approved mockup; everything in it is the
   real machine: ather_files_backend lists, opens, moves, renames and searches
   the actual filesystem. Nothing here invents a file. */
(() => {
'use strict';
const Q = new URLSearchParams(location.search);
const FLAGS = Object.assign({path: '', view: 'grid', demo: true}, window.ATHER_FLAGS || {},
  Object.fromEntries(Q.entries()));
const DEMO = !!FLAGS.demo || !window.webkit;
const $ = (id) => document.getElementById(id);
const AR = (v) => String(v).replace(/[0-9]/g, (d) => '٠١٢٣٤٥٦٧٨٩'[d]);
const el = (tag, cls, html) => { const n = document.createElement(tag); if (cls) n.className = cls; if (html != null) n.innerHTML = html; return n; };

/* ---------- icons ---------- */
function svg(name, size, width) {
  const body = (window.ATHER_ICONS || {})[name] || '';
  return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" `
    + `stroke-width="${width || 1.6}" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`;
}
function ico(name, size, width) { return `<span class="ic">${svg(name, size, width)}</span>`; }

/* ---------- bridge ---------- */
let seq = 0;
const waiting = new Map();
window.atherReply = (id, answer) => {
  const done = waiting.get(id);
  if (!done) return;
  waiting.delete(id);
  if (answer && answer.ok === false) done.reject(new Error(answer.error || 'failed'));
  else done.resolve(answer && 'data' in answer ? answer.data : answer);
};
function call(cmd, args) {
  if (DEMO) return demoCall(cmd, args);
  return new Promise((resolve, reject) => {
    const id = 'r' + (++seq);
    waiting.set(id, {resolve, reject});
    window.webkit.messageHandlers.ather.postMessage(JSON.stringify({id, cmd, args: args || {}}));
    setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); reject(new Error('انتهت المهلة')); } }, 20000);
  });
}

/* ---------- state ---------- */
const S = {
  path: '', view: FLAGS.view === 'list' ? 'list' : 'grid', sort: 'name', dir: 1,
  entries: [], sel: new Set(), anchor: -1, clip: {paths: [], cut: false},
  query: '', places: [], loading: false, viewer: null
};
const TYPE_ICON = {
  dir: 'folder', pdf: 'file-pdf', txt: 'file-text', md: 'file-md', svg: 'file-vector',
  image: 'image', zip: 'file-zip', ppt: 'file-slides', doc: 'document', sheet: 'document',
  video: 'image', audio: 'image', code: 'file-text', file: 'document'
};
const isImage = (e) => e.kind === 'image';

/* ---------- pieces ---------- */
function renderSidebar() {
  const nav = $('nav');
  nav.innerHTML = '';
  S.places.forEach((p, i) => {
    if (p.after) {
      const before = S.places[i - 1];
      if (before && !before.after) nav.appendChild(el('div', 'sep'));
    }
    const row = el('div', 'row' + (p.active ? ' on' : ''));
    row.innerHTML = ico(p.icon === 'i-download' ? 'download' : p.icon === 'i-doc' ? 'document'
      : p.icon === 'i-image' ? 'image' : p.icon === 'i-trash' ? 'trash'
      : p.icon === 'i-network' ? 'network' : 'home', 17, 1.6) + `<span>${p.label}</span>`;
    row.onclick = () => { if (p.path) go(p.path); };
    nav.appendChild(row);
  });
}

function renderCrumbs() {
  const path = $('path');
  path.innerHTML = '';
  const back = el('div', 'pbtn', svg('back', 17, 1.9));
  back.title = 'رجوع';
  back.onclick = () => go(parentOf(S.path));
  path.appendChild(back);
  (S.crumbs || []).forEach((c, i, all) => {
    if (i) path.appendChild(el('span', 'psep', svg('chevron', 13, 2)));
    const last = i === all.length - 1;
    const crumb = el('span', 'crumb' + (last ? ' last' : ''), c.name);
    crumb.onclick = () => go(c.path);
    path.appendChild(crumb);
  });
  path.appendChild(el('div', 'grow'));
  const seg = el('div', 'seg');
  [['list', 'view-list'], ['grid', 'view-grid']].forEach(([view, icon]) => {
    const b = el('div', 'rbtn' + (S.view === view ? ' on' : ''), svg(icon, 16, 1.8));
    b.onclick = () => setView(view);
    seg.appendChild(b);
  });
  path.appendChild(seg);
  const sortBtn = el('div', 'pbtn', svg('sort', 16, 1.8));
  sortBtn.onclick = (ev) => { ev.stopPropagation(); openSort(ev.currentTarget); };
  path.appendChild(sortBtn);
  const more = el('div', 'pbtn', svg('more', 16, 1.8));
  more.onclick = (ev) => { ev.stopPropagation(); openMore(ev.currentTarget); };
  path.appendChild(more);
}

function tileFor(e, i) {
  const t = el('div', 'tile' + (S.sel.has(e.path) ? ' on' : ''));
  t.dataset.i = i;
  t.innerHTML = `<div class="ico">${svg(TYPE_ICON[e.kind] || 'document', 46, 1.45)}</div>`
    + `<div class="nm">${esc(e.name)}</div><div class="mt">${esc(e.meta || e.sizeLabel)}</div>`;
  wireItem(t, e, i);
  return t;
}

function listView() {
  const card = el('div', 'card');
  const head = el('div', 'lhead');
  head.innerHTML = `<div class="lname lname-h"><span>الاسم</span></div><div class="c-size">الحجم</div>`
    + `<div class="c-date">المعدّل</div><div class="c-kind">النوع</div>`;
  card.appendChild(head);
  S.entries.forEach((e, i) => {
    const row = el('div', 'lrow' + (S.sel.has(e.path) ? ' sel' : ''));
    row.dataset.i = i;
    row.innerHTML = `<div class="lname">${ico(TYPE_ICON[e.kind] || 'document', 19, 1.55)}`
      + `<span>${esc(e.name)}</span></div>`
      + `<div class="c-size">${esc(e.sizeCell || e.sizeLabel || '')}</div>`
      + `<div class="c-date">${esc(e.dateLabel || '')}</div>`
      + `<div class="c-kind">${esc(e.typeLabel || '')}</div>`;
    wireItem(row, e, i);
    card.appendChild(row);
  });
  return card;
}

function renderBody() {
  const body = $('body');
  body.innerHTML = '';
  $('title').textContent = S.title || 'المنزل';
  $('sub').textContent = S.sub || '';
  if (!S.entries.length) {
    const e = el('div', 'empty');
    e.innerHTML = ico(S.query ? 'search' : 'folder', 44, 1.3)
      + `<div>${S.query ? 'مفيش نتائج بالاسم ده' : 'المجلد فاضي'}</div>`;
    body.appendChild(e);
    return;
  }
  if (S.view === 'grid') {
    const grid = el('div', 'grid');
    S.entries.forEach((e, i) => grid.appendChild(tileFor(e, i)));
    body.appendChild(grid);
  } else {
    body.appendChild(listView());
  }
}

function renderSpace(space) {
  if (!space) return;
  $('bar').style.width = Math.max(2, Math.min(100, space.percent || 0)) + '%';
  $('space-val').textContent = space.label || '';
}

function esc(v) {
  return String(v).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
}
function parentOf(p) {
  if (!p) return '';
  const parts = p.replace(/\/+$/, '').split('/');
  parts.pop();
  return parts.join('/') || '/';
}
window.ATHER_APP = {S, call, svg, ico, AR, el, esc, parentOf, renderSidebar, renderCrumbs, renderBody, renderSpace, tileFor, listView, TYPE_ICON, isImage};
/* ---------- data ---------- */
async function boot() {
  $('search-ic').innerHTML = svg('search', 15, 1.8);
  $('btn-find').firstElementChild.innerHTML = svg('search', 15, 1.8);
  $('btn-close').firstElementChild.innerHTML = svg('close', 15, 1.8);
  try {
    const places = await call('fs.places');
    S.places = places.places || [];
  } catch (err) { S.places = []; }
  await go(FLAGS.path || (S.places[0] && S.places[0].path) || '~');
  wireChrome();
}

async function go(path, keep) {
  S.query = '';
  $('q').value = '';
  S.loading = true;
  let data;
  try {
    data = await call('fs.list', {path});
  } catch (err) {
    toast('مش قادر أفتح المجلد: ' + err.message);
    S.loading = false;
    return;
  }
  S.loading = false;
  applyListing(data);
  if (!keep) S.sel.clear();
  if (FLAGS.select) { const hit = S.entries.find((e) => e.name === FLAGS.select); if (hit) S.sel.add(hit.path); }
  const exact = S.places.some((p) => same(p.path, S.path));
  S.places = S.places.map((p) => ({...p, active: exact ? same(p.path, S.path)
    : (p.key === 'home' && String(S.path).startsWith(String(p.path || '/')))}));
  renderAll();
  if (!keep) $('body').scrollTop = 0;
}

function same(a, b) {
  if (!a || !b) return false;
  const norm = (v) => v.replace(/\/+$/, '') || '/';
  return norm(a) === norm(b);
}

function applyListing(data) {
  S.path = data.path || S.path;
  S.crumbs = data.crumbs || [];
  S.title = data.label || 'المنزل';
  S.entries = sortEntries((data.entries || []).map((e) => ({...e})));
  const total = data.total || S.entries.length;
  S.sub = `${data.itemsLabel || AR(total) + ' عنصر'} · ${data.bytesLabel || '—'}`;
  renderSpace(data.space);
}

function sortEntries(list) {
  if (list.every((e) => '_order' in e)) return list.sort((a, b) => a._order - b._order);
  const key = S.sort;
  const cmp = {
    name: (a, b) => a.name.localeCompare(b.name, 'ar'),
    date: (a, b) => (a.date || 0) - (b.date || 0),
    size: (a, b) => (a.size || 0) - (b.size || 0),
    kind: (a, b) => String(a.typeLabel || '').localeCompare(String(b.typeLabel || ''), 'ar')
  }[key] || ((a, b) => a.name.localeCompare(b.name, 'ar'));
  return list.sort((a, b) => (a.dir !== b.dir ? (a.dir ? -1 : 1) : cmp(a, b) * S.dir));
}

function renderAll() {
  renderSidebar();
  renderCrumbs();
  renderBody();
  const seg = $('path').querySelectorAll('.seg .rbtn');
  seg.forEach((b, i) => b.classList.toggle('on', (i === 0 ? 'list' : 'grid') === S.view));
}

function setView(view) {
  S.view = view;
  renderAll();
}

/* ---------- selection ---------- */
function select(path, mode) {
  if (mode === 'toggle') {
    if (S.sel.has(path)) S.sel.delete(path); else S.sel.add(path);
  } else if (mode === 'add') {
    S.sel.add(path);
  } else {
    S.sel.clear();
    S.sel.add(path);
  }
  paintSelection();
}
function paintSelection() {
  document.querySelectorAll('.tile').forEach((t) => {
    const e = S.entries[+t.dataset.i];
    t.classList.toggle('on', !!e && S.sel.has(e.path));
  });
  document.querySelectorAll('.lrow').forEach((t) => {
    const e = S.entries[+t.dataset.i];
    t.classList.toggle('sel', !!e && S.sel.has(e.path));
  });
}
function selectedEntries() { return S.entries.filter((e) => S.sel.has(e.path)); }
function primary() { const s = selectedEntries(); return s[0] || null; }

function wireItem(node, e, i) {
  node.onmousedown = (ev) => {
    if (ev.button === 2) return;
    if (ev.ctrlKey || ev.metaKey) select(e.path, 'toggle');
    else if (ev.shiftKey && S.anchor >= 0) {
      const [a, b] = [Math.min(S.anchor, i), Math.max(S.anchor, i)];
      S.sel.clear();
      for (let k = a; k <= b; k++) S.sel.add(S.entries[k].path);
      paintSelection();
    } else { S.anchor = i; select(e.path, 'single'); }
  };
  node.ondblclick = () => openEntry(e);
  node.oncontextmenu = (ev) => { ev.preventDefault(); openCtx(ev, e); };
}

async function openEntry(e) {
  if (e.dir) { go(e.path); return; }
  if (isImage(e)) { openViewer(e); return; }
  try { await call('fs.open', {path: e.path}); }
  catch (err) { toast('مش قادر أفتح الملف: ' + err.message); }
}

/* ---------- menus ---------- */
function placeMenu(menu, x, y, anchorRect) {
  menu.classList.add('show');
  menu.style.visibility = 'hidden';
  const w = menu.offsetWidth, h = menu.offsetHeight;
  const winW = 1060, winH = 632;
  let left = x - w;                       // Ahmed's call: the menu opens to the left of the file
  if (anchorRect) left = anchorRect.left - w - 6;
  if (left < 8) left = Math.min(x, winW - w - 8);
  let top = y;
  if (top + h > winH - 8) top = Math.max(8, winH - h - 8);
  menu.style.left = Math.max(8, left) + 'px';
  menu.style.top = top + 'px';
  menu.style.visibility = '';
}
function closeMenus() {
  ['ctx', 'more-menu', 'sort-menu'].forEach((id) => $(id).classList.remove('show'));
}
function menuItem(icon, label, key, fn, off) {
  const it = el('div', 'mi' + (off ? ' dim' : ''));
  it.innerHTML = ico(icon, 16, 1.65) + `<span>${label}</span>` + (key ? `<span class="sc">${key}</span>` : '');
  if (!off && fn) it.onclick = () => { closeMenus(); fn(); };
  return it;
}
function sep() { return el('div', 'msep'); }

function openCtx(ev, e) {
  if (!S.sel.has(e.path)) select(e.path, 'single');
  const menu = $('ctx');
  menu.innerHTML = '';
  const one = selectedEntries().length === 1;
  menu.appendChild(menuItem('open', 'فتح', 'Enter', () => openEntry(e), false));
  menu.appendChild(menuItem('new-window', 'فتح في نافذة جديدة', '', () => openEntry(e), false));
  menu.appendChild(sep());
  menu.appendChild(menuItem('cut', 'قص', 'Ctrl+X', () => setClip(false)));
  menu.appendChild(menuItem('copy', 'نسخ', 'Ctrl+C', () => setClip(true)));
  menu.appendChild(menuItem('paste', 'لصق', 'Ctrl+V', () => paste(), !S.clip.paths.length));
  menu.appendChild(sep());
  menu.appendChild(menuItem('rename', 'إعادة تسمية', 'F2', () => startRename(primary()), !one));
  menu.appendChild(menuItem('trash', 'نقل إلى سلة المهملات', 'Delete', () => trashSelection(), false));
  menu.appendChild(sep());
  menu.appendChild(menuItem('info', 'خصائص', 'Alt+Enter', () => showProps(primary()), !one));
  placeMenu(menu, ev.clientX, ev.clientY, ev.currentTarget.getBoundingClientRect());
}

function openMore(btn) {
  const menu = $('more-menu');
  menu.innerHTML = '';
  menu.appendChild(menuItem('plus', 'مجلد جديد', '', () => newFolder()));
  menu.appendChild(menuItem('copy', 'تحديد الكل', 'Ctrl+A', () => selectAll()));
  menu.appendChild(menuItem('open', 'فتح في نافذة جديدة', '', () => openEntry(primary() || {path: S.path, dir: true})));
  menu.appendChild(sep());
  menu.appendChild(menuItem('info', 'خصائص المجلد', '', () => showProps({path: S.path, dir: true})));
  const r = btn.getBoundingClientRect();
  placeMenu(menu, r.left, r.bottom + 6, null);
  menu.style.left = Math.max(8, r.left - 6) + 'px';
}

function openSort(btn) {
  const menu = $('sort-menu');
  menu.innerHTML = '';
  const order = [['name', 'الاسم'], ['date', 'تاريخ المعدّل'], ['size', 'الحجم'], ['kind', 'النوع']];
  order.forEach(([key, label]) => {
    const it = menuItem('sort', label, '', () => { S.sort = key; S.dir = 1; S.entries = sortEntries(S.entries); renderBody(); });
    if (S.sort === key) it.classList.add('hov');
    menu.appendChild(it);
  });
  menu.appendChild(sep());
  menu.appendChild(menuItem('sort', S.dir === 1 ? 'تصاعدي' : 'تنازلي', '', () => {
    S.dir = -S.dir; S.entries = sortEntries(S.entries); renderBody();
  }));
  const r = btn.getBoundingClientRect();
  placeMenu(menu, r.left, r.bottom + 6, null);
  menu.style.left = Math.max(8, r.left - 6) + 'px';
}

/* ---------- clipboard ---------- */
async function setClip(copy) {
  const paths = selectedEntries().map((e) => e.path);
  if (!paths.length) return;
  try {
    const res = await call('fs.clip', {paths, cut: !copy});
    S.clip = {paths: res.paths || paths, cut: res.cut};
    toast(copy ? `اتنسخ ${AR(paths.length)}` : `اتقص ${AR(paths.length)}`);
  } catch (err) { toast(err.message); }
}
async function paste() {
  try {
    const res = await call('fs.paste', {path: S.path});
    S.clip = {paths: (res.clipboard || {}).paths || [], cut: !!(res.clipboard || {}).cut};
    if ((res.failed || []).length) toast('فشل: ' + res.failed[0]);
    await go(S.path, true);
  } catch (err) { toast('مش قادر ألصق: ' + err.message); }
}
function selectAll() { S.entries.forEach((e) => S.sel.add(e.path)); paintSelection(); }

/* ---------- trash / rename / properties ---------- */
async function trashSelection() {
  const paths = selectedEntries().map((e) => e.path);
  if (!paths.length) return;
  try {
    const res = await call('fs.trash', {paths});
    if ((res.failed || []).length) toast('فشل: ' + res.failed[0]);
    else toast(`اتنقل ${AR(paths.length)} لسلة المهملات`);
    S.sel.clear();
    await go(S.path, true);
  } catch (err) { toast('مش قادر أنقل للسلة: ' + err.message); }
}

function startRename(entry) {
  if (!entry) return;
  const node = document.querySelector(`[data-i="${S.entries.indexOf(entry)}"]`);
  if (!node) return;
  const box = node.querySelector('.nm') || node.querySelector('.lname span');
  const input = el('input', 'rename-in');
  input.value = entry.name;
  box.replaceWith(input);
  input.focus();
  const dot = entry.name.lastIndexOf('.');
  input.setSelectionRange(0, entry.dir || dot <= 0 ? entry.name.length : dot);
  let done = false;
  const finish = async (commit) => {
    if (done) return;
    done = true;
    const name = input.value.trim();
    if (commit && name && name !== entry.name) {
      try {
        const res = await call('fs.rename', {path: entry.path, name});
        await go(S.path, true);
        if (res && res.path) { S.sel.clear(); S.sel.add(res.path); paintSelection(); }
      } catch (err) { toast('مش قادر أغير الاسم: ' + err.message); renderBody(); }
    } else renderBody();
  };
  input.onkeydown = (ev) => {
    ev.stopPropagation();
    if (ev.key === 'Enter') finish(true);
    if (ev.key === 'Escape') finish(false);
  };
  input.onblur = () => finish(true);
  input.onclick = (ev) => ev.stopPropagation();
  input.ondblclick = (ev) => ev.stopPropagation();
}

async function showProps(entry) {
  if (!entry) return;
  let p;
  try { p = await call('fs.props', {path: entry.path}); }
  catch (err) { toast('مش قادر أقرا الخصائص: ' + err.message); return; }
  const rows = [
    ['الاسم', p.name, true],
    ['النوع', p.typeLabel + (p.mime && p.mime !== '—' ? ' · ' + p.mime : ''), true],
    ['الحجم', p.sizeLabel, true]
  ];
  if (p.dir) rows.push(['المحتوى', AR(p.items) + ' عنصر', true]);
  rows.push(['آخر تعديل', p.dateLabel, true], ['الصلاحيات', p.mode, false], ['المسار', p.path, false]);
  openSheet(`<h3>خصائص</h3>` + rows.map(([k, v, rtl]) =>
    `<div class="kv"><b>${k}</b><span class="${rtl ? 'rtl' : ''}" title="${esc(v)}">${esc(v)}</span></div>`).join('')
    + `<div class="acts"><button class="pri" onclick="ATHER_CLOSE_SHEET()">تم</button></div>`);
}
function openSheet(html) {
  const sheet = $('sheet');
  sheet.innerHTML = `<div class="dlg">${html}</div>`;
  sheet.classList.add('show');
  window.ATHER_CLOSE_SHEET = () => { sheet.classList.remove('show'); sheet.innerHTML = ''; };
}
function newFolder() {
  openSheet(`<h3>مجلد جديد</h3><input class="fld" id="nf-name" value="مجلد جديد">`
    + `<div class="err" id="nf-err"></div><div class="acts"><button class="pri" id="nf-ok">إنشاء</button>`
    + `<button onclick="ATHER_CLOSE_SHEET()">إلغاء</button></div>`);
  const input = $('nf-name');
  input.focus();
  input.select();
  const submit = async () => {
    const name = input.value.trim();
    if (!name) { $('nf-err').textContent = 'اكتب اسم'; return; }
    try {
      await call('fs.mkdir', {path: S.path, name});
      window.ATHER_CLOSE_SHEET();
      await go(S.path, true);
    } catch (err) { $('nf-err').textContent = err.message; }
  };
  $('nf-ok').onclick = submit;
  input.onkeydown = (ev) => { ev.stopPropagation(); if (ev.key === 'Enter') submit(); if (ev.key === 'Escape') window.ATHER_CLOSE_SHEET(); };
}

/* ---------- search ---------- */
let searchTimer = 0;
function wireSearch() {
  const q = $('q');
  q.oninput = () => {
    clearTimeout(searchTimer);
    const value = q.value.trim();
    searchTimer = setTimeout(() => runSearch(value), 240);
  };
  q.onkeydown = (ev) => {
    ev.stopPropagation();
    if (ev.key === 'Escape') { q.value = ''; runSearch(''); q.blur(); }
  };
  $('search').onclick = () => q.focus();
  q.onfocus = () => $('search').classList.add('focus');
  q.onblur = () => $('search').classList.remove('focus');
}
async function runSearch(value) {
  S.query = value;
  if (!value) { await go(S.path, true); return; }
  try {
    const res = await call('fs.search', {root: S.path, query: value});
    S.entries = sortEntries(res.entries || []);
    S.title = 'بحث';
    S.sub = `${AR(res.total || 0)} نتيجة لـ «${value}»`;
    S.sel.clear();
    renderBody();
  } catch (err) { toast('البحث وقع: ' + err.message); }
}

/* ---------- keyboard ---------- */
function wireKeys() {
  document.addEventListener('keydown', (ev) => {
    if (S.viewer) return viewerKey(ev);
    if (ev.target && ev.target.tagName === 'INPUT') return;
    const mod = ev.ctrlKey || ev.metaKey;
    if (ev.key === 'Escape') { closeMenus(); $('sheet').classList.remove('show'); S.sel.clear(); paintSelection(); return; }
    if (ev.key === 'Enter' && ev.altKey) { ev.preventDefault(); showProps(primary()); return; }
    if (ev.key === 'Enter') { const p = primary(); if (p) { ev.preventDefault(); openEntry(p); } return; }
    if (ev.key === 'F2') { ev.preventDefault(); startRename(primary()); return; }
    if (ev.key === 'Delete') { ev.preventDefault(); trashSelection(); return; }
    if (ev.key === 'Backspace') { ev.preventDefault(); go(parentOf(S.path)); return; }
    if (mod && ev.key.toLowerCase() === 'a') { ev.preventDefault(); selectAll(); return; }
    if (mod && ev.key.toLowerCase() === 'c') { ev.preventDefault(); setClip(true); return; }
    if (mod && ev.key.toLowerCase() === 'x') { ev.preventDefault(); setClip(false); return; }
    if (mod && ev.key.toLowerCase() === 'v') { ev.preventDefault(); paste(); return; }
    if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft' || ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
      if (!S.entries.length) return;
      ev.preventDefault();
      const step = S.view === 'grid' ? (ev.key === 'ArrowRight' ? -1 : ev.key === 'ArrowLeft' ? 1 : ev.key === 'ArrowDown' ? 4 : -4)
        : (ev.key === 'ArrowDown' ? 1 : ev.key === 'ArrowUp' ? -1 : 0);
      let i = S.entries.findIndex((e) => S.sel.has(e.path));
      if (i < 0) i = 0; else i = Math.max(0, Math.min(S.entries.length - 1, i + step));
      S.anchor = i;
      select(S.entries[i].path, 'single');
      const node = document.querySelector(`[data-i="${i}"]`);
      if (node) node.scrollIntoView({block: 'nearest'});
    }
  });
}

/* ---------- chrome ---------- */
function wireChrome() {
  wireSearch();
  wireKeys();
  $('btn-close').onclick = () => call('app.close').catch(() => window.close());
  $('btn-find').onclick = () => $('q').focus();
  document.addEventListener('click', (ev) => {
    if (!ev.target.closest('.menu')) closeMenus();
  });
  document.addEventListener('contextmenu', (ev) => {
    if (!ev.target.closest('.tile, .lrow')) { ev.preventDefault(); }
  });
  $('body').addEventListener('mousedown', (ev) => {
    if (ev.target === $('body') || ev.target.classList.contains('grid') || ev.target.classList.contains('body')) {
      S.sel.clear(); paintSelection();
    }
  });
}
let toastTimer = 0;
function toast(text) {
  const t = $('toast');
  t.textContent = text;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2400);
}

/* ---------- image viewer ---------- */
const V = {entry: null, img: null, fit: 1, scale: 1, tx: 0, ty: 0, w: 0, h: 0, drag: null, hud: 0};

async function openViewer(entry) {
  let data;
  try { data = await call('fs.image', {path: entry.path}); }
  catch (err) { toast('مش قادر أفتح الصورة: ' + err.message); return; }
  S.viewer = entry;
  V.entry = entry;
  V.scale = 1; V.tx = 0; V.ty = 0;
  const folder = S.title;
  const index = S.entries.filter((e) => isImage(e)).findIndex((e) => e.path === entry.path);
  const count = S.entries.filter((e) => isImage(e)).length;
  const v = $('viewer');
  v.innerHTML = `<div class="main full">
    <div class="title">${esc(folder)}</div>
    <div class="sub">${AR(index + 1)} من ${AR(count)}</div>
    <div class="path">${(S.crumbs || []).map((c, i, all) =>
      (i ? `<span class="psep">${svg('chevron', 13, 2)}</span>` : '')
      + `<span class="crumb${i === all.length - 1 ? ' last' : ''}">${esc(c.name)}</span>`).join('')}
      <div class="grow"></div>
      <div class="pbtn" id="v-out" title="تصغير">${svg('minus', 17, 2)}</div>
      <div class="pbtn" id="v-in" title="تكبير">${svg('plus', 17, 2)}</div>
      <div class="pbtn" id="v-full" title="ملء الشاشة">${svg('expand', 17, 1.8)}</div>
      <div class="vsep"></div>
      <div class="pbtn" id="v-close" title="إغلاق">${svg('close', 16, 1.9)}</div>
    </div>
    <div class="shot" id="v-shot">
      <div class="vshot" id="v-box"><img id="v-img" src="${data.src}" alt=""></div>
      <div class="hud" id="v-hud"><span>${esc(entry.name)}</span><span class="dot"></span>
        <span>${esc(entry.sizeLabel || '')}</span><span class="dot"></span>
        <span class="z" id="v-z">١٠٠٪</span></div>
    </div></div>`;
  v.classList.add('show');
  $('win').classList.add('viewing');
  const img = $('v-img');
  V.img = img;
  const ready = () => {
    V.w = img.naturalWidth || data.width || 1;
    V.h = img.naturalHeight || data.height || 1;
    layoutFit();
  };
  if (img.complete && img.naturalWidth) ready(); else img.onload = ready;
  $('v-close').onclick = closeViewer;
  $('v-in').onclick = () => zoomBy(1.25, null);
  $('v-out').onclick = () => zoomBy(0.8, null);
  $('v-full').onclick = () => call('app.fullscreen').catch(() => {});
  const shot = $('v-shot');
  shot.addEventListener('wheel', (ev) => {
    if (!ev.ctrlKey) return;
    ev.preventDefault();
    zoomBy(ev.deltaY < 0 ? 1.12 : 1 / 1.12, localPoint(ev, shot));
  }, {passive: false});
  shot.addEventListener('mousedown', (ev) => {
    if (V.scale <= 1.001) return;
    ev.preventDefault();
    V.drag = {x: ev.clientX, y: ev.clientY, tx: V.tx, ty: V.ty};
    v.classList.add('grabbing');
  });
  shot.addEventListener('dblclick', (ev) => {
    const p = localPoint(ev, shot);
    if (V.scale > 1.001) { resetFit(); return; }
    zoomTo(2.5, p);
  });
  v.addEventListener('mousemove', (ev) => {
    if (V.drag) {
      V.tx = V.drag.tx + (ev.clientX - V.drag.x);
      V.ty = V.drag.ty + (ev.clientY - V.drag.y);
      paintImage();
    }
    showHud();
  });
  window.addEventListener('mouseup', onUp);
  v.addEventListener('mousemove', showHud);
  showHud();
}

function onUp() {
  if (!V.drag) return;
  V.drag = null;
  $('viewer').classList.remove('grabbing');
}

function localPoint(ev, box) {
  const r = box.getBoundingClientRect();
  return {x: ev.clientX - r.left, y: ev.clientY - r.top};
}
function boxSize() {
  const shot = $('v-shot');
  return shot ? {w: shot.clientWidth, h: shot.clientHeight} : {w: 1008, h: 460};
}
function layoutFit() {
  const box = boxSize();
  V.fit = Math.min(box.w / V.w, box.h / V.h);
  resetFit();
}
function resetFit() {
  const box = boxSize();
  V.scale = 1;
  V.tx = (box.w - V.w * V.fit) / 2;
  V.ty = (box.h - V.h * V.fit) / 2;
  paintImage();
}
function zoomTo(scale, point) {
  const box = boxSize();
  const next = Math.max(0.25, Math.min(4, scale));
  const ratio = next / V.scale;
  const p = point || {x: box.w / 2, y: box.h / 2};
  V.tx = p.x - (p.x - V.tx) * ratio;
  V.ty = p.y - (p.y - V.ty) * ratio;
  V.scale = next;
  clampPan();
  paintImage();
}
function zoomBy(factor, point) { zoomTo(V.scale * factor, point); }
function clampPan() {
  const box = boxSize();
  const w = V.w * V.fit * V.scale, h = V.h * V.fit * V.scale;
  V.tx = w <= box.w ? (box.w - w) / 2 : Math.min(0, Math.max(box.w - w, V.tx));
  V.ty = h <= box.h ? (box.h - h) / 2 : Math.min(0, Math.max(box.h - h, V.ty));
}
function paintImage() {
  if (!V.img) return;
  const s = V.fit * V.scale;
  V.img.style.transform = `translate(${V.tx}px, ${V.ty}px) scale(${s})`;
  V.img.style.width = V.w + 'px';
  V.img.style.height = V.h + 'px';
  const z = $('v-z');
  if (z) z.textContent = AR(Math.round(V.scale * 100)) + '٪';
  const v = $('viewer');
  if (v) v.classList.toggle('grab', V.scale > 1.001);
}
function showHud() {
  const hud = $('v-hud');
  if (!hud) return;
  hud.style.opacity = '1';
  clearTimeout(V.hud);
  V.hud = setTimeout(() => { if (hud) hud.style.opacity = '0'; }, 2000);
}
function closeViewer() {
  const v = $('viewer');
  if (!v) return;
  v.classList.remove('show');
  v.innerHTML = '';
  S.viewer = null;
  V.img = null;
  $('win').classList.remove('viewing');
  if (V.entry) { S.sel.clear(); S.sel.add(V.entry.path); paintSelection(); }
  window.removeEventListener('mouseup', onUp);
}
function viewerKey(ev) {
  const k = ev.key;
  if (k === 'Escape') { ev.preventDefault(); closeViewer(); return; }
  if (k === '+' || k === '=') { ev.preventDefault(); zoomBy(1.25, null); return; }
  if (k === '-') { ev.preventDefault(); zoomBy(0.8, null); return; }
  if (k === '0') { ev.preventDefault(); resetFit(); return; }
}

/* ---------- demo hook for the offline page ---------- */
function demoCall(cmd, args) {
  if (window.ATHER_DEMO) return window.ATHER_DEMO(cmd, args);
  return Promise.reject(new Error('no backend'));
}

/* ---------- frame hooks: the same window, posed for a still ---------- */
async function frameHooks() {
  const pick = () => S.entries.find((e) => e.name === FLAGS.select) || S.entries[4] || S.entries[0];
  if (FLAGS.menu) {
    const entry = pick();
    select(entry.path, 'single');
    openCtx({clientX: 678, clientY: 292, currentTarget: {getBoundingClientRect: () => ({left: 684, top: 292})}}, entry);
    const menu = $('ctx');
    menu.style.left = '322px';
    menu.style.top = '292px';
    const first = menu.querySelector('.mi');
    if (first) first.classList.add('hov');
  }
  if (FLAGS.viewer) {
    const image = S.entries.find((e) => isImage(e));
    if (image) await openViewer(image);
  }
}

boot().then(frameHooks);
})();
