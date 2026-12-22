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

  // Videos play in a pop-up player on the site. Without JS, or with Ctrl/Cmd-click, the link still opens YouTube.
  var player = null;
  function openPlayer(link) {
    if (!player) {
      player = document.createElement('dialog');
      player.className = 'player';
      player.innerHTML = '<div class="player-bar"><a target="_blank" rel="noopener">Watch on YouTube</a><button type="button" class="player-close" aria-label="Close video">\u2715</button></div><div class="player-frame"></div>';
      document.body.appendChild(player);
      player.querySelector('button').addEventListener('click', function () { player.close(); });
      player.addEventListener('click', function (e) { if (e.target === player) player.close(); });  // click outside
      player.addEventListener('close', function () { player.querySelector('.player-frame').textContent = ''; });  // stops playback
    }
    var title = link.getAttribute('data-title') || (link.querySelector('h3') || {}).textContent || 'Video';
    var frame = document.createElement('iframe');
    frame.title = title;
    frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    frame.allowFullscreen = true;
    // The site sends no referrer to other hosts by default, and YouTube refuses to play without one.
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    frame.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(link.getAttribute('data-video')) + '?autoplay=1&rel=0&playsinline=1';
    player.classList.toggle('short', link.hasAttribute('data-short'));
    player.setAttribute('aria-label', title);
    player.querySelector('a').href = link.href;
    player.querySelector('.player-frame').appendChild(frame);
    player.showModal();
  }
  document.addEventListener('click', function (e) {
    var link = e.target.closest && e.target.closest('a[data-video]');
    if (!link || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || !window.HTMLDialogElement) return;
    e.preventDefault();
    openPlayer(link);
  });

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
      if (back && toc) { back.hidden = toc.getBoundingClientRect().bottom > 0 || r.bottom < window.innerHeight / 2 ||
        (!!quiz && quiz.getBoundingClientRect().top < window.innerHeight && quiz.getBoundingClientRect().bottom > 0); }
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    onScroll();
  }
  if (back && toc) { back.addEventListener('click', function () { toc.open = true; }); }

  // Question of the day. The answer and streak stay in this browser; the day number comes from the server.
  var daily = document.getElementById('daily');
  if (daily) {
    var KEY = 'am-daily', day = Number(daily.dataset.day), qid = daily.dataset.question;
    var choices = daily.querySelectorAll('.quiz-option');
    var saved = {};
    try { saved = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
    var streakEl = daily.querySelector('.daily-streak');
    var showStreak = function () {
      if (saved.streak && day - saved.day <= 1) {
        streakEl.textContent = saved.streak + '-day streak';
        streakEl.hidden = false;
      }
    };
    var reveal = function (pick) {
      var correct = daily.dataset.correct, note = daily.querySelector('.quiz-feedback');
      choices.forEach(function (o) {
        o.setAttribute('aria-disabled', 'true');
        if (o.dataset.option === correct) { o.classList.add('right'); o.querySelector('.quiz-mark').textContent = '\u2713 Correct'; }
        else if (o.dataset.option === pick) { o.classList.add('wrong'); o.querySelector('.quiz-mark').textContent = '\u2717 Your pick'; }
      });
      note.textContent = (pick === correct ? 'Correct! ' : 'Not quite. ') + note.dataset.explanation + ' Come back tomorrow for a new one.';
      daily.querySelector('.daily-story').hidden = false;
    };
    var done = saved.day === day;
    choices.forEach(function (option) {
      option.addEventListener('click', function () {
        if (done) return;
        done = true;
        var pick = option.dataset.option;
        saved = { day: day, question: qid, pick: pick, streak: saved.day === day - 1 ? saved.streak + 1 : 1 };
        try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) {}
        reveal(pick);
        showStreak();
        document.dispatchEvent(new CustomEvent('am:quiz', {
          detail: { k: 'daily', question: qid, score: pick === daily.dataset.correct ? 1 : 0 }
        }));
      });
    });
    if (done && saved.question === qid) reveal(saved.pick);
    showStreak();
    daily.hidden = false;
  }

  // End-of-article quiz
  var quiz = document.getElementById('quiz');
  if (quiz) {
    var questions = quiz.querySelectorAll('.quiz-q');
    var result = quiz.querySelector('.quiz-result');
    var share = quiz.querySelector('[data-quiz-share]');
    var answered = 0, score = 0, started = false, finished = false;
    var track = function (kind) {
      document.dispatchEvent(new CustomEvent('am:quiz', { detail: { k: kind, score: score, total: questions.length } }));
    };
    questions.forEach(function (q) {
      var options = q.querySelectorAll('.quiz-option');
      var feedback = q.querySelector('.quiz-feedback');
      options.forEach(function (option) {
        option.addEventListener('click', function () {
          if (q.classList.contains('done')) return;
          q.classList.add('done');
          var right = option.dataset.option === q.dataset.correct;
          options.forEach(function (o) {
            var isAnswer = o.dataset.option === q.dataset.correct;
            o.setAttribute('aria-disabled', 'true');
            if (isAnswer) { o.classList.add('right'); o.querySelector('.quiz-mark').textContent = '\u2713 Correct'; }
            else if (o === option) { o.classList.add('wrong'); o.querySelector('.quiz-mark').textContent = '\u2717 Your pick'; }
          });
          feedback.textContent = (right ? 'Correct! ' : 'Not quite. ') + feedback.dataset.explanation;
          if (!started) { started = true; track('quizstart'); }
          answered++;
          if (right) score++;
          if (answered === questions.length) {
            quiz.querySelector('.quiz-score').textContent = 'You scored ' + score + ' out of ' + questions.length;
            result.hidden = false;
            if (!finished) { finished = true; track('quizdone'); }
          }
        });
      });
    });
    quiz.querySelector('[data-quiz-retry]').addEventListener('click', function () {
      answered = 0; score = 0; result.hidden = true;
      questions.forEach(function (q) {
        q.classList.remove('done');
        q.querySelector('.quiz-feedback').textContent = '';
        q.querySelectorAll('.quiz-option').forEach(function (o) {
          o.classList.remove('right', 'wrong'); o.removeAttribute('aria-disabled');
          o.querySelector('.quiz-mark').textContent = '';
        });
      });
      questions[0].querySelector('.quiz-option').focus();
    });
    share.addEventListener('click', function () {
      var text = 'I scored ' + score + '/' + questions.length + ' on the "' + quiz.dataset.title + '" quiz. Can you beat it?';
      if (navigator.share) { navigator.share({ text: text, url: quiz.dataset.url }).catch(function () {}); }
      else if (navigator.clipboard) {
        navigator.clipboard.writeText(text + ' ' + quiz.dataset.url).then(function () {
          share.textContent = 'Copied!';
          setTimeout(function () { share.textContent = 'Share score'; }, 1500);
        });
      }
    });
    quiz.hidden = false;
  }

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
