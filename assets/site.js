// Selah website behaviour. Every page works without this file; it only adds the
// theme switch, scroll reveals and the small interactive app fragments.
(function () {
  'use strict';
  var root = document.documentElement;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  function each(selector, fn) {
    Array.prototype.forEach.call(document.querySelectorAll(selector), fn);
  }

  // Theme: follows the OS until the visitor picks one.
  function currentTheme() {
    return root.getAttribute('data-theme') ||
      (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  }
  each('[data-theme-toggle]', function (button) {
    button.addEventListener('click', function () {
      var next = currentTheme() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('selah-theme', next); } catch (e) { /* private mode */ }
    });
  });

  // Hairline under the header once the page has scrolled.
  var header = document.querySelector('.site-header');
  if (header) {
    var stuck = function () { header.classList.toggle('is-stuck', window.scrollY > 4); };
    stuck();
    window.addEventListener('scroll', stuck, { passive: true });
  }

  // Close the language menu on outside click or Escape.
  each('details.lang', function (menu) {
    document.addEventListener('click', function (event) {
      if (menu.open && !menu.contains(event.target)) menu.open = false;
    });
    menu.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') { menu.open = false; menu.querySelector('summary').focus(); }
    });
  });

  // Put the visitor's own store first.
  var ua = navigator.userAgent || '';
  if (/Android/i.test(ua)) {
    each('.stores', function (row) {
      var play = row.querySelector('[data-store="play"]');
      if (play) row.insertBefore(play, row.firstChild);
    });
  }

  // Scroll reveal.
  if ('IntersectionObserver' in window && !reduce) {
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add('in'); seen.unobserve(entry.target); }
      });
    }, { rootMargin: '0px 0px -12% 0px', threshold: 0.08 });
    each('.reveal', function (el) { seen.observe(el); });
  } else {
    each('.reveal', function (el) { el.classList.add('in'); });
  }

  // Worship timer in the hero screen counts up like the app's.
  each('[data-timer]', function (el) {
    var seconds = parseInt(el.getAttribute('data-timer'), 10) || 0;
    if (reduce) return;
    setInterval(function () {
      seconds += 1;
      var m = Math.floor(seconds / 60), s = seconds % 60;
      el.textContent = (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
    }, 1000);
  });

  // The note in the hero screen writes itself once.
  each('[data-typed]', function (el) {
    var text = el.getAttribute('data-typed');
    var out = el.querySelector('.typed-text');
    if (!out || reduce) return;
    out.textContent = '';
    var i = 0;
    setTimeout(function step() {
      i += 1;
      out.textContent = text.slice(0, i);
      if (i < text.length) setTimeout(step, 46 + Math.random() * 70);
    }, 1100);
  });

  // Action-item checks.
  each('.check[role="checkbox"]', function (button) {
    button.addEventListener('click', function () {
      button.setAttribute('aria-checked', button.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
    });
  });

  // Bible pane: tap verses to quote them.
  each('[data-bible]', function (pane) {
    var counter = pane.querySelector('[data-count]');
    function update() {
      if (counter) counter.textContent = pane.querySelectorAll('.verse[aria-pressed="true"]').length;
    }
    Array.prototype.forEach.call(pane.querySelectorAll('.verse'), function (verse) {
      verse.addEventListener('click', function () {
        verse.setAttribute('aria-pressed', verse.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
        update();
      });
    });
  });

  // Document pages: mark the section in view in the side list.
  var links = document.querySelectorAll('.doc-nav a');
  if (links.length && 'IntersectionObserver' in window) {
    var byId = {};
    Array.prototype.forEach.call(links, function (a) { byId[decodeURIComponent(a.hash.slice(1))] = a; });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        Array.prototype.forEach.call(links, function (a) { a.classList.remove('is-active'); });
        var link = byId[entry.target.id];
        if (link) link.classList.add('is-active');
      });
    }, { rootMargin: '-96px 0px -70% 0px' });
    each('.doc h2[id]', function (h) { spy.observe(h); });
  }
})();
