"""Word Card page in real browser windows (desktop two columns, phone one column).

Needs Playwright; skipped when it is not installed. Run:

    uv run --with playwright==1.49.1 python -m unittest tests.test_word_card_browser
    (first time: uv run --with playwright==1.49.1 playwright install chromium webkit)

For each window size it checks, on the receive screen, mid-reveal and the finished card, that the mark's
canvas is visible with the mark's proportions and has drawn dots, and that the label and reference sit in
the right-hand column (desktop) or under the mark (phone). Regression for SEL-1340: on a desktop window the
canvas collapsed to nothing during the reveal and the reference ended up at the top left; on phones the
enlarged mark made the page wider than the window.
"""
import functools
import http.server
import socketserver
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

DESKTOP = [(1280, 800), (1440, 900), (1512, 982), (1500, 1180), (1920, 1080), (1024, 768)]
# phones and foldables: iPhone SE, iPhone Pro, Galaxy S, Galaxy Z Fold cover, Galaxy Z Flip (Chrome DevTools device list)
PHONE = [(402, 874), (375, 667), (360, 780), (344, 882), (412, 1004)]
MAC_UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) '
          'Version/18.0 Safari/605.1.15')
IPHONE_UA = ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) '
             'Version/18.0 Mobile/15E148 Safari/604.1')

MEASURE = '''() => {
  const box = s => { const b = document.querySelector(s).getBoundingClientRect(); return {x: b.x, y: b.y, w: b.width, h: b.height}; };
  const cv = document.getElementById('cv');
  let inked = 0;
  try {
    const g = cv.getContext('2d'), d = g.getImageData(0, 0, cv.width, cv.height).data;
    for (let i = 3; i < d.length; i += 4 * 97) if (d[i] > 0) inked++;
  } catch (e) { inked = -1; }
  const body = document.querySelector('#result:not([hidden])') || document.querySelector('#intro');
  const rbx = document.getElementById('rb').getBoundingClientRect().x;
  return {rbx, stage: box('#stage'), cv: box('#cv'), cvw: cv.width, title: box('#cardTitle'), readout: box('#readout'), body: (b => ({y: b.y, h: b.height}))(body.getBoundingClientRect()), inked,
    sw: document.documentElement.scrollWidth, iw: window.innerWidth};
}'''


# First screen of the receive view on the mobile devices we check (owner 2026-12-17: released in the last four years;
# no bar-phone landscape, no Z Flip cover). Sizes are the page's window inside the browser (innerWidth x innerHeight),
# measured in iOS 27.2 Safari simulators and Android Chrome on an emulator set to each device's CSS viewport, see
# selah research release-1.12.0/web-word-card/form-factors/report.md.
FIRST_SCREEN_CHROME = [
    (360, 672), (411, 783),  # Galaxy S23-S25, S25+/Ultra
    (360, 772), (360, 732),  # Galaxy Z Flip5/6 open, Z Flip7 open (same window as the Z Fold7 cover)
    (344, 774), (412, 860),  # Galaxy Z Fold5 cover, Z Fold6 cover
    (690, 680), (829, 542), (744, 712), (860, 596), (984, 931), (1092, 826),  # Z Fold5/6/7 open, portrait and landscape
    (411, 806), (426, 844), (448, 889),  # Pixel 8, Pixel 9 Pro, Pixel 9 Pro XL / 8 Pro
    (411, 815), (851, 730),  # Pixel 9 Pro Fold cover, open
]
FIRST_SCREEN = {
    'webkit': [(390, 699), (393, 695), (402, 714), (420, 746), (430, 775), (440, 796),  # iPhone 15-18, 16e/17e, Air
               (382, 580),  # iPhone Duo folded
               (744, 1047), (820, 1094), (834, 1124), (1024, 1280)],  # iPad mini, iPad, iPad Pro 11, iPad Air 13
    'chromium': FIRST_SCREEN_CHROME,
}
# windows tall enough that the mark keeps its drawn size (Figma 944-5373)
UNCHANGED = [(402, 874), (440, 956), (412, 915)]
ANDROID_UA = ('Mozilla/5.0 (Linux; Android 15; SM-S931N) AppleWebKit/537.36 (KHTML, like Gecko) '
              'Chrome/131.0 Mobile Safari/537.36')

