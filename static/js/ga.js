/* Google Analytics 4. Loaded only when GA_MEASUREMENT_ID is set; skipped for Do Not Track / Global Privacy Control. */
(function () {
  if (navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl) return;
  if (document.body && document.body.getAttribute('data-a') === '0') return;
  var id = document.currentScript.getAttribute('data-ga');
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
  window.gtag('config', id);
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
  document.head.appendChild(s);
})();
