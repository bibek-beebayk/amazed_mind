/* Amazed Mind analytics: cookie-free, first-party. Sends page views, reading time, scroll depth and outbound clicks. */
(function () {
  if (navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl) return;
  if (document.body && document.body.getAttribute('data-a') === '0') return;
  var path = location.pathname;
  if (/^\/(admin|analytics)/.test(path)) return;

  var URL_ = '/a/e/';
  function send(d) {
    d.path = path;
    var s = JSON.stringify(d);
    try { if (navigator.sendBeacon && navigator.sendBeacon(URL_, new Blob([s], { type: 'application/json' }))) return; } catch (e) {}
    try { fetch(URL_, { method: 'POST', body: s, headers: { 'Content-Type': 'application/json' }, keepalive: true }); } catch (e) {}
  }

  var chars = 'abcdefghijklmnopqrstuvwxyz0123456789', pid = '';
  for (var i = 0; i < 12; i++) pid += chars.charAt(Math.floor(Math.random() * chars.length));

  var ref = '';
  try { if (document.referrer) { var r = new URL(document.referrer); if (r.host !== location.host) ref = r.host; } } catch (e) {}
  var utm = '';
  try { utm = new URLSearchParams(location.search).get('utm_source') || ''; } catch (e) {}
  send({ k: 'view', pid: pid, ref: ref, utm: utm });

  // Active reading time (only while the tab is visible) and furthest scroll point
  var active = 0, since = document.hidden ? 0 : Date.now(), maxScroll = 0, lastSent = '';
  var prose = document.querySelector('.prose');
  function depth() {
    var top = 0, h = document.documentElement.scrollHeight;
    if (prose) { top = prose.getBoundingClientRect().top + window.scrollY; h = prose.offsetHeight; }
    var seen = window.scrollY + window.innerHeight - top;
    return Math.max(0, Math.min(100, Math.round(seen / Math.max(h, 1) * 100)));
  }
  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () { maxScroll = Math.max(maxScroll, depth()); ticking = false; });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  maxScroll = depth();

  function pause() { if (since) { active += Date.now() - since; since = 0; } }
  function flush() {
    pause();
    var sec = Math.round(active / 1000), key = sec + ':' + maxScroll;
    if (sec < 1 || key === lastSent) return;
    lastSent = key;
    send({ k: 'engage', pid: pid, sec: sec, scroll: maxScroll });
  }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) flush(); else if (!since) since = Date.now();
  });
  window.addEventListener('pagehide', flush);

  // Quiz started / finished (raised by main.js)
  document.addEventListener('am:quiz', function (e) {
    send({ k: e.detail.k, score: e.detail.score, total: e.detail.total, question: e.detail.question });
  });

  // Outbound clicks: social profiles, YouTube videos, share buttons
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a) return;
    var u;
    try { u = new URL(a.href, location.href); } catch (err) { return; }
    if (u.host === location.host || !/^https?:$/.test(u.protocol)) return;
    var host = u.host.replace(/^www\./, ''), seg = u.pathname.split('/')[1] || '', label = host + (seg ? '/' + seg : '');
    if (/youtube\.com$/.test(host) && seg === 'watch') label = 'youtube.com/watch?v=' + (u.searchParams.get('v') || '');
    send({ k: 'click', label: label.slice(0, 150) });
  }, true);
})();
