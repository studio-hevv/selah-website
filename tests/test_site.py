"""Contracts of the published pages. Run: python3 -m unittest discover tests"""
import json
import re
import subprocess
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://selah.studio-hevv.com'
PREFIX = {'ko': '/', 'en': '/en/', 'es': '/es/', 'pt-BR': '/pt-br/'}
DOCS = ['privacy', 'terms', 'support', 'delete-account']
CONTENT = {'ko': 'ko', 'en': 'en', 'es': 'es', 'pt-BR': 'pt-br'}
# 2027 Word Card (SEL-1340), written by tools/build_word_card.py through tools/build.py.
WORD_CARD = {l: p + 'word-card/' for l, p in PREFIX.items()}
WORD_CARD_DATA = ['ko', 'en', 'es', 'pt-br']


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path, self.tags, self.scripts, self._script = path, [], [], None
        file = ROOT / path.lstrip('/')
        if file.is_dir():
            file = file / 'index.html'
        self.source = file.read_text()
        self.feed(self.source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == 'script':
            self._script = [attrs, '']

    def handle_data(self, data):
        if self._script is not None:
            self._script[1] += data

    def handle_endtag(self, tag):
        if tag == 'script' and self._script is not None:
            self.scripts.append(self._script)
            self._script = None

    def attrs(self, tag, **where):
        return [a for t, a in self.tags if t == tag and all(a.get(k) == v for k, v in where.items())]


def all_pages():
    pages = ['/app/', '/404.html', *WORD_CARD.values()]
    for prefix in PREFIX.values():
        pages.append(prefix)
        pages += [f'{prefix}{doc}/' for doc in DOCS]
    return pages


class SiteTests(unittest.TestCase):
    def test_committed_pages_match_the_build(self):
        subprocess.run([sys.executable, 'tools/build.py'], cwd=ROOT, check=True, capture_output=True)
        changed = subprocess.run(['git', 'status', '--porcelain', '--', '.', ':!tools', ':!tests', ':!content'],
                                 cwd=ROOT, capture_output=True, text=True).stdout
        self.assertEqual(changed, '', 'Run tools/build.py and commit its output')

    def test_every_language_page_names_itself_and_its_alternates(self):
        for suffix in ['', *[d + '/' for d in DOCS]]:
            for lang, prefix in PREFIX.items():
                path = prefix + suffix
                with self.subTest(path=path):
                    page = Page(path)
                    self.assertEqual(page.attrs('html')[0]['lang'], lang)
                    self.assertEqual(page.attrs('link', rel='canonical')[0]['href'], ORIGIN + path)
                    alternates = {a['hreflang']: a['href'] for a in page.attrs('link', rel='alternate')}
                    want = {l: ORIGIN + p + suffix for l, p in PREFIX.items()}
                    self.assertEqual(alternates, {**want, 'x-default': ORIGIN + '/' + suffix})
                    anchors = {a.get('href') for a in page.attrs('a')}
                    for other in PREFIX.values():
                        self.assertIn(other + suffix, anchors, 'needs a crawlable language link')
                    self.assertTrue(page.attrs('meta', name='description')[0]['content'])

    def test_internal_links_and_assets_resolve(self):
        for path in all_pages():
            page = Page(path)
            for tag, attrs in page.tags:
                for key in ('href', 'src'):
                    url = attrs.get(key, '')
                    parsed = urlsplit(url)
                    if not url or parsed.scheme or parsed.netloc or not parsed.path:
                        continue
                    with self.subTest(path=path, url=url):
                        self.assertTrue(parsed.path.startswith('/'), 'use root-relative URLs')
                        target = ROOT / unquote(parsed.path).lstrip('/')
                        if target.is_dir():
                            target = target / 'index.html'
                        self.assertTrue(target.is_file(), f'broken {tag} {key}')
                        if parsed.fragment and target.suffix == '.html':
                            self.assertIn(f'id="{unquote(parsed.fragment)}"', target.read_text())

    def test_landing_pages_link_both_stores_and_describe_the_app(self):
        for path in PREFIX.values():
            with self.subTest(path=path):
                page = Page(path)
                hrefs = [a.get('href', '') for a in page.attrs('a')]
                self.assertTrue(any('apps.apple.com' in h and 'id6779875313' in h for h in hrefs))
                self.assertTrue(any('play.google.com' in h and 'id=com.studio_hevv.selah' in h for h in hrefs))
                self.assertIn('mailto:contact@studio-hevv.com', hrefs)
                schemas = [json.loads(body) for attrs, body in page.scripts if attrs.get('type') == 'application/ld+json']
                app = next(s for s in schemas if s['@type'] == 'MobileApplication')
                for key in ('installUrl', 'downloadUrl'):
                    self.assertTrue(any('apps.apple.com' in u for u in app[key]))
                    self.assertTrue(any('play.google.com' in u for u in app[key]))
                self.assertTrue(any(s['@type'] == 'FAQPage' for s in schemas))

    def test_documents_are_published_exactly_as_written(self):
        """The build may only add ids to <h2>; every other byte of a document body is the author's."""
        for lang, prefix in PREFIX.items():
            for doc in DOCS:
                with self.subTest(lang=lang, doc=doc):
                    source = (ROOT / 'content' / CONTENT[lang] / f'{doc}.html').read_text()
                    built = Page(f'{prefix}{doc}/').source
                    body = built.split(f'<!-- content/{CONTENT[lang]}/{doc}.html -->', 1)[1].split('<div class="doc-links">', 1)[0]
                    body = re.sub(r'<h2 id="section-\d+"', '<h2', body)
                    strip = lambda text: [line.strip() for line in text.strip().split('\n')]
                    self.assertEqual(strip(body), strip(source))

    def test_share_download_page_stays_out_of_search_and_tags_both_stores(self):
        page = Page('/app/')
        self.assertEqual(page.attrs('meta', name='robots')[0]['content'], 'noindex')
        self.assertIn('ct=share-note-image', page.attrs('a', id='ios')[0]['href'])
        self.assertIn('utm_source%3Dshare', page.attrs('a', id='android')[0]['href'])
        self.assertNotIn('/app/', (ROOT / 'sitemap.xml').read_text())

    def test_word_card_pages_name_themselves_and_their_alternates(self):
        for lang, path in WORD_CARD.items():
            with self.subTest(path=path):
                page = Page(path)
                self.assertEqual(page.attrs('html')[0]['lang'], lang)
                self.assertEqual(page.attrs('link', rel='canonical')[0]['href'], ORIGIN + path)
                alternates = {a['hreflang']: a['href'] for a in page.attrs('link', rel='alternate')}
                self.assertEqual(alternates, {**{l: ORIGIN + p for l, p in WORD_CARD.items()}, 'x-default': ORIGIN + '/word-card/'})
                anchors = {a.get('href') for a in page.attrs('a')}
                self.assertTrue(set(WORD_CARD.values()) <= anchors, 'needs crawlable language links')
                self.assertTrue(page.attrs('meta', name='description')[0]['content'])

    def test_word_card_has_its_own_preview_per_language_and_tags_both_stores(self):
        titles = set()
        for path in WORD_CARD.values():
            with self.subTest(path=path):
                page = Page(path)
                titles.add(page.attrs('meta', property='og:title')[0]['content'])
                self.assertEqual(page.attrs('meta', property='og:url')[0]['content'], ORIGIN + path)
                image = page.attrs('meta', property='og:image')[0]['content']
                self.assertTrue(image.startswith(ORIGIN + '/'))
                self.assertTrue((ROOT / urlsplit(image).path.lstrip('/')).is_file())
                self.assertIn('ct=wordcard-2027', page.attrs('a', id='storeIos')[0]['href'])
                self.assertIn('utm_campaign%3Dwordcard-2027', page.attrs('a', id='storeAndroid')[0]['href'])
                # owner 2026-12-13: the install sheet has no "how to record after installing" line
                self.assertNotIn('howto', page.source)
                # riley (item 135): video save is app-only; the result points there and opens the install sheet
                self.assertTrue(page.attrs('p', id='videoHint') and page.attrs('button', id='videoHintApp'))
        self.assertEqual(len(titles), len(WORD_CARD))
        self.assertNotIn('word-card', (ROOT / 'sitemap.xml').read_text())

    def test_word_card_verses_are_the_same_541_in_every_language(self):
        rows = {}
        for name in WORD_CARD_DATA:
            data = json.loads((ROOT / 'assets' / 'word-card' / 'data' / f'{name}.json').read_text())
            self.assertEqual(len(data['books']), 66)
            self.assertTrue(all(r[5].strip() and not r[5].startswith('¶') and '¶' not in r[5] for r in data['verses']))
            rows[name] = [tuple(r[:5]) + tuple(r[6:]) for r in data['verses']]
        self.assertEqual(len(rows['ko']), 541)
        self.assertTrue(all(r == rows['ko'] for r in rows.values()))

    def test_word_card_ranges_are_two_or_three_verses_and_no_verse_is_drawn_twice(self):
        # A range row has a 7th item, its end verse; its text is the verses joined with one space.
        data = json.loads((ROOT / 'assets' / 'word-card' / 'data' / 'ko.json').read_text())
        ranges = [r for r in data['verses'] if len(r) > 6]
        self.assertEqual(len(ranges), 9)
        self.assertTrue(all(r[2] < r[6] <= r[2] + 2 for r in ranges))
        self.assertIn([52, 5, 16, 5, 28, '항상 기뻐하라 쉬지 말고 기도하라 범사에 감사하라 이는 그리스도 예수 안에서 너희를 향하신 하나님의 뜻이니라', 18], ranges)
        places = [(r[0], r[1], v) for r in data['verses'] for v in range(r[2], (r[6] if len(r) > 6 else r[2]) + 1)]
        self.assertEqual(len(places), len(set(places)))

    def test_word_card_retired_verses_still_open_but_are_never_drawn(self):
        # A card received before a verse left the list is stored as {b, c, v} and must keep opening.
        key = lambda r: (r[0], r[1], r[2], r[6] if len(r) > 6 else r[2])
        retired = {}
        for name in WORD_CARD_DATA:
            data = json.loads((ROOT / 'assets' / 'word-card' / 'data' / f'{name}.json').read_text())
            keys = [key(r) for r in data['retired']]
            self.assertTrue(all(r[5].strip() for r in data['retired']))
            self.assertFalse(set(keys) & {key(r) for r in data['verses']})
            retired[name] = keys
        self.assertIn((22, 2, 11, 11), retired['ko'])  # Song 2:11, removed in 1.12.1
        # Single verses a range took in (1.12.2) stay as lookup rows: a stored {b, c, v} is that one verse.
        for single in [(20, 3, 5, 5), (20, 3, 6, 6), (52, 5, 16, 16), (52, 5, 17, 17), (52, 5, 18, 18), (19, 139, 14, 14),
                       (19, 37, 3, 3), (19, 37, 4, 4), (19, 34, 8, 8)]:
            self.assertIn(single, retired['ko'])
        self.assertTrue(all(r == retired['ko'] for r in retired.values()))

    def test_word_card_test_reset_never_renders_on_the_public_site(self):
        js = (ROOT / 'assets' / 'word-card' / 'word-card.js').read_text()
        pattern = re.search(r'var LOCAL_HOST = /(.+)/;', js).group(1)
        self.assertIn('if (isLocalPreview) {', js)
        for host in ['localhost', '127.0.0.1', '192.168.0.12', '10.0.0.5']:
            self.assertTrue(re.fullmatch(pattern, host), host)
        for host in ['selah.studio-hevv.com', 'studio-hevv.com', 'localhost.evil.com', '192.168.0.1.example.com']:
            self.assertFalse(re.fullmatch(pattern, host), host)
        for path in WORD_CARD.values():
            self.assertNotIn('test-again', Page(path).source)

    def test_custom_domain_is_declared(self):
        self.assertEqual((ROOT / 'CNAME').read_text().strip(), 'selah.studio-hevv.com')


if __name__ == '__main__':
    unittest.main()
