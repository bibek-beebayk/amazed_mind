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

  // Wide tables: scroll inside a wrapper and show a hint while there is more to see
  document.querySelectorAll('.prose table').forEach(function (table) {
    var wrap = document.createElement('div'), hint = document.createElement('p');
    wrap.className = 'table-wrap';
    hint.className = 'table-hint';
    hint.textContent = 'Swipe to see more \u2192';
    table.parentNode.insertBefore(wrap, table);
    wrap.appendChild(table);
    wrap.parentNode.insertBefore(hint, wrap);
    var check = function () {
      var wide = wrap.scrollWidth > wrap.clientWidth + 1;
      hint.hidden = !wide;
      if (wide) { wrap.tabIndex = 0; wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', 'Table, scrolls sideways'); }
      else { wrap.removeAttribute('tabindex'); wrap.removeAttribute('role'); wrap.removeAttribute('aria-label'); }
    };
    window.addEventListener('resize', check);
    if (document.fonts) { document.fonts.ready.then(check); }
    check();
  });

  // Reading progress bar and "back to contents" button
  var bar = document.getElementById('read-progress');
  var article = document.querySelector('.layout-main');
  var toc = document.getElementById('toc-mobile');
  var back = document.getElementById('to-contents');
  if (bar && article) {
    var onScroll = function () {
      var r = article.getBoundingClientRect();
      var total = r.height - window.innerHeight;
      var done = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 1;
      bar.style.transform = 'scaleX(' + done + ')';
      if (back && toc) { back.hidden = toc.getBoundingClientRect().bottom > 0 || r.bottom < window.innerHeight / 2; }
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    onScroll();
  }
  if (back && toc) { back.addEventListener('click', function () { toc.open = true; }); }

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
