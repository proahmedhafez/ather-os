/* Offline dataset: the exact folder the approved mockup draws. It is only used
   when the page is opened in a plain browser (no bridge), so the design can be
   checked without the app running. */
(() => {
  const D = (name, kind, meta, extra) => ({name, kind, meta, dir: kind === 'dir', ...extra});
  const entries = [
    D('تصميم الواجهة', 'dir', '٨ عناصر'),
    D('خط أثر', 'dir', '٤ عناصر'),
    D('لقطات الشاشة', 'dir', '٢٤ عنصر'),
    D('خلفيات', 'dir', '٦ عناصر'),
    D('تقرير الشبكة.pdf', 'pdf', '٢٫٤ ميجابايت', {sizeLabel: '٢٫٤ ميجابايت', typeLabel: 'مستند PDF', dateLabel: '٢٥ ديسمبر ٢٠٢٦'}),
    D('الأيقونات.svg', 'svg', '١٨٤ كيلوبايت', {sizeLabel: '١٨٤ كيلوبايت', typeLabel: 'رسم متجه', dateLabel: '٢٣ ديسمبر ٢٠٢٦'}),
    D('عرض أثر.pptx', 'ppt', '٦٫١ ميجابايت', {sizeLabel: '٦٫١ ميجابايت', typeLabel: 'عرض تقديمي', dateLabel: '٢٢ ديسمبر ٢٠٢٦'}),
    D('ملاحظات الاجتماع.txt', 'txt', '٤ كيلوبايت', {sizeLabel: '٤ كيلوبايت', typeLabel: 'نص', dateLabel: '٢١ ديسمبر ٢٠٢٦'}),
    D('أرشيف الثيم.zip', 'zip', '١٢٫٨ ميجابايت', {sizeLabel: '١٢٫٨ ميجابايت', typeLabel: 'أرشيف مضغوط', dateLabel: '١٩ ديسمبر ٢٠٢٦'}),
    D('سجل التغييرات.md', 'md', '٩ كيلوبايت', {sizeLabel: '٩ كيلوبايت', typeLabel: 'ملف Markdown', dateLabel: '٢٦ ديسمبر ٢٠٢٦'}),
    D('نموذج الألوان.png', 'image', '٨٤٠ كيلوبايت', {sizeLabel: '٨٤٠ كيلوبايت', typeLabel: 'صورة', dateLabel: '٢٥ ديسمبر ٢٠٢٦'}),
    D('الترخيص.txt', 'txt', '٢ كيلوبايت', {sizeLabel: '٢ كيلوبايت', typeLabel: 'نص', dateLabel: '١٢ ديسمبر ٢٠٢٦'})
  ].map((e, i) => ({...e, _order: i, path: '/root/Documents/مشروع أثر/' + e.name}));

  const places = [
    {key: 'home', label: 'المنزل', path: '/root', icon: 'i-home', active: true},
    {key: 'downloads', label: 'التنزيلات', path: '/root/Downloads', icon: 'i-download'},
    {key: 'documents', label: 'المستندات', path: '/root/Documents', icon: 'i-doc'},
    {key: 'pictures', label: 'الصور', path: '/root/Pictures', icon: 'i-image'},
    {key: 'trash', label: 'سلة المهملات', path: '/root/.local/share/Trash/files', icon: 'i-trash', after: true},
    {key: 'network', label: 'مواقع الشبكة', path: '', icon: 'i-network', after: true}
  ];
  const crumbs = [{name: 'المنزل', path: '/root'}, {name: 'المستندات', path: '/root/Documents'},
    {name: 'مشروع أثر', path: '/root/Documents/مشروع أثر'}];
  const svgImage = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000">'
    + '<rect width="1600" height="1000" fill="#17181B"/>'
    + ['#0B0B0D', '#171719', '#212224', '#3A3B3E', '#5E6064', '#9EA0A4', '#C9CACE', '#F5F6F8']
      .map((c, i) => `<rect x="${64 + i * 184}" y="120" width="152" height="240" rx="14" fill="${c}" stroke="#2A2B2E"/>`).join('')
    + '</svg>');

  window.ATHER_DEMO = (cmd, args) => {
    const ok = (data) => Promise.resolve(data);
    if (cmd === 'fs.places') return ok({places});
    if (cmd === 'fs.list' || cmd === 'fs.home') {
      return ok({path: '/root/Documents/مشروع أثر', label: 'مشروع أثر', crumbs, entries,
        total: 12, itemsLabel: '١٢ عنصر', bytesLabel: '٤٨٫٢ ميجابايت',
        space: {percent: 48, label: '١٢٣ جيجابايت من ٢٥٦'}});
    }
    if (cmd === 'fs.space') return ok({percent: 48, label: '١٢٣ جيجابايت من ٢٥٦'});
    if (cmd === 'fs.image') return ok({src: svgImage, width: 1600, height: 1000});
    if (cmd === 'fs.props') return ok({name: (args.path || '').split('/').pop(), path: args.path,
      dir: false, typeLabel: 'مستند PDF', mime: 'application/pdf', sizeLabel: '٢٫٤ ميجابايت',
      items: 0, dateLabel: '٢٦ ديسمبر ٢٠٢٦', mode: '644'});
    if (cmd === 'fs.search') return ok({entries: entries.filter((e) => e.name.includes(args.query || '')),
      total: 1});
    if (cmd === 'fs.clip') return ok({paths: args.paths || [], cut: !!args.cut});
    if (cmd === 'fs.paste') return ok({moved: [], failed: [], clipboard: {paths: [], cut: false}});
    if (cmd === 'fs.rename') return ok({ok: true, path: args.path});
    if (cmd === 'fs.trash') return ok({trashed: [], failed: []});
    if (cmd === 'fs.mkdir') return ok({ok: true, path: args.path + '/' + args.name});
    if (cmd === 'fs.open' || cmd === 'app.close' || cmd === 'app.fullscreen') return ok({ok: true});
    return ok({ok: true});
  };
})();