FIRST = '''() => {
  const b = document.getElementById('receive').getBoundingClientRect();
  const s = document.getElementById('stage').getBoundingClientRect();
  return {bottom: b.bottom + scrollY, ih: innerHeight, iw: innerWidth, sw: document.documentElement.scrollWidth,
          stage: s.width, view: document.getElementById('app').dataset.view,
          zoom: getComputedStyle(document.getElementById('cv')).transform};
}'''


@unittest.skipIf(sync_playwright is None, 'playwright not installed')
class WordCardBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
        handler.log_message = lambda *a: None
        cls.server = socketserver.TCPServer(('127.0.0.1', 0), handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()

    @classmethod
    def tearDownClass(cls):
        cls.pw.stop()
        cls.server.shutdown()

    def run_flow(self, engine, w, h, ua, desktop):
        browser = getattr(self.pw, engine).launch()
        try:
            ctx = browser.new_context(viewport={'width': w, 'height': h}, user_agent=ua, locale='ko-KR')
            ctx.route(lambda url: 'google' in url, lambda r: r.abort())
            page = ctx.new_page()
            page.goto(f'http://127.0.0.1:{self.port}/word-card/', wait_until='load')
            page.wait_for_function('document.getElementById("receive") && !document.getElementById("receive").disabled')
            page.wait_for_timeout(1200)
            states = {'receive': page.evaluate(MEASURE)}
            page.fill('#name', '은혜')
            page.click('#receive')
            page.wait_for_timeout(2600)
            states['reveal'] = page.evaluate(MEASURE)
            page.wait_for_timeout(8500)
            states['done'] = page.evaluate(MEASURE)
        finally:
            browser.close()
        for state, m in states.items():
            with self.subTest(engine=engine, size=f'{w}x{h}', state=state):
                self.assertGreater(m['stage']['w'], 200, 'mark canvas collapsed')
                self.assertAlmostEqual(m['stage']['w'] / m['stage']['h'], 360 / 380, delta=0.02, msg='mark stretched')
                self.assertGreater(m['cvw'], 0)
                self.assertGreater(m['inked'], 0, 'no dots drawn')
                self.assertLessEqual(m['stage']['x'] + m['stage']['w'], w + 1)
                # the mark is drawn larger than its box; it must be clipped at the window, not widen the page
                self.assertLessEqual(m['sw'], w, 'page wider than the window (sideways scroll / zoomed-out page)')
                self.assertEqual(m['iw'], w, 'layout viewport grew past the window')
                if state == 'receive':
                    continue
                self.assertGreater(m['readout']['w'], 200)
                if desktop:
                    right = m['stage']['x'] + m['stage']['w']
                    self.assertGreater(m['title']['x'], right, 'label must be in the right column')
                    self.assertGreater(m['readout']['x'], right, 'reference must be in the right column')
                    self.assertGreaterEqual(m['rbx'], m['readout']['x'] - 1, 'spinning book name left of the column')
                    # right column (label + body) is vertically centred on the mark
                    stage_mid = m['stage']['y'] + m['stage']['h'] / 2
                    top, bottom = m['title']['y'], m['body']['y'] + m['body']['h']
                    self.assertLess(abs((top + bottom) / 2 - stage_mid), 40, 'columns not centred together')
                else:
                    self.assertGreater(m['readout']['y'], m['stage']['y'] + m['stage']['h'] * 0.6)

    def test_desktop_two_columns_hold_through_the_reveal(self):
        for engine in ['chromium', 'webkit']:
            for w, h in DESKTOP:
                self.run_flow(engine, w, h, MAC_UA, desktop=True)

    def test_phone_single_column(self):
        for engine in ['chromium', 'webkit']:
            for w, h in PHONE:
                self.run_flow(engine, w, h, IPHONE_UA, desktop=False)

    def first_screen(self, engine, w, h):
        browser = getattr(self.pw, engine).launch()
        try:
            ua = IPHONE_UA if engine == 'webkit' else ANDROID_UA
            ctx = browser.new_context(viewport={'width': w, 'height': h}, user_agent=ua, locale='ko-KR',
                                      **({'is_mobile': True} if engine == 'chromium' else {}))
            ctx.route(lambda url: 'google' in url, lambda r: r.abort())
            page = ctx.new_page()
            page.goto(f'http://127.0.0.1:{self.port}/word-card/', wait_until='load')
            page.wait_for_timeout(600)
            return page.evaluate(FIRST)
        finally:
            browser.close()

    def test_first_screen_shows_the_receive_button(self):
        for engine, sizes in FIRST_SCREEN.items():
            for w, h in sizes:
                m = self.first_screen(engine, w, h)
                with self.subTest(engine=engine, size=f'{w}x{h}'):
                    self.assertEqual(m['view'], 'receive')
                    self.assertLessEqual(m['bottom'], h, '[말씀 받기] below the first screen')
                    self.assertLessEqual(m['sw'], w)

    def test_tall_phones_keep_the_drawn_mark(self):
        for engine in ['webkit', 'chromium']:
            for w, h in UNCHANGED:
                m = self.first_screen(engine, w, h)
                with self.subTest(engine=engine, size=f'{w}x{h}'):
                    # the app's phone size: min(window, 402) / 360 of the 360-unit frame (iOS WordCardMetrics.compact)
                    self.assertAlmostEqual(m['stage'], min(w, 402), delta=1, msg='mark box differs from the app on a tall phone')
                    self.assertEqual(m['zoom'], 'none', 'phone mark enlarged past its box (app draws it unscaled)')

    def test_reference_book_and_numbers_share_a_baseline(self):
        # Android Chrome: the system font has no Hangul, so the Korean book name is drawn in the fallback CJK font.
        # Simulate it with a Latin-only first font; each readout span must keep the same baseline (<= 1px apart).
        BASELINES = '''() => { const out = {};
          for (const id of ['rb', 'rc', 'rcol', 'rv']) { const s = document.getElementById(id), m = document.createElement('i');
            m.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline'; s.appendChild(m);
            out[id] = m.getBoundingClientRect().top; m.remove(); } return out; }'''
        for engine in ['chromium', 'webkit']:
            for lang in ['', 'en/', 'es/', 'pt-br/']:
                for w, h in [(390, 844), (1280, 800)]:
                    browser = getattr(self.pw, engine).launch()
                    try:
                        ctx = browser.new_context(viewport={'width': w, 'height': h}, locale='ko-KR')
                        ctx.route(lambda url: 'google' in url, lambda r: r.abort())
                        ctx.add_init_script("localStorage.setItem('selah.wordCard.lang', %r)" % (lang.strip('/') or 'ko'))
                        page = ctx.new_page()
                        page.goto(f'http://127.0.0.1:{self.port}/{lang}word-card/', wait_until='load')
                        page.add_style_tag(content='.readout { font-family: "Courier New", Courier, sans-serif !important; }')
                        page.wait_for_timeout(600)
                        page.fill('#name', '은혜')
                        page.click('#receive')
                        page.wait_for_timeout(4300)
                        states = {'reveal': page.evaluate(BASELINES)}
                        page.wait_for_timeout(7000)
                        states['done'] = page.evaluate(BASELINES)
                    finally:
                        browser.close()
                    for state, b in states.items():
                        with self.subTest(engine=engine, lang=lang or 'ko', size=f'{w}x{h}', state=state):
                            self.assertLessEqual(max(b.values()) - min(b.values()), 1, b)

    def test_result_says_video_is_saved_in_the_app_and_opens_the_install_sheet(self):
        # riley (item 135): no video save on the web; a line under [저장] points to the app and opens the install
        # sheet, whose store buttons send store_click
        HINT = '''() => { const h = document.getElementById('videoHint'), r = h.getBoundingClientRect();
          const pair = document.querySelector('.pair').getBoundingClientRect(), keep = document.getElementById('keep').getBoundingClientRect();
          return {text: h.innerText.trim(), visible: !!(r.width && r.height) && getComputedStyle(h).visibility !== 'hidden',
                  below_save: r.top >= pair.bottom - 1, above_keep: r.bottom <= keep.top + 1,
                  opacity: getComputedStyle(h.closest('.bottom')).opacity}; }'''
        for engine in ['chromium', 'webkit']:
            for lang in ['', 'en/', 'es/', 'pt-br/']:
                for (w, h), ua in [((390, 844), IPHONE_UA), ((1280, 800), MAC_UA)]:
                    browser = getattr(self.pw, engine).launch()
                    try:
                        ctx = browser.new_context(viewport={'width': w, 'height': h}, user_agent=ua, locale='ko-KR')
                        ctx.route(lambda url: 'google' in url, lambda r: r.abort())
                        ctx.add_init_script("localStorage.setItem('selah.wordCard.lang', %r);"
                                            "localStorage.setItem('selah.wordCard.2027', '{\"b\":1,\"c\":1,\"v\":1,\"name\":\"은혜\"}')"
                                            % (lang.strip('/') or 'ko'))
                        page = ctx.new_page()
                        page.goto(f'http://127.0.0.1:{self.port}/{lang}word-card/', wait_until='load')
                        page.wait_for_function('document.getElementById("app").dataset.view === "result"')
                        page.wait_for_timeout(1500)
                        m = page.evaluate(HINT)
                        page.click('#videoHintApp')
                        page.wait_for_function('!document.getElementById("sheet").hidden')
                        page.evaluate("document.getElementById('storeIos').addEventListener('click', e => e.preventDefault())")
                        page.click('#storeIos')
                        events = page.evaluate("dataLayer.filter(a => a[0] === 'event').map(a => [a[1], a[2] && a[2].store])")
                    finally:
                        browser.close()
                    with self.subTest(engine=engine, lang=lang or 'ko', size=f'{w}x{h}'):
                        self.assertTrue(m['visible'], m)
                        self.assertEqual(m['opacity'], '1')
                        self.assertTrue(m['text'])
                        self.assertTrue(m['below_save'] and m['above_keep'], m)
                        self.assertIn(['store_click', 'ios'], events)

    def test_tapping_the_name_line_focuses_the_name_field(self):
        # the enlarged mark reaches over the name field on phones; it took the taps (SEL-1340 follow-up)
        HIT = '''() => { const r = document.getElementById('name').getBoundingClientRect(), t = document.querySelector('.name-title').getBoundingClientRect();
          return {pts: [[r.x + r.width / 2, r.y + r.height / 2], [r.x + 3, r.y + 3], [r.x + r.width - 3, r.y + r.height - 3],
                        [t.x + 4, t.y + t.height / 2], [t.x + t.width - 4, t.y + t.height / 2]]}; }'''
        for engine in ['chromium', 'webkit']:
            for w, h in PHONE + [(1280, 800), (820, 1094)]:
                browser = getattr(self.pw, engine).launch()
                try:
                    ctx = browser.new_context(viewport={'width': w, 'height': h}, locale='ko-KR', has_touch=True,
                                              **({'is_mobile': True} if engine == 'chromium' and w < 600 else {}))
                    ctx.route(lambda url: 'google' in url, lambda r: r.abort())
                    page = ctx.new_page()
                    page.goto(f'http://127.0.0.1:{self.port}/word-card/', wait_until='load')
                    page.wait_for_timeout(600)
                    for x, y in page.evaluate(HIT)['pts']:
                        page.evaluate('document.activeElement && document.activeElement.blur()')
                        page.mouse.click(x, y)
                        with self.subTest(engine=engine, size=f'{w}x{h}', point=(round(x), round(y))):
                            self.assertEqual(page.evaluate('document.activeElement.id'), 'name')
                finally:
                    browser.close()

    def test_name_field_text_is_large_enough_to_avoid_ios_focus_zoom(self):
        # iOS Safari zooms the page when an input under 16px gets focus
        for w, h in PHONE + [(820, 1094), (1280, 800)]:
            browser = self.pw.webkit.launch()
            try:
                page = browser.new_context(viewport={'width': w, 'height': h}, locale='ko-KR').new_page()
                page.route(lambda url: 'google' in url, lambda r: r.abort())
                page.goto(f'http://127.0.0.1:{self.port}/word-card/', wait_until='load')
                size = page.evaluate("parseFloat(getComputedStyle(document.getElementById('name')).fontSize)")
            finally:
                browser.close()
            with self.subTest(size=f'{w}x{h}'):
                self.assertGreaterEqual(size, 16)


if __name__ == '__main__':
    unittest.main()
