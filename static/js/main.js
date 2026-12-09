(function () {
  // Mobile menu
  var btn = document.getElementById('menu-btn');
  var nav = document.getElementById('main-nav');
  if (btn && nav) {
    btn.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('open')) { btn.click(); btn.focus(); }
    });
  }

  // Copy link buttons
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var url = b.getAttribute('data-copy');
      var done = function () { var t = b.textContent; b.textContent = 'Copied!'; setTimeout(function () { b.textContent = t; }, 1500); };
      if (navigator.clipboard) { navigator.clipboard.writeText(url).then(done); }
    });
  });

  // Birthday paradox widget: P(match) = 1 - prod((365 - i) / 365)
  var range = document.getElementById('bd-range');
  if (range) {
    var out = document.getElementById('bd-prob'), nEl = document.getElementById('bd-n');
    var update = function () {
      var n = Number(range.value), q = 1;
      for (var i = 0; i < n; i++) q *= (365 - i) / 365;
      out.textContent = ((1 - q) * 100).toFixed(1);
      nEl.textContent = n;
    };
    range.addEventListener('input', update);
    update();
  }
})();
