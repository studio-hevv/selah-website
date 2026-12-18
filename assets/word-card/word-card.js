/* Selah 2027 Word Card web page (SEL-1340).
 * Mark, reveal motion and ambient light follow selah repo docs/features/word-card.md
 * (F-word-card-mark, F-word-card-reveal-motion, F-word-card-ambient, F-word-card-save-share).
 * Privacy: the name and the received verse stay in this browser's localStorage, and the saved video (it shows the name)
 * in this browser's IndexedDB. Nothing about them is sent anywhere; analytics events carry only the page language, the
 * link source and how something was saved or shared. */
(function () {
  'use strict';
  var CFG = JSON.parse(document.getElementById('config').textContent);
  var T = CFG.copy;
  var YEAR = CFG.year;
  var STORE_KEY = 'selah.wordCard.' + YEAR;
  var $ = function (id) { return document.getElementById(id); };

  // ---------- environment ----------
  var ua = navigator.userAgent;
  var isIOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  var isAndroid = /Android/.test(ua);
  var isPhone = isIOS || isAndroid || /Mobi/.test(ua); // otherwise a computer: download, copy link, both stores
  var isMac = !isIOS && /Macintosh|Mac OS X/.test(ua); // Selah's Mac app comes from the same App Store listing
  var isInApp = /KAKAOTALK|Instagram|FBAN|FBAV|Line\/|NAVER\(inapp|DaumApps/i.test(ua);
  var reduceMQ = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  var REDUCE = !!(reduceMQ && reduceMQ.matches);

  // ---------- link source and store links ----------
  var params = new URLSearchParams(location.search);
  var src = params.get('src');
  if (!src || !/^[a-z0-9-]{1,30}$/i.test(src)) src = 'direct';
  src = src.toLowerCase();
  // Store campaign: wordcard-2027, and wordcard-2027-app-share for visitors who came from the app's share link.
  var campaign = 'wordcard-2027' + (src === 'wordcard-app-share' ? '-app-share' : '');
  var IOS_URL = 'https://apps.apple.com/app/apple-store/id6779875313?pt=128948450&ct=' + campaign + '&mt=8';
  var ANDROID_URL = 'https://play.google.com/store/apps/details?id=com.studio_hevv.selah&referrer=' +
    encodeURIComponent('utm_source=web&utm_medium=word_card&utm_campaign=' + campaign);
  var SHARE_URL = CFG.url + '?src=wordcard-web-share';

  // ---------- analytics (visit, receive, card view, save, share, video failure, store click only) ----------
  // Selah GA4 property 542037258, web stream "셀라 웹사이트" (stream 16540988137).
  // Parameters: page language, link source, platform. Never the name, the verse or its book/chapter/verse.
  var GA_ID = 'G-69YF2M1409';
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { dataLayer.push(arguments); };
  var platform = isIOS ? 'ios' : isAndroid ? 'android' : isMac ? 'mac' : 'other';
  if (GA_ID) {
    var s = document.createElement('script'); s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
    gtag('js', new Date());
    gtag('config', GA_ID, { allow_google_signals: false, allow_ad_personalization_signals: false, page_lang: CFG.lang, link_src: src, platform: platform });
  }
  function track(name, extra) {
    var p = { page_lang: CFG.lang, link_src: src, platform: platform };
    for (var k in extra) p[k] = extra[k];
    try { gtag('event', name, p); } catch (e) {}
  }

  // ---------- storage ----------
  function load() {
    try {
      var v = JSON.parse(localStorage.getItem(STORE_KEY) || 'null');
      if (v && v.b >= 1 && v.b <= 66 && v.c >= 1 && v.v >= 1) return v;
    } catch (e) {}
    return null;
  }
  function save(v) { try { localStorage.setItem(STORE_KEY, JSON.stringify(v)); } catch (e) {} }
  function storedName() { try { return (JSON.parse(localStorage.getItem(STORE_KEY) || 'null') || {}).name || ''; } catch (e) { return ''; } }

  // [다시 받기 (테스트)] exists only on local preview hosts. It is never rendered on selah.studio-hevv.com
  // (tests/test_site.py checks this pattern). It clears the received verse and keeps the name.
  var LOCAL_HOST = /^(?:localhost|127\.0\.0\.1|\[::1\]|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3})$/;
  var isLocalPreview = LOCAL_HOST.test(location.hostname);

  // ---------- maths shared by every drawing (F-word-card-mark) ----------
  var W = 360, H = 380, CX = 180, CY = 185;
  var PITCH = 6.2, RK = 0.36, BASE = 70, CROSS_H = 63.36, CROSS_V = 126.72, CORE = 24;
  var A1 = Math.atan2(14, 8), A = [0, A1, Math.PI - A1], V90 = Math.PI / 2;
  var clamp = function (x, a, b) { a = a === undefined ? 0 : a; b = b === undefined ? 1 : b; return Math.max(a, Math.min(b, x)); };
  var ease = function (t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  var easeOut = function (t) { return 1 - Math.pow(1 - t, 3); };
  var ph = function (t, a, b) { return clamp((t - a) / (b - a)); };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var back = function (x) { if (x <= 0) return 0; if (x >= 1) return 1; var c1 = 1.25, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
  var soft = function (x) { return 1 - Math.pow(1 - x, 1.5); };
  // arm progress that follows the counter (soft) and, the moment the counter stops, overshoots a little and settles
  var settle = function (t, a, z, dur) {
    var q = soft(ph(t, a, z));
    // owner 2026-12-17 "팔 살짝 탁 걸리는거 조금 더 티나게": bigger overshoot and a tiny second bounce
    if (t < z) return q * 0.94;
    var d = (t - z) / (dur || 0.42); if (d >= 1) return 1;
    return 0.94 + 0.06 * Math.min(1, d * 3) + 0.16 * Math.exp(-4.5 * d) * Math.sin(Math.PI * 2.2 * d);
  };
  var lenOf = function (k, n) { return 54 + 132 * (n > 1 ? (k - 1) / (n - 1) : 0.5); };

  var S = null; // current verse: {b, c, v, cs, vs, text, name}
  function fitK() {
    var L0 = lenOf(S.b, 66), D = Math.max(lenOf(S.c, S.cs), lenOf(S.v, S.vs)), R = 1.37;
    return Math.min(1, 165 / (R * L0), 165 / (R * Math.cos(A1) * D), 150 / (R * Math.sin(A1) * D));
  }
  function finalL() { var k = fitK(); return [lenOf(S.b, 66) * k, lenOf(S.c, S.cs) * k, lenOf(S.v, S.vs) * k]; }
  function reachOf(L) { return 1.37 * Math.max(L[1], L[2]) * Math.sin(A1); }

  // density at a point for arms with directions dirs, lengths L, upward shortening asym
  function density(dx, dy, L, dirs, asym) {
    var s = Math.exp(-Math.pow(Math.hypot(dx, dy) / CORE, 2));
    for (var i = 0; i < 3; i++) {
      if (L[i] <= 1) continue;
      var sa = dx * dirs[i][0] + dy * dirs[i][1];
      var len = sa < 0 ? L[i] * asym[i] : L[i];
      var pe = Math.abs(-dx * dirs[i][1] + dy * dirs[i][0]);
      var si = Math.exp(-Math.pow(Math.abs(sa) / len, 2) * 1.6) * Math.exp(-Math.pow(pe / 10, 2));
      if (si > s) s = si;
    }
    return s;
  }
  // owner 2026-12-16 "빛퍼짐 애니메이션이 살짝 느린거같기도": 62 -> 90 base units/s (draft A)
  var AMBIENT_SPEED = 90;
  function ambient(s, r, tt, j) {
    if (s <= 0.05) return s;
    var front = (tt * AMBIENT_SPEED) % 240;
    var rr = r + (j || 0) * 14;   // per-dot offset: the light dissolves through the dots instead of a hard circle
    var p = Math.exp(-Math.pow((rr - front) / 26, 2)) * (1 - front / 240);
    return Math.min(1, s * (1 + 0.55 * p) + 0.05 * p);
  }
  // fixed per-dot random so the cross fades in with stable staggering
  function hash(x, y) { var h = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return h - Math.floor(h); }

  // draw the halftone mark on ctx (already transformed to base units)
  function drawDots(ctx, w, h, cx, cy, L, dirs, asym, color, opts) {
    opts = opts || {};
    ctx.fillStyle = color;
    var rmax = PITCH * RK;
    for (var y = PITCH / 2; y < h; y += PITCH) {
      for (var x = PITCH / 2; x < w; x += PITCH) {
        var dx = x - cx, dy = y - cy;
        var s = density(dx, dy, L, dirs, asym);
        if (s < 0.05) continue;
        if (opts.fade !== undefined && opts.fade < 1) s *= clamp(opts.fade * 1.4 - hash(x, y) * 0.4);
        if (opts.tt !== undefined) s = ambient(s, Math.hypot(dx, dy), opts.tt, hash(x + 3.1, y + 7.7) - 0.5);
        if (s < 0.05) continue;
        var r = rmax * Math.pow(s, 0.75);
        if (r < 0.35) continue;
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      }
    }
  }
  var DIRS_FINAL = A.map(function (a) { return [Math.cos(a), Math.sin(a)]; });
  var DIRS_CROSS = [[1, 0], [0, 1], [0, 1]];
  var ASYM_CROSS = [1, 0.42, 0.42], ASYM_ONE = [1, 1, 1];
  var LCROSS = [CROSS_H, CROSS_V, CROSS_V];

  function ink() { return getComputedStyle(document.documentElement).getPropertyValue('--ink').trim() || '#1a1a1a'; }

  function setupCanvas(cv, cssW, cssH, w, h) {
    var dpr = Math.min(3, window.devicePixelRatio || 1);
    cv.width = Math.round(cssW * dpr); cv.height = Math.round(cssH * dpr);
    var ctx = cv.getContext('2d');
    ctx.setTransform(dpr * cssW / w, 0, 0, dpr * cssH / h, 0, 0);
    return ctx;
  }

  // ---------- data ----------
  var DATA = null;
  // A stored card can be a verse that has since left the list (DATA.retired): it still opens, but
  // receiving draws from DATA.verses only.
  // A row is [book, chapter, verse, chapters, verses, text]; a range of two or three verses has a 7th item, its
  // end verse (its text is the verses joined). A stored card without `e` is one verse: a card received before
  // its verse went into a range (Prov 3:5 -> 3:5-6) keeps opening as that one verse, from DATA.retired.
  function verseAt(b, c, v, e) {
    var lists = [DATA.verses, DATA.retired || []], end = e > v ? e : v;
    for (var l = 0; l < lists.length; l++) {
      for (var i = 0; i < lists[l].length; i++) {
        var r = lists[l][i];
        if (r[0] === b && r[1] === c && r[2] === v && (r[6] || r[2]) === end) return r;
      }
    }
    return null;
  }
  // "-6" after the first verse of a range, '' for one verse (the app's WordCardPassage.rangeSuffix).
  function rangeOf(st) { return st.e > st.v ? '-' + st.e : ''; }
  function refOf(st) { return DATA.books[st.b - 1] + ' ' + st.c + ':' + st.v + rangeOf(st); }
  function cardTitle(name) { return name ? T.card_title_name.replace('{name}', name) : T.card_title; }

  // ---------- views ----------
  var app = $('app'), stage = $('stage'), cv = $('cv');
  var ctx = null, raf = 0;
  var phase = 'intro'; // intro | reveal | done
  var introStart = 0, revealStart = 0;
  var SPEED = 0.65, T0 = 1.4, END = 6.4, SPLIT = 0.9, HOLD = 0.15;
  var END_EFF = END + SPLIT + HOLD;

  var stageSize = '';
  function sizeStage() {
    var r = stage.getBoundingClientRect();
    if (!r.width || !r.height) return false;
    var key = Math.round(r.width) + 'x' + Math.round(r.height) + '@' + (window.devicePixelRatio || 1);
    if (key === stageSize && ctx) return true;
    stageSize = key;
    ctx = setupCanvas(cv, r.width, r.height, W, H);
    return true;
  }
  // re-fit the canvas whenever the stage box changes (layout switch, scrollbar, fonts), not only on window resize
  function onStageResize() {
    if (!sizeStage()) return;
    if (S) { layoutReadout(); if (phase === 'done') readout(99, 99); }
    if (REDUCE) start();
  }
  if (window.ResizeObserver) new ResizeObserver(onStageResize).observe(stage);

  // Short windows (owner 2026-12-17 "문제있는 화면들 고치는 작업"): under 1024px the mark's box follows the window width
  // (Figma 944-5373). When the window is too short for the mark plus [말씀 받기] on the receive view, the box shrinks,
  // centred and keeping its proportions, just enough for the button to sit inside the first screen. Windows with room
  // keep the drawn layout. The result view keeps the size the mark had on the receive view (no jump when the reveal
  // starts); its buttons may sit below the first screen. Floor: 55% of the natural width (Galaxy Z Fold5 open, landscape, 829x542 in Chrome, needs about 57%).
  // The first screen's height is taken when the width is set (load, rotation), not later: an Android keyboard or a
  // sliding toolbar changes innerHeight without changing the first screen.
  var FIT_GAP = 12, FIT_MIN = 0.55, fitWidth = 0, fitHeight = 0;
  function fitStage() {
    var widthChanged = window.innerWidth !== fitWidth || !fitHeight;
    if (widthChanged) { fitWidth = window.innerWidth; fitHeight = window.innerHeight; }
    if (app.dataset.view !== 'receive' && !widthChanged) return;
    stage.style.width = ''; stage.style.marginLeft = ''; stage.style.marginRight = '';
    if (window.innerWidth >= 1024 || app.dataset.view !== 'receive') return;
    var btn = $('receive');
    var natural = stage.getBoundingClientRect().width;
    if (!natural) return;
    var w = natural;
    for (var i = 0; i < 2; i++) { // the second pass settles any reflow the first width caused
      var over = btn.getBoundingClientRect().bottom + window.scrollY + FIT_GAP - fitHeight;
      if (over <= 0.5) break;
      w = Math.max(natural * FIT_MIN, w - over * 360 / 380);
      stage.style.width = w.toFixed(1) + 'px'; stage.style.marginLeft = 'auto'; stage.style.marginRight = 'auto';
      if (w <= natural * FIT_MIN) break;
    }
  }
  // Mobile browsers fire resize when their toolbars slide away while scrolling; refit only when the width changes.
  function onWindowResize() {
    if (window.innerWidth !== fitWidth) fitStage(); // on the result view this goes back to the natural size
    onStageResize();
  }

  // timeline of the app's reveal (F-word-card-reveal-motion), t in base units
  function frame(t, tt) {
    var m = REVEAL_ON ? ease(ph(t, T0, T0 + SPLIT)) : 0;
    var t0 = t;
    if (t > T0) t = t < T0 + SPLIT ? T0 : t - SPLIT;
    if (t > 1.6) t = Math.max(1.6, t - HOLD);
    var L, dirs, asym;
    if (!REVEAL_ON) {
      L = LCROSS; dirs = DIRS_CROSS; asym = ASYM_CROSS;
    } else {
      // draft B (owner 2026-12-17 "책/장/절 바뀌는거랑 * 모양 바뀌는걸 … 알아채실까"): each arm grows on the same curve as
      // its counter and comes to rest with a small "톡" exactly when that counter stops — no highlight, timing only
      var pb = settle(t, 1.6, 2.6), pc = settle(t, 2.7, 3.5), pv = settle(t, 3.6, 4.4);
      L = [lerp(BASE, lenOf(S.b, 66), pb), lerp(BASE, lenOf(S.c, S.cs), pc), lerp(BASE, lenOf(S.v, S.vs), pv)];
      var kk = lerp(1, fitK(), ease(ph(t, 1.6, 4.4)));
      for (var i = 0; i < 3; i++) L[i] *= kk;
      var ang = [0, lerp(V90, A[1], m), lerp(V90, A[2], m)];
      dirs = ang.map(function (a) { return [Math.cos(a), Math.sin(a)]; });
      if (m < 1) { for (var j = 0; j < 3; j++) L[j] = lerp(LCROSS[j], L[j], m); asym = [1, lerp(0.42, 1, m), lerp(0.42, 1, m)]; }
      else asym = ASYM_ONE;
    }
    if (!ctx && !sizeStage()) return;
    ctx.clearRect(0, 0, W, H);
    var opts = {};
    if (t0 < T0 && !REVEAL_ON) opts.fade = t0 / T0;
    if (!REDUCE) opts.tt = tt;
    drawDots(ctx, W, H, CX, CY, L, dirs, asym, ink(), opts);
    if (REVEAL_ON) readout(t, t0);
  }
  var REVEAL_ON = false;

  // ---------- reference readout (roulette) ----------
  var rb = $('rb'), rc = $('rc'), rcol = $('rcol'), rv = $('rv'), re = $('re'), rm = $('rm'), readoutEl = $('readout');
  var RANGE_IN = 0.25; // app RevealTimeline.RANGE_IN
  function spin(target, total, p) {
    var base = Math.min(total, 12), travel = target - 1, wrap = false;
    if (travel < 12) { travel += base * Math.ceil((12 - travel) / base); wrap = true; }
    var raw = p * travel, step = Math.floor(raw), f = p >= 1 ? 0 : raw - step;
    return [wrap ? (step % base) + 1 : step + 1, f];
  }
  function layoutReadout() {
    var cw = readoutEl.clientWidth, gap = 8;
    rm.textContent = DATA.books[S.b - 1]; var wL = rm.offsetWidth;
    rm.textContent = S.c + ':' + S.v + rangeOf(S); var wR = rm.offsetWidth;
    rm.textContent = String(S.v); var wV = rm.offsetWidth;
    rm.textContent = String(S.c); var wCh = rm.offsetWidth;
    rm.textContent = ':'; var wCol = rm.offsetWidth;
    // centred on phones; left-aligned in the desktop two-column layout
    var left0 = getComputedStyle(readoutEl).textAlign === 'left' ? 0 : (cw - (wL + gap + wR)) / 2, ax = left0 + wL + gap / 2;
    // left-aligned: the spinning book name starts at the column edge (it settles before the numbers appear);
    // centred: it ends at the anchor so the finished reference is centred
    if (left0 === 0) { rb.style.left = '0px'; rb.style.right = 'auto'; }
    else { rb.style.left = 'auto'; rb.style.right = (cw - ax + gap / 2) + 'px'; }
    rc.style.left = (ax + gap / 2) + 'px';
    rcol.style.left = (ax + gap / 2 + wCh) + 'px';
    rv.style.left = (ax + gap / 2 + wCh + wCol) + 'px';
    re.style.left = (ax + gap / 2 + wCh + wCol + wV) + 'px';
  }
  function readout(t, t0) {
    var qb = soft(ph(t, 1.6, 2.6)), qc = soft(ph(t, 2.7, 3.5)), qv = soft(ph(t, 3.6, 4.4));
    var b = spin(S.b, 66, qb), c = spin(S.c, S.cs, qc), v = spin(S.v, S.vs, qv);
    var show = easeOut(ph(t0, T0, T0 + 0.6));
    rb.textContent = DATA.books[b[0] - 1]; rb.style.opacity = (show * (1 - 0.15 * b[1])).toFixed(3);
    rc.textContent = t >= 2.55 ? String(c[0]) : ''; rc.style.opacity = ((1 - 0.15 * c[1]) * easeOut(ph(t, 2.55, 2.8))).toFixed(3);
    rcol.textContent = t >= 3.45 ? ':' : ''; rcol.style.opacity = easeOut(ph(t, 3.45, 3.7)).toFixed(3);
    rv.textContent = t >= 3.45 ? String(v[0]) : ''; rv.style.opacity = ((1 - 0.15 * v[1]) * easeOut(ph(t, 3.45, 3.7))).toFixed(3);
    rb.classList.toggle('set', qb >= 1); rc.classList.toggle('set', qc >= 1);
    rv.classList.toggle('set', qv >= 1); rcol.classList.toggle('set', qv >= 1);
    // a range's end ("-6") does not spin: it comes in once the verse number is set (app RevealReference.rangeOpacity)
    re.textContent = t >= 4.4 ? rangeOf(S) : ''; re.style.opacity = easeOut(ph(t, 4.4, 4.4 + RANGE_IN)).toFixed(3);
    re.classList.add('set');
    var e = easeOut(ph(t, 5.0, 5.9));
    verseEl.style.opacity = e.toFixed(3);
    verseEl.style.transform = 'translateY(' + (10 * (1 - e)).toFixed(1) + 'px)';
  }


  // ---------- background field (desktop draft A) ----------
  // A faint halftone field fills the window around the mark; the same light runs out through it to the edges.
  var bgCv = null, bgCtx = null, bgKey = '';
  var wideMQ = window.matchMedia ? window.matchMedia('(min-width: 1024px)') : null;
  function wide() { return !!(wideMQ && wideMQ.matches); }
  function bgOn() { return true; }   // owner 2026-12-16: phones too ("모바일도 … 너무 빈 느낌")
  function drawField(tt) {
    if (!bgOn()) { if (bgCv) bgCv.style.display = 'none'; return; }
    if (!bgCv) { bgCv = document.createElement('canvas'); bgCv.id = 'bgfield'; bgCv.setAttribute('aria-hidden', 'true'); document.body.insertBefore(bgCv, document.body.firstChild); }
    bgCv.style.display = 'block';
    var vw = window.innerWidth, vh = window.innerHeight, dpr = Math.min(2, window.devicePixelRatio || 1);
    var key = vw + 'x' + vh + '@' + dpr;
    if (key !== bgKey) { bgKey = key; bgCv.width = Math.round(vw * dpr); bgCv.height = Math.round(vh * dpr); bgCtx = bgCv.getContext('2d'); bgCtx.setTransform(dpr, 0, 0, dpr, 0, 0); }
    var g = bgCtx; g.clearRect(0, 0, vw, vh);
    var sr = stage.getBoundingClientRect();
    var cx = sr.left + sr.width * CX / W, cy = sr.top + sr.height * CY / H;
    var far = Math.max(Math.hypot(cx, cy), Math.hypot(vw - cx, cy), Math.hypot(cx, vh - cy), Math.hypot(vw - cx, vh - cy));
    var R = Math.max(vw, vh) * 0.42;
    // the field sits on the mark's own dot grid (every 2nd point), so its dots line up with the mark's and never fall between them
    // the mark's zoom over its box (word-card.css): 1.32 two columns, 1.15 one column from 600px, none on phones
    var MARK_ZOOM = wide() ? 1.32 : window.innerWidth >= 600 ? 1.15 : 1, k = sr.width / W * MARK_ZOOM;
    var hole = k * W * (wide() ? 0.5 / 1.32 : 0.34 / 1.15);   // keep the mark itself clean (mark units 136.4 / 106.4)
    // phones: every 3rd grid point, sparser (owner 2026-12-16 "모바일에선 점이 좀 징그럽다 더 간격 띄워도")
    var P = PITCH * (wide() ? 2 : 3) * k, rmax = PITCH * k * (wide() ? 0.3 : 0.42);
    var ox = sr.left + sr.width / 2 + (PITCH / 2 - W / 2) * k, oy = sr.top + sr.height / 2 + (PITCH / 2 - H / 2) * k;
    var x0 = ox - Math.ceil(ox / P) * P, y0 = oy - Math.ceil(oy / P) * P;
    var period = far + 260;
    // one pulse: the field's light starts when the mark's light starts and reaches the edges within the same cycle
    // (owner 2026-12-16 "가운데 형상이 반짝일 때 배경 점들도 반짝이면")
    var phase01 = tt === undefined ? -1 : ((tt * AMBIENT_SPEED) % 240) / 240;
    // the field's light travels ~60% of the way to the far corner per pulse and fades out there, so it moves calmer
    var front = phase01 < 0 ? -1 : phase01 * far * 0.6;
    var textEl = document.querySelector('.intro:not([hidden]), .result:not([hidden])');
    var tr = textEl ? textEl.getBoundingClientRect() : null;
    var quietL = tr ? tr.left - 260 : vw, quietW = 520;   // long smooth fade, no visible edge
    // on a phone the text sits below the mark: fade the field out from just above the title downward
    // (the receive view's .intro is display:contents on phones, so measure the first text line itself)
    var firstText = document.querySelector('.intro:not([hidden]) .name-title, .result:not([hidden]) .readout');
    var ft = firstText ? firstText.getBoundingClientRect() : null;
    var quietT = (!wide() && ft && ft.height) ? ft.top - 60 : vh, quietH = 180;
    g.fillStyle = ink();
    for (var y = y0; y < vh; y += P) {
      for (var x = x0; x < vw; x += P) {
        var dx = x - cx, dy = y - cy, r = Math.hypot(dx, dy);
        var s = (wide() ? 0.07 : 0.09) * Math.exp(-Math.pow(r / R, 2));
        if (front >= 0) {
          // grain: each dot meets the light a little early or late, so the wave reads as a shimmer, not a ring
          var jr = r + (hash(x, y) - 0.5) * 90;
          var w = Math.exp(-Math.pow((jr - front) / 120, 2)) * Math.pow(Math.max(0, 1 - phase01), 1.5);
          // the light leans along the mark's arms (horizontal / diagonal), fainter between them
          var ax = Math.abs(dx) / (r || 1), ay = Math.abs(dy) / (r || 1);
          var lean = 0.45 + 0.55 * Math.max(Math.pow(ax, 6), Math.pow(Math.abs(0.5 * ax + 0.866 * ay), 6));
          s = s + 0.15 * w * lean * Math.exp(-Math.pow(r / (R * 1.8), 2));
        }
        if (r < hole) s *= Math.pow(r / hole, 4);
        if (wide() && x > quietL) { var q = Math.min(1, (x - quietL) / quietW); s *= 1 - q * q * (3 - 2 * q); }
        if (!wide() && y > quietT) { var qy = Math.min(1, (y - quietT) / quietH); s *= 1 - qy * qy * (3 - 2 * qy); }
        if (s < 0.04) continue;
        var rad = rmax * Math.pow(s, 0.75);
        if (rad < 0.3) continue;
        g.globalAlpha = Math.min(1, s * (wide() ? 3 : 5));
        g.beginPath(); g.arc(x, y, rad, 0, Math.PI * 2); g.fill();
      }
    }
    g.globalAlpha = 1;
  }

  // ---------- loop ----------
  function loop(now) {
    var tt = now / 1000, t;
    if (phase === 'intro') t = Math.min(T0, (now - introStart) / 1000 * SPEED);
    else if (phase === 'reveal') {
      t = Math.min(END_EFF, T0 + (now - revealStart) / 1000 * SPEED);
      if (t >= END_EFF - 0.05) finish();
    } else t = END_EFF;
    frame(t, tt);
    drawField(tt);
    raf = requestAnimationFrame(loop);
  }
  function start() {
    cancelAnimationFrame(raf);
    if (REDUCE) { frame(phase === 'intro' ? T0 : END_EFF, 0); drawField(undefined); return; }
    raf = requestAnimationFrame(loop);
  }

  // ---------- receive ----------
  var nameEl = $('name'), verseEl = $('verse'), resultEl = $('result'), introEl = $('intro');
  function cleanName(raw) { return (raw || '').replace(/[\u0000-\u001f\u007f<>]/g, '').replace(/\s+/g, ' ').trim(); }
  function sizeName() {
    var probe = document.createElement('span');
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;font:inherit;font-weight:500;letter-spacing:-.02em';
    probe.textContent = nameEl.value || nameEl.placeholder;
    nameEl.parentNode.appendChild(probe);
    nameEl.style.width = Math.max(probe.offsetWidth + 24, 72) + 'px';
    probe.remove();
  }

  function setVerse(st) {
    var row = verseAt(st.b, st.c, st.v, st.e);
    if (!row) return false;
    S = { b: row[0], c: row[1], v: row[2], e: row[6] || row[2], cs: row[3], vs: row[4], text: row[5], name: st.name || '' };
    return true;
  }

  var viewFrom = '';
  function showResult(animate) {
    REVEAL_ON = true;
    viewFrom = animate ? 'reveal' : 'reopen';
    introEl.hidden = true; resultEl.hidden = false;
    app.dataset.view = 'result';
    $('cardTitle').textContent = cardTitle(S.name);
    $('refText').textContent = refOf(S);
    verseEl.textContent = S.text;
    // the reference sits about 44 below the finished mark's lowest dot (F-word-card-reveal-motion)
    var scale = stage.getBoundingClientRect().width / W;
    var shift = clamp(CY + reachOf(finalL()) + 44 - H, -60, 0) * scale;
    readoutEl.style.setProperty('--readout-shift', shift.toFixed(1) + 'px');
    layoutReadout();
    if (animate && !REDUCE) {
      phase = 'reveal'; revealStart = performance.now();
      resultEl.classList.remove('done');
      resultEl.classList.add('revealing');
      placeBridge();
    } else {
      phase = 'done';
      finish();
    }
    start();
    preparePoster();
  }
  // Phone: the bridge line sits where [저장]·[공유] will appear, in the middle of that empty area.
  function placeBridge() {
    var br = $('bridge'); if (br && T.bridge_name) br.textContent = S && S.name ? T.bridge_name.replace('{name}', S.name) : T.bridge;
    var act = $('actions'); if (!act) return;
    resultEl.style.setProperty('--bridge-top', (act.offsetTop + act.offsetHeight / 2 - 10).toFixed(0) + 'px');
  }
  window.addEventListener('resize', function () { if (resultEl.classList.contains('revealing')) placeBridge(); });
  var themeBtn = $('themeToggle');
  if (themeBtn) themeBtn.addEventListener('click', function () {
    var d = document.documentElement, next = d.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    d.setAttribute('data-theme', next);
    // the browser bars and the area past the page edge (iOS rubber-band overscroll) follow the page's theme,
    // not the OS appearance
    // (the head script paints the page background before the stylesheet loads, so a slow load never flashes white)
    var bg = next === 'light' ? '#FFFFFF' : '#111111';
    d.style.backgroundColor = bg;
    var tc = $('themeColor'); if (tc) tc.content = bg;
    try { localStorage.setItem('selah.wordCard.theme', next); } catch (e) {}
  });
  function finish() {
    if (phase !== 'done') phase = 'done';
    // the finished card is on screen: after the reveal, or on a return visit that shows the stored verse
    if (viewFrom) { track('word_card_view', { view_from: viewFrom }); viewFrom = ''; }
    resultEl.classList.remove('revealing');
    resultEl.classList.add('done');
    readout(99, 99);
  }

  function receive() {
    var name = cleanName(nameEl.value);
    var n = Array.from(name).length;
    if (n === 1 || n > 10) { $('nameHint').hidden = false; nameEl.focus(); return; }
    $('nameHint').hidden = true;
    var row = DATA.verses[Math.floor(Math.random() * DATA.verses.length)]; // uniform (owner: 완전 랜덤)
    var st = { b: row[0], c: row[1], v: row[2], name: name };
    if (row[6]) st.e = row[6];
    save(st);
    setVerse(st);
    nameEl.blur();
    track('word_card_receive', {});
    showResult(true);
  }

  function receiveAgain() {
    var name = S ? S.name : '';
    save({ name: name }); // no verse: load() ignores it, the name stays in the field
    cancelAnimationFrame(raf);
    REVEAL_ON = false; S = null;
    resultEl.classList.remove('done'); resultEl.hidden = true; introEl.hidden = false;
    app.dataset.view = 'receive';
    $('cardTitle').textContent = '';
    [rb, rc, rcol, rv, re].forEach(function (el) { el.textContent = ''; el.classList.remove('set'); });
    verseEl.style.opacity = '0';
    nameEl.value = name; sizeName();
    fitStage();
    phase = 'intro'; introStart = performance.now();
    start();
  }
  if (isLocalPreview) {
    var again = document.createElement('button');
    again.type = 'button'; again.className = 'test-again';
    again.textContent = { ko: '다시 받기 (테스트)', en: 'Get Again (test)', es: 'Recibir otra vez (prueba)', 'pt-br': 'Receber de novo (teste)' }[CFG.lang];
    again.addEventListener('click', receiveAgain);
    $('actions').appendChild(again);
  }

  // ---------- saved image (9:16, dark, fixed sizes) ----------
  var POSTER = { blob: null, file: null, url: '' };
  var FONT = '"Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
  function wrapWords(g, text, maxW) {
    var words = text.split(' '), lines = [], cur = '';
    for (var i = 0; i < words.length; i++) {
      var t = cur ? cur + ' ' + words[i] : words[i];
      if (g.measureText(t).width > maxW && cur) { lines.push(cur); cur = words[i]; } else cur = t;
    }
    if (cur) lines.push(cur);
    return lines;
  }
  // the page's faint field on the mark's grid (every 3rd point), quiet around the mark and below the reference
  function posterField(g, w, h, cx, cy, textTop, color) {
    var P = PITCH * 3, R = 260, hole = 110;
    g.fillStyle = color;
    for (var y = PITCH / 2; y < h; y += P) {
      for (var x = PITCH / 2; x < w; x += P) {
        var r = Math.hypot(x - cx, y - cy);
        var s = 0.10 * Math.exp(-Math.pow(r / R, 2));
        if (r < hole) s *= Math.pow(r / hole, 4);
        if (y > textTop) { var q = Math.min(1, (y - textTop) / 70); s *= 1 - q * q * (3 - 2 * q); }
        if (y < 56) s *= Math.max(0, (y - 30) / 26);   // keep the title corner clean
        if (s < 0.035) continue;
        g.globalAlpha = Math.min(1, s * 5);
        g.beginPath(); g.arc(x, y, PITCH * 0.42 * Math.pow(s, 0.75), 0, Math.PI * 2); g.fill();
      }
    }
    g.globalAlpha = 1;
  }
  // ---------- saved video timeline (app RevealTimeline.VIDEO, F-word-card-save-share "영상 장면") ----------
  // Seconds of the video. The press happens at PRESS_AT; the rest are seconds after the press. The saved image is the
  // video's last frame, so both are one picture.
  var VIDEO = {
    FPS: 30, WIDTH: 1080, HEIGHT: 1920, BITRATE: 8e6,
    PRESS_AT: 1.2,
    // App 1.12.1 (SEL-1398, riley 2026-12-18 "빛 반짝임 효과를 2-3번 재생하고 나서"): after the verse is out the light runs
    // twice more; the length is five ambient periods (240 / 90 = 8/3 s each) so the last frame's light is at radius 0.
    // Change together with the app's RevealTimeline.VIDEO_DURATION.
    DURATION: 40 / 3,
    INTRO: 0.8, SPLIT_END: 0.8,
    BOOK: [0.8, 2.1], CHAPTER: [2.1, 3.1], VERSE: [3.1, 4.1],
    REF_IN_END: 0.6, CHAPTER_IN: [2.0, 2.25], VERSE_IN: [3.0, 3.25],
    WORDS: [4.1, 5.1], WORDS_RISE: 10,
    SETTLE: 0.42 / 0.65,   // the arms' snap takes the app's real 0.65 s
    // bump when the picture changes, so cached videos are made again
    DESIGN: 'v1'
  };
  VIDEO.FRAMES = Math.round(VIDEO.DURATION * VIDEO.FPS) + 1;

  // the poster at s seconds of the video, in the 360×640 reference units (1080×1920 = ×3)
  function drawPoster(g, s) {
    var W2 = 360, H2 = 640;
    // owner 2026-12-17: darker ground like the page, and the page's faint field so the image isn't empty
    var C = { bg: '#111111', ink: '#f0f0f0', ink2: '#9a9a9a' };
    g.fillStyle = C.bg; g.fillRect(0, 0, W2, H2);
    var LF = finalL(), pcy = 232;
    var refY = Math.min(470, pcy + reachOf(LF) + 56);
    posterField(g, W2, H2, W2 / 2, pcy, refY - 34, C.ink);
    // the mark: the cross fades in, then (after the press) splits and grows book → chapter → verse
    var L, dirs, asym, opts = { tt: s }, t = s - VIDEO.PRESS_AT;
    if (t < 0) {
      L = LCROSS; dirs = DIRS_CROSS; asym = ASYM_CROSS; opts.fade = ph(s, 0, VIDEO.INTRO);
    } else {
      var m = ease(ph(t, 0, VIDEO.SPLIT_END));
      var pb = settle(t, VIDEO.BOOK[0], VIDEO.BOOK[1], VIDEO.SETTLE),
        pc = settle(t, VIDEO.CHAPTER[0], VIDEO.CHAPTER[1], VIDEO.SETTLE),
        pv = settle(t, VIDEO.VERSE[0], VIDEO.VERSE[1], VIDEO.SETTLE);
      var kk = lerp(1, fitK(), ease(ph(t, VIDEO.BOOK[0], VIDEO.VERSE[1])));
      L = [lerp(BASE, lenOf(S.b, 66), pb) * kk, lerp(BASE, lenOf(S.c, S.cs), pc) * kk, lerp(BASE, lenOf(S.v, S.vs), pv) * kk];
      var ang = [0, lerp(V90, A[1], m), lerp(V90, A[2], m)];
      dirs = ang.map(function (x) { return [Math.cos(x), Math.sin(x)]; });
      if (m < 1) { for (var j = 0; j < 3; j++) L[j] = lerp(LCROSS[j], L[j], m); asym = [1, lerp(0.42, 1, m), lerp(0.42, 1, m)]; }
      else asym = ASYM_ONE;
    }
    drawDots(g, W2, H2, W2 / 2, pcy, L, dirs, asym, C.ink, opts);
    g.textBaseline = 'alphabetic';
    // top left: "{name}님의 2027 말씀 카드"
    g.font = '400 12px ' + FONT; g.fillStyle = C.ink2; g.textAlign = 'left';
    var title = cardTitle(S.name), titleLines = wrapWords(g, title, W2 - 40);
    for (var i = 0; i < titleLines.length; i++) g.fillText(titleLines[i], 20, 38 + i * 17);
    posterFooter(g, W2, H2, C);
    if (t < 0) return;
    // reference: the roulette at the finished reference's places. Its size is the verse's ×1.2, the app card view's
    // reference:verse ratio (riley 2026-12-18 "앱처럼", SEL-1398; was 21).
    g.font = '500 18px ' + FONT; g.textAlign = 'left';
    var book = DATA.books[S.b - 1], full = book + ' ' + S.c + ':' + S.v + rangeOf(S);
    var x0 = (W2 - g.measureText(full).width) / 2;
    var xc = x0 + g.measureText(book + ' ').width, xcol = x0 + g.measureText(book + ' ' + S.c).width,
      xv = x0 + g.measureText(book + ' ' + S.c + ':').width, xe = x0 + g.measureText(book + ' ' + S.c + ':' + S.v).width;
    var inRef = easeOut(ph(t, 0, VIDEO.REF_IN_END));
    var qb = soft(ph(t, VIDEO.BOOK[0], VIDEO.BOOK[1])), qc = soft(ph(t, VIDEO.CHAPTER[0], VIDEO.CHAPTER[1])),
      qv = soft(ph(t, VIDEO.VERSE[0], VIDEO.VERSE[1]));
    var rb = spin(S.b, 66, qb), rc = spin(S.c, S.cs, qc), rv = spin(S.v, S.vs, qv);
    var cIn = easeOut(ph(t, VIDEO.CHAPTER_IN[0], VIDEO.CHAPTER_IN[1])), vIn = easeOut(ph(t, VIDEO.VERSE_IN[0], VIDEO.VERSE_IN[1]));
    var piece = function (text, x, a, set) {
      if (a <= 0) return;
      g.globalAlpha = Math.min(1, a); g.fillStyle = set ? C.ink : C.ink2; g.fillText(text, x, refY);
    };
    piece(DATA.books[rb[0] - 1], x0, inRef * (1 - 0.15 * rb[1]), qb >= 1);
    piece(String(rc[0]), xc, inRef * cIn * (1 - 0.15 * rc[1]), qc >= 1);
    piece(':', xcol, inRef * vIn, qv >= 1);
    piece(String(rv[0]), xv, inRef * vIn * (1 - 0.15 * rv[1]), qv >= 1);
    if (rangeOf(S)) piece(rangeOf(S), xe, inRef * easeOut(ph(t, VIDEO.VERSE[1], VIDEO.VERSE[1] + RANGE_IN)), true);
    g.globalAlpha = 1;
    // the verse rises into place
    var e = easeOut(ph(t, VIDEO.WORDS[0], VIDEO.WORDS[1]));
    if (e > 0) {
      g.font = '400 15px ' + FONT; g.textAlign = 'center'; g.fillStyle = C.ink; g.globalAlpha = e;
      var lines = wrapWords(g, S.text, 256), y = refY + 38 + VIDEO.WORDS_RISE * (1 - e);
      for (var k = 0; k < lines.length; k++) { g.fillText(lines[k], W2 / 2, y); y += 26; }
      g.globalAlpha = 1;
    }
  }
  // bottom row, one baseline: required translation credit on the left (small, faint), "✳ Selah" on the right
  // (owner 2026-12-13 "A로 가자"). The credit wraps to two lines at most and never reaches the Selah mark.
  function posterFooter(g, W2, H2, C) {
    var K = 3, fy = H2 - 24;
    g.font = '500 13px ' + FONT; g.textAlign = 'right'; g.fillStyle = C.ink2;
    g.fillText('Selah', W2 - 20, fy);
    var ww = g.measureText('Selah').width, mx = W2 - 20 - ww - 12, my = fy - 4.5, mm = 5.5;
    g.strokeStyle = C.ink2; g.lineWidth = 1.2; g.lineCap = 'round';
    DIRS_FINAL.forEach(function (d) { g.beginPath(); g.moveTo(mx - d[0] * mm, my - d[1] * mm); g.lineTo(mx + d[0] * mm, my + d[1] * mm); g.stroke(); });
    var attr = CFG.attribution;
    if (attr) {
      var maxW = mx - mm - 16 - 20, size = 22 / K; // about 22px in the 1080-wide image
      var lines2 = function () { g.font = '400 ' + size + 'px ' + FONT; return wrapWords(g, attr, maxW); };
      var al = lines2();
      while (al.length > 2 && size > 6) { size -= 0.25; al = lines2(); }
      g.save(); g.globalAlpha = 0.45; g.fillStyle = C.ink; g.textAlign = 'left';
      for (var a = 0; a < al.length; a++) g.fillText(al[a], 20, fy - (al.length - 1 - a) * (size + 3));
      g.restore();
    }
  }
  function posterCanvas() {
    var c = document.createElement('canvas'); c.width = VIDEO.WIDTH; c.height = VIDEO.HEIGHT;
    var g = c.getContext('2d'); g.setTransform(VIDEO.WIDTH / 360, 0, 0, VIDEO.HEIGHT / 640, 0, 0);
    return { c: c, g: g };
  }
  // the saved image: the video's last frame
  function renderPoster() {
    var p = posterCanvas();
    drawPoster(p.g, VIDEO.DURATION);
    return p.c;
  }
  function preparePoster() {
    POSTER.blob = null; POSTER.file = null;
    var go = function () {
      var c = renderPoster();
      c.toBlob(function (blob) {
        if (!blob) return;
        POSTER.blob = blob;
        if (POSTER.url) URL.revokeObjectURL(POSTER.url);
        POSTER.url = URL.createObjectURL(blob);
        try { POSTER.file = new File([blob], 'selah-word-card-' + YEAR + '.png', { type: 'image/png' }); } catch (e) { POSTER.file = null; }
      }, 'image/png');
    };
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(go); else go();
  }
  function canShareFile(file) {
    file = file || POSTER.file;
    return !!(file && navigator.canShare && navigator.share && !isInApp && navigator.canShare({ files: [file] }));
  }
  function showOverlay() {
    if (!POSTER.url) return;
    $('overlayImg').src = POSTER.url;
    $('overlayDownload').href = POSTER.url;
    $('overlay').hidden = false;
    $('overlayClose').focus();
  }
  function download(url, name) {
    var a = document.createElement('a'); a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
  }
  function saveImage() {
    if (!POSTER.url) return;
    if (isIOS && canShareFile()) {
      // iOS saves to Photos from the share sheet ("이미지 저장"); a download would go to Files.
      navigator.share({ files: [POSTER.file] }).then(function () { track('word_card_save', { method: 'share_sheet', format: 'image' }); }, function () {});
    } else if (!isIOS && !isInApp) {
      // Android Chrome and computers: download the PNG
      download(POSTER.url, 'selah-word-card-' + YEAR + '.png');
      track('word_card_save', { method: 'download', format: 'image' });
    } else { showOverlay(); track('word_card_save', { method: 'image_overlay', format: 'image' }); }
  }

  // ---------- saved video: made in this browser (WebCodecs → MP4), cached in IndexedDB ----------
  // Same file as the app's (1080×1920, 30 fps, H.264 MP4, no sound). Where the browser can't make or hand over an MP4
  // (in-app browsers such as KakaoTalk, browsers without WebCodecs or MP4 MediaRecorder) the video choice is hidden and
  // the hint points to the app instead (riley, item 135).
  var MEDIABUNNY = '/assets/word-card/vendor/mediabunny-mp4.min.mjs?v=1.66.8-canvas';
  // High first; Android Chrome's encoder often has Main/Baseline only (emulator: High false, Main true)
  var AVC = ['avc1.640028', 'avc1.4d0028', 'avc1.42002a'];
  var videoEngine = null;     // 'webcodecs' | 'recorder' | '' (none) once known
  var videoCodecs = [];       // the H.264 profiles this browser says it can encode at 1080×1920
  var videoCodec = '';        // the first of them that really gives frames back (pickCodec)
  var VIDEO_FILE = 'selah-word-card-' + YEAR + '.mp4';
  function probeVideo() {
    if (isInApp) return Promise.resolve('');
    // a phone must be able to hand the file to the share sheet (iOS: "비디오 저장"); computers and Android download it
    var probeFile = null;
    try { probeFile = new File([new Uint8Array(8)], VIDEO_FILE, { type: 'video/mp4' }); } catch (e) { return Promise.resolve(''); }
    if (isIOS && !canShareFile(probeFile)) return Promise.resolve('');
    var recorderOk = function () {
      return !!(window.MediaRecorder && MediaRecorder.isTypeSupported && HTMLCanvasElement.prototype.captureStream &&
        (MediaRecorder.isTypeSupported('video/mp4;codecs=avc1') || MediaRecorder.isTypeSupported('video/mp4')));
    };
    if (!window.VideoEncoder || !window.VideoFrame) return Promise.resolve(recorderOk() ? 'recorder' : '');
    var i = 0;
    var next = function () {
      if (i >= AVC.length) return recorderOk() ? 'recorder' : '';   // replaced by 'webcodecs' when a codec passed
      var codec = AVC[i++];
      return VideoEncoder.isConfigSupported({ codec: codec, width: VIDEO.WIDTH, height: VIDEO.HEIGHT, bitrate: VIDEO.BITRATE, framerate: VIDEO.FPS })
        .then(function (r) { if (r && r.supported) videoCodecs.push(codec); return next(); }, next);
    };
    return next().then(function (engine) { return videoCodecs.length ? 'webcodecs' : engine; });
  }
  function setVideoSupport(engine) {
    videoEngine = engine;
    // the "video is in the app" line only where this browser can't make the video
    $('videoHint').hidden = !!engine;
  }

  // IndexedDB: one video, keyed by everything that changes the picture
  var IDB = 'selah-word-card', IDB_STORE = 'video';
  function videoKey() { return [VIDEO.DESIGN, VIDEO.DURATION.toFixed(3), CFG.lang, YEAR, S.b, S.c, S.v, S.e, S.name || ''].join('|'); }
  function idb() {
    return new Promise(function (resolve, reject) {
      if (!window.indexedDB) return reject(new Error('no indexedDB'));
      var r = indexedDB.open(IDB, 1);
      r.onupgradeneeded = function () { r.result.createObjectStore(IDB_STORE); };
      r.onsuccess = function () { resolve(r.result); };
      r.onerror = function () { reject(r.error); };
    });
  }
  function cachedVideo() {
    return idb().then(function (db) {
      return new Promise(function (resolve) {
        var q = db.transaction(IDB_STORE).objectStore(IDB_STORE).get('current');
        q.onsuccess = function () { var v = q.result; db.close(); resolve(v && v.key === videoKey() && v.blob ? v.blob : null); };
        q.onerror = function () { db.close(); resolve(null); };
      });
    }).catch(function () { return null; });
  }
  function cacheVideo(blob) {
    return idb().then(function (db) {
      var tx = db.transaction(IDB_STORE, 'readwrite');
      tx.objectStore(IDB_STORE).put({ key: videoKey(), blob: blob }, 'current');   // one slot: a new verse or name replaces it
      tx.oncomplete = tx.onerror = function () { db.close(); };
    }).catch(function () {});
  }

  var VIDEO_BLOB = null, VIDEO_BLOB_KEY = '';
  function makeVideo(onProgress, isCancelled) {
    var key = videoKey();
    if (VIDEO_BLOB && VIDEO_BLOB_KEY === key) return Promise.resolve({ blob: VIDEO_BLOB, cached: true });
    return cachedVideo().then(function (hit) {
      if (hit) { VIDEO_BLOB = hit; VIDEO_BLOB_KEY = key; return { blob: hit, cached: true }; }
      var ready = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
      return ready.then(function () {
        return videoEngine === 'webcodecs' ? encodeWebCodecs(onProgress, isCancelled) : recordRealtime(onProgress, isCancelled);
      }).then(function (blob) {
        VIDEO_BLOB = blob; VIDEO_BLOB_KEY = key;
        cacheVideo(blob);
        return { blob: blob, cached: false };
      });
    });
  }
  function cancelled() { var e = new Error('cancelled'); e.name = 'AbortError'; return e; }
  // isConfigSupported can say yes to a profile whose encoder stops giving frames back. On an iOS 27.2 simulator, Main
  // and High at 1080×1920 took four frames and then nothing until flush() (so the video never got past frame 4), while
  // Baseline returned every frame at once. Encode eight frames with each profile, best first, without flushing, and take
  // the first that gives frames back within 1.5 s.
  function pickCodec() {
    if (videoCodec) return Promise.resolve(videoCodec);
    var c = document.createElement('canvas'); c.width = VIDEO.WIDTH; c.height = VIDEO.HEIGHT;
    var g = c.getContext('2d'), i = 0;
    var tryOne = function () {
      if (i >= videoCodecs.length) return Promise.reject(new Error('no H.264 encoder answered'));
      var codec = videoCodecs[i++], outs = 0, enc, settled = false;
      return new Promise(function (resolve) {
        var finish = function (ok) {
          if (settled) return; settled = true; clearTimeout(timer);
          try { enc.close(); } catch (e) {}
          resolve(ok);
        };
        var timer = setTimeout(function () { finish(false); }, 1500);
        try {
          enc = new VideoEncoder({ output: function () { if (++outs >= 4) finish(true); }, error: function () { finish(false); } });
          enc.configure({ codec: codec, width: VIDEO.WIDTH, height: VIDEO.HEIGHT, bitrate: VIDEO.BITRATE, framerate: VIDEO.FPS });
          for (var k = 0; k < 8; k++) {
            g.fillStyle = k % 2 ? '#111111' : '#f0f0f0'; g.fillRect(0, 0, VIDEO.WIDTH, VIDEO.HEIGHT);
            var f = new VideoFrame(c, { timestamp: Math.round(k * 1e6 / VIDEO.FPS) });
            enc.encode(f, { keyFrame: k === 0 }); f.close();
          }
        } catch (e) { finish(false); }
      }).then(function (ok) {
        if (ok) { videoCodec = codec; return codec; }
        return tryOne();
      });
    };
    return tryOne();
  }
  // frame i shows at i / fps; frames are drawn as fast as the device can, not in real time (the app does the same).
  // Mediabunny's CanvasSource feeds the WebCodecs encoder and waits on it the way each browser needs (iOS Safari's
  // encoder holds frames until more arrive, so a plain queue-size wait stalls there).
  function encodeWebCodecs(onProgress, isCancelled) {
    return Promise.all([import(MEDIABUNNY), pickCodec()]).then(function (got) {
      var mb = got[0], p = posterCanvas();
      // iOS Safari's encoder stops taking frames from a canvas that isn't in the document; keep it in, out of sight
      p.c.style.cssText = 'position:fixed;left:-10000px;top:0;width:1px;height:1px;pointer-events:none';
      p.c.setAttribute('aria-hidden', 'true');
      document.body.appendChild(p.c);
      var output = new mb.Output({ format: new mb.Mp4OutputFormat({ fastStart: 'in-memory' }), target: new mb.BufferTarget() });
      var source = new mb.CanvasSource(p.c, { codec: 'avc', fullCodecString: videoCodec, bitrate: VIDEO.BITRATE, keyFrameInterval: 1 });
      output.addVideoTrack(source, { frameRate: VIDEO.FPS });
      var i = 0, dt = 1 / VIDEO.FPS;
      var step = function () {
        if (isCancelled()) return output.cancel().then(function () { throw cancelled(); });
        if (i >= VIDEO.FRAMES) return;
        drawPoster(p.g, i * dt);
        // an encoder that stops giving frames back would leave the bar still forever: give up after 8 s
        var timer;
        var stalled = new Promise(function (_, reject) { timer = setTimeout(function () { reject(new Error('encoder stalled')); }, 8000); });
        return Promise.race([source.add(i * dt, dt), stalled]).then(function () {
          clearTimeout(timer);
          i++;
          onProgress(i / VIDEO.FRAMES);
          // yield now and then so the bar paints and [취소] stays responsive
          return i % 6 ? step() : new Promise(function (r) { setTimeout(r, 0); }).then(step);
        });
      };
      var cleanup = function () { p.c.remove(); };
      return output.start().then(step).then(function () { return output.finalize(); }).then(function () {
        cleanup();
        return new Blob([output.target.buffer], { type: 'video/mp4' });
      }, function (e) { cleanup(); throw e; });
    });
  }
  // fallback where WebCodecs can't encode H.264: record the canvas in real time (takes the video's length)
  function recordRealtime(onProgress, isCancelled) {
    return new Promise(function (resolve, reject) {
      var p = posterCanvas();
      drawPoster(p.g, 0);
      var type = MediaRecorder.isTypeSupported('video/mp4;codecs=avc1') ? 'video/mp4;codecs=avc1' : 'video/mp4';
      var rec = new MediaRecorder(p.c.captureStream(VIDEO.FPS), { mimeType: type, videoBitsPerSecond: VIDEO.BITRATE });
      var chunks = [], t0 = 0, stopped = false;
      rec.ondataavailable = function (e) { if (e.data && e.data.size) chunks.push(e.data); };
      rec.onerror = function (e) { reject(e.error || new Error('recorder')); };
      rec.onstop = function () {
        if (isCancelled()) return reject(cancelled());
        resolve(new Blob(chunks, { type: 'video/mp4' }));
      };
      var tick = function (now) {
        if (stopped) return;
        if (isCancelled()) { stopped = true; rec.stop(); return; }
        var s = (now - t0) / 1000;
        drawPoster(p.g, Math.min(s, VIDEO.DURATION));
        onProgress(Math.min(1, s / VIDEO.DURATION));
        if (s >= VIDEO.DURATION + 0.1) { stopped = true; rec.stop(); return; }
        requestAnimationFrame(tick);
      };
      rec.start();
      requestAnimationFrame(function (now) { t0 = now; tick(now); });
    });
  }

  // progress dialog → the save or send button (the share sheet needs a fresh tap after the wait)
  var job = null;
  function videoFlow(kind) {
    if (!videoEngine || job) return;
    var me = { cancelled: false };
    job = me;
    var box = $('videoProgress'), bar = $('videoBar'), go = $('videoGo');
    var fill = function (f) { bar.firstChild.style.width = (f * 100).toFixed(1) + '%'; bar.setAttribute('aria-valuenow', String(Math.round(f * 100))); };
    fill(0);
    $('videoProgressTitle').textContent = T.video_progress;
    go.hidden = true; go.textContent = kind === 'save' ? T.save_video : T.share_video;
    // a cached video is ready at once: no dialog, the tap that asked for it hands it over
    var shown = false, showT = setTimeout(function () { shown = true; box.hidden = false; $('videoCancel').focus({ preventScroll: true }); }, 120);
    var t0 = performance.now();
    makeVideo(fill, function () { return me.cancelled; }).then(function (r) {
      clearTimeout(showT);
      if (me.cancelled) return;
      var file = new File([r.blob], VIDEO_FILE, { type: 'video/mp4' });
      var stillActive = navigator.userActivation ? navigator.userActivation.isActive : !shown;
      var hand = function () { closeProgress(); handOver(kind, file, r.cached, Math.round(performance.now() - t0)); };
      if (!isIOS && kind === 'save') return hand();         // a download needs no fresh tap
      if (!shown && stillActive) return hand();
      fill(1);
      $('videoProgressTitle').textContent = T.video_ready;
      box.hidden = false; go.hidden = false;
      go.onclick = hand;
      go.focus({ preventScroll: true });
    }, function (e) {
      clearTimeout(showT);
      closeProgress();
      if (me.cancelled || (e && e.name === 'AbortError')) return;
      track('word_card_video_failed', { engine: videoEngine, stage: 'make', reason: String((e && (e.name || e.message)) || 'error').slice(0, 40) });
      toast(T.save_failed);
    });
  }
  function closeProgress() { $('videoProgress').hidden = true; $('videoGo').onclick = null; job = null; }
  function handOver(kind, file, cached, ms) {
    var extra = { format: 'video', engine: videoEngine, cached: cached ? 1 : 0 };
    var failed = function (e) {
      if (e && e.name === 'AbortError') return;   // the person closed the share sheet
      track('word_card_video_failed', { engine: videoEngine, stage: kind, reason: String((e && e.name) || 'error').slice(0, 40) });
      toast(T.save_failed);
    };
    if (kind === 'save') {
      if (isIOS) {
        navigator.share({ files: [file] }).then(function () { extra.method = 'share_sheet'; track('word_card_save', extra); }, failed);
      } else {
        var url = URL.createObjectURL(file);
        download(url, VIDEO_FILE);
        setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
        extra.method = 'download'; track('word_card_save', extra);
      }
    } else {
      navigator.share({ files: [file], text: T.share_text + '\n' + SHARE_URL }).then(function () {}, failed);
      extra.method = 'video'; track('word_card_share', extra);
    }
  }

  // [저장]·[공유] choice sheet (app F-word-card-save-share): image or video
  var chooseKind = '';
  function openChooser(kind) {
    chooseKind = kind;
    var save = kind === 'save';
    $('chooserTitle').textContent = save ? T.save : T.share_sheet_title;
    $('chooserSub').textContent = save ? '' : T.share_sheet_subtitle;
    // the image detail names Photos only where the image goes there (iOS); elsewhere it is a download
    var imgDetail = save ? (isIOS ? T.save_image_detail : T.save_image_detail.split(' · ')[0]) : T.share_image_detail;
    var rows = [[$('chooseImage'), save ? T.save_image : T.share_image, imgDetail],
      [$('chooseVideo'), save ? T.save_video : T.share_video, save ? T.save_video_detail : T.share_video_detail]];
    rows.forEach(function (r) { r[0].firstChild.textContent = r[1]; r[0].lastChild.textContent = r[2]; });
    lastFocus = document.activeElement;
    var sh = $('chooser');
    $('scrim').hidden = false; sh.hidden = false;
    requestAnimationFrame(function () { $('scrim').classList.add('open'); sh.classList.add('open'); });
    $('chooseImage').focus({ preventScroll: true });
  }
  function closeChooser(keepFocus) {
    var sh = $('chooser');
    $('scrim').classList.remove('open'); sh.classList.remove('open');
    setTimeout(function () { if (!sh.classList.contains('open')) { sh.hidden = true; if ($('sheet').hidden) $('scrim').hidden = true; } }, REDUCE ? 0 : 380);
    if (!keepFocus && lastFocus) lastFocus.focus({ preventScroll: true });
  }
  function onSave() {
    if (!POSTER.url) return;
    if (videoEngine) openChooser('save'); else saveImage();
  }
  function copyLink() {
    var done = function () { toast(T.copied); };
    var text = T.share_text + '\n' + SHARE_URL;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () { legacyCopy(text) && done(); });
    } else if (legacyCopy(text)) done();
  }
  function legacyCopy(text) {
    var ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;top:-100px;opacity:0'; document.body.appendChild(ta); ta.select();
    var ok = false; try { ok = document.execCommand('copy'); } catch (e) {}
    ta.remove(); return ok;
  }
  function shareImage() {
    track('word_card_share', { method: 'image', format: 'image' });
    navigator.share({ files: [POSTER.file], text: T.share_text + '\n' + SHARE_URL }).catch(function () {});
  }
  function onShare() {
    var text = T.share_text;
    if (!isPhone) {
      track('word_card_share', { method: 'copy' });
      copyLink();
    } else if (canShareFile()) {
      if (videoEngine) openChooser('share'); else shareImage();
    } else if (navigator.share && !isInApp) {
      track('word_card_share', { method: 'link' });
      navigator.share({ title: T.page_title, text: text, url: SHARE_URL }).catch(function () {});
    } else {
      track('word_card_share', { method: 'copy' });
      copyLink();
    }
  }

  var toastT = 0;
  function toast(msg) { var el = $('toast'); el.textContent = msg; el.hidden = false; clearTimeout(toastT); toastT = setTimeout(function () { el.hidden = true; }, 1800); }

  // ---------- W3 sheet ----------
  var lastFocus = null;
  function openSheet() {
    $('homeLabel').textContent = YEAR + ' · ' + refOf(S);
    $('homeVerse').textContent = S.text;
    var ios = $('storeIos'), and = $('storeAndroid');
    ios.href = IOS_URL; and.href = ANDROID_URL;
    // phones: their store. Mac: App Store (same listing). Windows and other computers: the app can't be
    // installed there, so a note, both stores and a QR to the store link page (owner 2026-12-13).
    var otherPc = !isPhone && !isMac;
    // phones: only their store. Computers: both (owner 2026-12-17 "앱스토어뿐만 아니라 안드도"); on a Mac the App Store is
    // recommended (the same listing installs on the Mac) and Google Play sits under it as a quieter button.
    ios.hidden = isAndroid; and.hidden = isIOS;
    and.classList.toggle('primary', !isMac); and.classList.toggle('ghost', isMac);
    $('pcNote').hidden = !otherPc; $('storeQr').hidden = !otherPc;
    lastFocus = document.activeElement;
    $('scrim').hidden = false; $('sheet').hidden = false;
    requestAnimationFrame(function () {
      $('scrim').classList.add('open'); $('sheet').classList.add('open');
      drawHomeMark();
    });
    $('sheetClose').focus({ preventScroll: true });
  }
  function closeSheet() {
    $('scrim').classList.remove('open'); $('sheet').classList.remove('open');
    setTimeout(function () { $('scrim').hidden = true; $('sheet').hidden = true; }, REDUCE ? 0 : 380);
    if (lastFocus) lastFocus.focus({ preventScroll: true });
  }
  function drawHomeMark() {
    var hm = $('homeMark'), r = hm.getBoundingClientRect();
    if (!r.width) return;
    // the finished mark, cropped by the card's right edge (F-word-card-home)
    var bw = 150, bh = bw * r.height / r.width;
    var g = setupCanvas(hm, r.width, r.height, bw, bh);
    g.clearRect(0, 0, bw, bh);
    drawDots(g, bw, bh, bw * 0.95, bh / 2, finalL().map(function (l) { return l * 0.75; }), DIRS_FINAL, ASYM_ONE, ink());
  }


  // ---------- wire up ----------
  function boot() {
    document.querySelectorAll('.langs a[data-lang]').forEach(function (a) {
      a.addEventListener('click', function () { try { localStorage.setItem('selah.wordCard.lang', a.dataset.lang); } catch (e) {} });
      if (src !== 'direct') a.href += '?src=' + encodeURIComponent(src);
    });
    fitStage();
    sizeStage();
    var stored = load();
    nameEl.value = storedName();
    sizeName();
    nameEl.addEventListener('input', function () { sizeName(); $('nameHint').hidden = true; });
    // the whole title line is the name field's tap target: a tap beside the short underline still starts typing
    nameEl.parentNode.addEventListener('click', function (e) { if (e.target !== nameEl) nameEl.focus(); });
    nameEl.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); nameEl.blur(); } });
    $('receive').addEventListener('click', receive);
    $('save').addEventListener('click', onSave);
    $('share').addEventListener('click', onShare);
    $('chooseImage').addEventListener('click', function () { var k = chooseKind; closeChooser(true); if (k === 'save') saveImage(); else shareImage(); });
    $('chooseVideo').addEventListener('click', function () { var k = chooseKind; closeChooser(true); videoFlow(k); });
    $('chooserCancel').addEventListener('click', function () { closeChooser(); });
    $('videoCancel').addEventListener('click', function () { if (job) job.cancelled = true; closeProgress(); });
    $('keep').addEventListener('click', openSheet);
    // where this browser can't make the video (riley, item 135) the hint opens the same install sheet, so its store
    // buttons send store_click
    $('videoHintApp').addEventListener('click', openSheet);
    probeVideo().then(setVideoSupport, function () { setVideoSupport(''); });
    $('sheetClose').addEventListener('click', closeSheet);
    $('scrim').addEventListener('click', function () { if (!$('chooser').hidden) closeChooser(); else closeSheet(); });
    $('storeIos').addEventListener('click', function () { track('store_click', { store: 'ios' }); });
    $('storeAndroid').addEventListener('click', function () { track('store_click', { store: 'android' }); });
    $('overlayClose').addEventListener('click', function () { $('overlay').hidden = true; });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if (!$('overlay').hidden) $('overlay').hidden = true;
      else if (!$('videoProgress').hidden) { if (job) job.cancelled = true; closeProgress(); }
      else if (!$('chooser').hidden) closeChooser();
      else if (!$('sheet').hidden) closeSheet();
    });
    window.addEventListener('resize', onWindowResize);
    if (reduceMQ && reduceMQ.addEventListener) reduceMQ.addEventListener('change', function (e) { REDUCE = e.matches; start(); });

    fetch(CFG.data).then(function (r) { return r.json(); }).then(function (d) {
      DATA = d;
      // same browser keeps the first verse it received (owner decision)
      if (stored && setVerse(stored)) { showResult(false); return; }
      $('receive').disabled = false;
    });
    $('receive').disabled = true;
    phase = 'intro'; introStart = performance.now();
    $('cardTitle').textContent = '';
    start();
  }
  boot();
})();
