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


if __name__ == '__main__':
    unittest.main()
