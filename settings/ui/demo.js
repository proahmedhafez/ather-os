/* The mockup's own values, used only when the page is opened with ?demo.
   Every screenshot that is compared with the approved frames is taken with
   this file loaded, so the comparison is about the drawing and not about
   which wifi network the machine happens to see. */
window.ATHER_DEMO_DATA = {
  net: {
    wifi: true,
    manager: true,
    active: {ssid: 'نايل فايبر', signal: 86, secure: true, band: '٥ غيغاهرتز', rate: '864', active: true},
    networks: [
      {ssid: 'نايل فايبر', signal: 86, secure: true, band: '٥ غيغاهرتز', active: true},
      {ssid: 'فودافون البيت', signal: 62, secure: true, band: '', active: false},
      {ssid: 'أورنج فايبر', signal: 55, secure: true, band: '', active: false},
      {ssid: 'راوتر الدور التاني', signal: 31, secure: true, band: '', active: false},
      {ssid: 'مقهى النيل', signal: 48, secure: false, band: '', active: false}
    ],
    wired: [{device: 'enp0s3', state: 'unavailable', connected: false, connection: ''}],
    wiredConnected: false
  },
  appearance: {
    mode: 'dark', scale: 100, knobPct: 52, wallpaperIndex: 0,
    wallpapers: ['assets/bg.png', 'assets/bg2.png', 'assets/bg3.png'],
    autohide: true, hold: 15, hideDelay: 5, iconBoost: true
  }
};
