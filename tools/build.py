#!/usr/bin/env python3
"""Build the static pages of selah.studio-hevv.com.

    python3 tools/build.py

Landing copy lives in tools/locales.py. Terms, privacy, support and account
deletion bodies live in content/<locale>/<doc>.html and are published as written:
this script only wraps them in the page shell and gives every <h2> an id.
Output is committed; GitHub Pages serves the repository root as is.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from locales import LOCALES, DOCS  # noqa: E402
import build_word_card  # noqa: E402

ORIGIN = 'https://selah.studio-hevv.com'
STUDIO = 'https://studio-hevv.com/'
EMAIL = 'contact@studio-hevv.com'
ASSET_VERSION = '1'
IOS_URL = 'https://apps.apple.com/app/apple-store/id6779875313?pt=128948450&ct=studio-hevv-selah&mt=8'
PLAY_URL = ('https://play.google.com/store/apps/details?id=com.studio_hevv.selah'
            '&referrer=utm_source%3Dstudio-hevv%26utm_campaign%3Dstudio-hevv-selah')
IOS_PLAIN = 'https://apps.apple.com/app/apple-store/id6779875313'
PLAY_PLAIN = 'https://play.google.com/store/apps/details?id=com.studio_hevv.selah'
FONT_CSS = ('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/'
            'pretendardvariable-dynamic-subset.min.css')

ORDER = ['ko', 'en', 'es', 'pt-BR']
PREFIX = {'ko': '/', 'en': '/en/', 'es': '/es/', 'pt-BR': '/pt-br/'}
CONTENT_DIR = {'ko': 'ko', 'en': 'en', 'es': 'es', 'pt-BR': 'pt-br'}
OG_LOCALE = {'ko': 'ko_KR', 'en': 'en_US', 'es': 'es_ES', 'pt-BR': 'pt_BR'}

e = html.escape


def mark(cls=''):
    name = 'mark' + (' ' + cls if cls else '')
    return (f'<svg class="{name}" viewBox="0 0 100 100" stroke-width="8" aria-hidden="true">'
            '<path pathLength="100" d="M0 50H100"/><path pathLength="100" d="M25 6.7 75 93.3"/>'
            '<path pathLength="100" d="M75 6.7 25 93.3"/></svg>')


WORDMARK = (
    '<svg class="wordmark" viewBox="138 666 742 221" role="img" aria-label="Selah">'
    '<path d="M262.5,728.8C260.8,710.7 245.3,700.2 222.5,700.2C198.6,700.2 184,711.9 184,727.6C184,745.4 202.7,752.7 '
    '220.2,756.8L240.1,762.1C271.6,769.4 301.9,786 301.9,822.8C301.9,859.8 272.7,885.2 222,885.2C172.6,885.2 '
    '141.7,861.6 140,819.8H177.3C179.1,842 197.7,852.8 221.7,852.8C246.8,852.8 264,840.6 264,822.5C264,805.8 '
    '248.5,798.8 225.8,793L201.8,786.9C167.1,777.8 145.5,760.3 145.5,730C145.5,692.6 178.8,667.8 223.1,667.8C268.1,667.8 '
    '298.4,693.2 299,728.8H262.5ZM402,885.2C354.1,885.2 325,853.4 325,803.8C325,754.8 354.7,721.5 400,721.5C438.8,721.5 '
    '472.3,745.7 472.3,801.5V813.1H361.7C362.2,840.1 378.1,856 402.3,856C418.6,856 429.7,849 434.4,839.7H470.9C464.1,867.1 '
    '438.8,885.2 402,885.2ZM362,787.8H436.7C436.4,766.2 422.1,750.4 400.5,750.4C378.1,750.4 363.2,767.5 362,787.8ZM538.6,670.7'
    'V882H501.2V670.7H538.6ZM566.9,837.4C566.9,801.8 596.3,791.3 625.8,789.5C636.7,788.8 659.5,787.5 666.4,787.2V774.6'
    'C666.4,758.9 656.2,749.8 637.8,749.8C621.1,749.8 610.9,757.4 608,768.8H572.1C574.7,741.9 599,721.5 638.6,721.5'
    'C668.7,721.5 703.4,733.8 703.4,776.1V882H667.8V860.1H666.7C659.7,873.5 644.8,885.2 620,885.2C589.6,885.2 566.9,868.6 '
    '566.9,837.4ZM602.8,837.1C602.8,850.8 613.8,857.8 629.6,857.8C652.1,857.8 666.7,842.9 666.7,825.1V812L631.6,814.3'
    'C613.8,815.8 602.8,823.1 602.8,837.1ZM775.8,789.2V882H738.4V670.7H774.9V750.4H777C784.3,732.6 799.4,721.5 823.9,721.5'
    'C856.9,721.5 878.5,742.8 878.5,781V882H841.4V786.9C841.4,765.3 829.8,753 810.2,753C790.1,753 775.8,766.2 775.8,789.2Z"/>'
    '</svg>')

I_CHEV = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 6l4.5 4.5L12.5 6"/></svg>'
I_CHEV_V = I_CHEV.replace('<svg', '<svg class="chev"')
I_CHEV_UP = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 10L8 5.5l4.5 4.5"/></svg>'
I_LEFT = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3.5L5.5 8l4.5 4.5"/></svg>'
I_RIGHT = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 3.5L10.5 8 6 12.5"/></svg>'
I_BACK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H5m6-6l-6 6 6 6"/></svg>'
I_CHECK = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 6.2l2.4 2.4 4.6-5"/></svg>'
I_ARROW = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 12L12 4M5.5 4H12v6.5"/></svg>'
I_MOON = '<svg class="i-moon" viewBox="0 0 20 20" aria-hidden="true"><path d="M16.5 11.6A6.8 6.8 0 018.4 3.5a6.8 6.8 0 108.1 8.1z"/></svg>'
I_SUN = ('<svg class="i-sun" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="3.4"/>'
         '<path d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M4.7 15.3l1.4-1.4M13.9 6.1l1.4-1.4"/></svg>')
SB_RIGHT = ('<svg viewBox="0 0 17 11" aria-hidden="true"><rect x="0" y="7" width="3" height="4" rx=".8"/><rect x="4.5" y="5" width="3" height="6" rx=".8"/>'
            '<rect x="9" y="2.5" width="3" height="8.5" rx=".8"/><rect x="13.5" y="0" width="3" height="11" rx=".8"/></svg>'
            '<svg viewBox="0 0 25 11" aria-hidden="true"><rect x="0" y="0" width="22" height="11" rx="3.2"/><rect x="23" y="3.5" width="2" height="4" rx="1"/></svg>')


def url(locale, path=''):
    return PREFIX[locale] + path


def head(locale, t, *, path, title, description, alternates, og_image, extra='', noindex=False):
    canonical = ORIGIN + path
    alt = ''.join(f'  <link rel="alternate" hreflang="{l}" href="{ORIGIN}{p}">\n' for l, p in alternates.items())
    if alternates:
        alt += f'  <link rel="alternate" hreflang="x-default" href="{ORIGIN}{alternates["ko"]}">\n'
    robots = '  <meta name="robots" content="noindex">\n' if noindex else ''
    return f'''<!doctype html>
<html lang="{locale}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
{robots}  <link rel="canonical" href="{canonical}">
{alt}  <meta name="theme-color" content="#F7F7F7" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#111111" media="(prefers-color-scheme: dark)">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Selah">
  <meta property="og:locale" content="{OG_LOCALE[locale]}">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{ORIGIN}{og_image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/assets/icons/selah-32.png" type="image/png" sizes="32x32">
  <link rel="apple-touch-icon" href="/assets/icons/selah-apple-touch.png">
  <script>(function(d){{d.className+=' js';try{{var t=localStorage.getItem('selah-theme');if(t==='dark'||t==='light')d.setAttribute('data-theme',t)}}catch(e){{}}}})(document.documentElement)</script>
  <link rel="stylesheet" href="/assets/site.css?v={ASSET_VERSION}">
  <link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
  <link rel="stylesheet" href="{FONT_CSS}" media="print" onload="this.media='all'">
  <noscript><link rel="stylesheet" href="{FONT_CSS}"></noscript>
  <script src="/assets/site.js?v={ASSET_VERSION}" defer></script>
{extra}</head>
'''


def lang_menu(locale, alternates):
    names = {l: LOCALES[l]['lang_name'] for l in ORDER}
    items = ''.join(
        f'<li><a href="{alternates[l]}" lang="{l}" hreflang="{l}"' + (' aria-current="page"' if l == locale else '')
        + f'>{names[l]}</a></li>' for l in ORDER)
    return (f'<details class="lang"><summary aria-label="{e(LOCALES[locale]["a11y_language"])}">'
            f'<span lang="{locale}">{names[locale]}</span>{I_CHEV}</summary><ul>{items}</ul></details>')


def header(locale, t, alternates, *, landing):
    home = url(locale)
    base = '' if landing else home
    nav = (f'<nav class="nav" aria-label="{e(t["a11y_nav"])}"><a href="{base}#features">{t["nav_features"]}</a>'
           f'<a href="{base}#pricing">{t["nav_pricing"]}</a><a href="{base}#faq">{t["nav_faq"]}</a></nav>')
    return f'''<body>
  <a class="skip" href="#main">{t["skip"]}</a>
  <header class="site-header">
    <div class="wrap">
      <a class="brand" href="{home}" aria-label="{e(t["a11y_home"])}">{mark()}{WORDMARK}</a>
      {nav}
      {lang_menu(locale, alternates)}
      <button class="icon-btn theme-toggle" type="button" data-theme-toggle aria-label="{e(t["a11y_theme"])}">{I_MOON}{I_SUN}</button>
      <a class="btn btn-sm" href="{base}#download">{t["cta_short"]}</a>
    </div>
  </header>
'''


def footer(locale, t, alternates):
    home = url(locale)
    langs = ''.join(
        f'<a href="{alternates[l]}" lang="{l}" hreflang="{l}"' + (' aria-current="page"' if l == locale else '')
        + f'>{LOCALES[l]["lang_name"]}</a>' for l in ORDER)
    return f'''  <footer class="site-footer">
    <div class="wrap">
      <div class="foot-top">
        <a class="brand" href="{home}" aria-label="{e(t["a11y_home"])}">{mark()}{WORDMARK}</a>
        <div class="foot-cols">
          <div><h2>{t["foot_app"]}</h2><ul>
            <li><a href="{home}#features">{t["nav_features"]}</a></li>
            <li><a href="{home}#pricing">{t["nav_pricing"]}</a></li>
            <li><a href="{home}#faq">{t["nav_faq"]}</a></li>
          </ul></div>
          <div><h2>{t["foot_help"]}</h2><ul>
            <li><a href="{url(locale, "terms/")}">{t["doc_terms"]}</a></li>
            <li><a href="{url(locale, "privacy/")}">{t["doc_privacy"]}</a></li>
            <li><a href="{url(locale, "support/")}">{t["doc_support"]}</a></li>
            <li><a href="{url(locale, "delete-account/")}">{t["doc_delete"]}</a></li>
          </ul></div>
          <div><h2>{t["foot_studio"]}</h2><ul>
            <li><a href="{STUDIO}">Studio HEVV</a></li>
            <li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
          </ul></div>
        </div>
      </div>
      <div class="foot-bottom">
        <span>© 2026 Studio HEVV</span>
        <nav aria-label="{e(t["a11y_language"])}">{langs}</nav>
      </div>
    </div>
  </footer>
</body>
</html>
'''


def store_buttons(t, *, large=True, placement='hero'):
    size = ' btn-lg' if large else ''
    return (f'<div class="stores">'
            f'<a class="btn{size}" data-store="ios" data-placement="{placement}" href="{e(IOS_URL)}" rel="noopener">{t["store_ios"]}{I_ARROW}</a>'
            f'<a class="btn{size}" data-store="play" data-placement="{placement}" href="{e(PLAY_URL)}" rel="noopener">{t["store_play"]}{I_ARROW}</a>'
            f'</div>')


def check(text, checked=False):
    return (f'<button class="check" type="button" role="checkbox" aria-checked="{"true" if checked else "false"}">'
            f'<span class="box">{I_CHECK}</span><span class="txt">{text}</span></button>')


def statusbar(time, with_mark=False):
    return (f'<div class="statusbar" aria-hidden="true"><span class="sb-left">{time}{mark() if with_mark else ""}</span>'
            f'<span class="sb-right">{SB_RIGHT}</span></div>')


# Sundays per month in 2026, how many have a note, and notes on other days (the app's
# store screenshot shows this very year: 27 of 52 Sundays, 10 other days).
GRASS = [(4, 3, 2), (4, 3, 1), (5, 5, 0), (4, 3, 3), (5, 5, 0), (4, 4, 2),
         (4, 4, 1), (5, 0, 1), (4, 0, 0), (4, 0, 0), (5, 0, 0), (4, 0, 0)]
BARS = [52, 30, 4, 100, 84, 64, 100, 34, 100, 66]


def grass(t):
    rows, n = [], 0
    for i, (sundays, done, other) in enumerate(GRASS):
        cells = ''
        for k in range(sundays):
            if k < done:
                cells += f'<i class="on" style="--d:{n * 28}ms"></i>'
                n += 1
            else:
                cells += '<i></i>'
        if other:
            cells += '<i class="sep"></i>'
            for _ in range(other):
                cells += f'<i class="etc" style="--d:{n * 28}ms"></i>'
                n += 1
        rows.append(f'<li><span class="m">{t["months"][i]}</span>{cells}</li>')
    return '<ul class="grass" aria-hidden="true">' + ''.join(rows) + '</ul>'


def landing(locale):
    t = LOCALES[locale]
    alternates = {l: PREFIX[l] for l in ORDER}
    path = PREFIX[locale]

    app_ld = {
        '@context': 'https://schema.org', '@type': 'MobileApplication', 'name': t['schema_name'],
        'url': ORIGIN + path, 'applicationCategory': 'LifestyleApplication', 'operatingSystem': 'iOS, iPadOS, Android',
        'image': ORIGIN + t['og_image'], 'description': t['description'],
        'downloadUrl': [IOS_PLAIN, PLAY_PLAIN], 'installUrl': [IOS_PLAIN, PLAY_PLAIN],
        'publisher': {'@type': 'Organization', 'name': 'Studio HEVV', 'url': STUDIO}, 'inLanguage': locale,
        'offers': [{'@type': 'Offer', 'url': IOS_PLAIN, 'price': 0, 'priceCurrency': 'USD'},
                   {'@type': 'Offer', 'url': PLAY_PLAIN, 'price': 0, 'priceCurrency': 'USD'}],
    }
    faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a, *_ in t['faq']]}
    extra = ''.join(f'  <script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>\n'
                    for d in (app_ld, faq_ld))

    out = head(locale, t, path=path, title=t['title'], description=t['description'], alternates=alternates,
               og_image=t['og_image'], extra=extra)
    out += header(locale, t, alternates, landing=True)

    eyebrow = '<i></i>'.join(f'<span>{x}</span>' for x in t['eyebrow'])
    points = lambda items: '<ul class="points">' + ''.join(f'<li>{mark()}<span>{p}</span></li>' for p in items) + '</ul>'
    verses = ''.join(
        f'<button class="verse" type="button" aria-pressed="{"true" if n in (2, 3, 4) else "false"}">'
        f'<span class="bul"></span><span class="num">{n}</span><span>{e(v)}</span>{I_CHEV_V}</button>'
        for n, v in enumerate(t['verses'], 1))
    bars = ''.join(f'<i style="--h:{h}%;--d:{i * 45}ms"></i>' for i, h in enumerate(BARS))
    faq = ''.join(
        f'<details{" open" if i == 0 else ""}><summary>{e(q)}</summary><p>{e(a)}'
        + (f' <a class="muted" href="{url(locale, link[0])}" style="text-decoration:underline;text-underline-offset:3px">{link[1]}</a>' if link else '')
        + '</p></details>'
        for i, (q, a, link) in enumerate(t['faq']))
    steps = ''.join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in t['guide_steps'])
    f = t['features']

    out += f'''  <main id="main">
    <section class="hero">
      <div class="wrap hero-grid">
        <div class="hero-copy">
          <p class="eyebrow">{eyebrow}</p>
          <h1 class="display">{t["h1"]}</h1>
          <p class="lead">{t["lead"]}</p>
          {store_buttons(t)}
          <p class="hero-note">{t["hero_note"]}</p>
        </div>
        <div class="hero-art" aria-hidden="true">
          {mark("mark-hero")}
          <div class="screen t-dark">
            {statusbar("11:08", True)}
            <div class="appbar">{I_BACK}<b>{t["ui_save"]}</b></div>
            <div class="worship-row"><span class="dot"></span><span class="w-label">WORSHIP</span><span class="w-time" data-timer="510">08:30</span><span class="w-away">{t["ui_away"]}</span></div>
            <div class="field"><div class="field-label">{t["ui_info"]}{I_CHEV}</div><div class="field-value">{t["ui_info_value"]}</div></div>
            <div class="editor">
              <div class="field-label">{t["ui_note"]}</div>
              <div class="chip-line">+&nbsp; {t["ui_find"]}</div>
              <p class="typed" data-typed="{e(t["ui_typed"])}"><span class="typed-text">{e(t["ui_typed"])}</span><span class="caret"></span></p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="meaning" aria-label="{e(t["meaning_label"])}">
      <dl class="wrap">
        <dt>{t["meaning_term"]} <span lang="he" dir="rtl">סֶלָה</span></dt>
        <dd>{t["meaning"]}</dd>
      </dl>
    </section>

    <section class="statement">
      <div class="wrap"><p class="reveal">{t["statement"]}</p></div>
    </section>

    <div class="features" id="features">
      <section class="feature" aria-labelledby="f1">
        <div class="wrap">
          <div class="feature-copy reveal">
            <span class="idx">01</span>
            <h2 class="h2" id="f1">{f[0]["h"]}</h2>
            <p class="lead">{f[0]["p"]}</p>
            {points(f[0]["points"])}
          </div>
          <div class="feature-art reveal">
            <div class="panel panel-pad">
              <p class="note-meta">{t["ui_date"]}</p>
              <p class="note-title">{t["ui_title"]}</p>
              <p class="note-ref">{t["ui_ref"]} {I_CHEV} <span>· {t["ui_preacher"]}</span></p>
              <hr class="hr">
              <p>{t["ui_summary"]}</p>
              <blockquote class="quote"><small>{t["ui_thought_label"]}</small>{t["ui_thought"]}</blockquote>
              <hr class="hr">
              <p class="label">{t["ui_actions"]}</p>
              <div class="checks">{check(t["ui_action_1"], True)}{check(t["ui_action_2"])}</div>
            </div>
          </div>
        </div>
      </section>

      <section class="feature flip" aria-labelledby="f2">
        <div class="wrap">
          <div class="feature-copy reveal">
            <span class="idx">02</span>
            <h2 class="h2" id="f2">{f[1]["h"]}</h2>
            <p class="lead">{f[1]["p"]}</p>
            {points(f[1]["points"])}
          </div>
          <div class="feature-art reveal">
            <div class="panel panel-bg" data-bible>
              <div class="bible-head"><span class="back">{I_BACK}</span>{t["ui_chapter"]}</div>
              <div class="verses" role="group" aria-label="{e(t["ui_chapter"])}">{verses}</div>
              <div class="bible-foot"><span>{t["ui_tap"]}</span><span class="pill">{t["ui_quoted"]}&nbsp;<span data-count>3</span></span></div>
            </div>
            <p class="credit">{t["bible_credit"]}</p>
          </div>
        </div>
      </section>

      <section class="feature" aria-labelledby="f3">
        <div class="wrap">
          <div class="feature-copy reveal">
            <span class="idx">03</span>
            <h2 class="h2" id="f3">{f[2]["h"]}</h2>
            <p class="lead">{f[2]["p"]}</p>
            {points(f[2]["points"])}
          </div>
          <div class="feature-art reveal">
            <div class="stack">
              <div class="panel panel-pad" role="img" aria-label="{e(t["ui_grass_alt"])}">
                <div class="grass-head">{t["ui_grass_head"]}<span>{I_LEFT}{I_RIGHT}</span></div>
                {grass(t)}
                <div class="legend"><span><i></i>{t["ui_sundays"]} 27/52</span><span><i></i>{t["ui_other"]} 10</span></div>
              </div>
              <div class="panel panel-bg" aria-hidden="true">
                <div class="tabs"><span>{t["ui_tab_mine"]}</span><span>{t["ui_tab_all"]}</span></div>
                <div class="tree">
                  <div class="book">{t["ui_book"]} {I_CHEV_UP}</div>
                  <div class="chap">{t["ui_chap"]} {I_CHEV}</div>
                  <div class="card"><b>{t["ui_ref"]}</b>{t["ui_card_meta"]}<br>{t["ui_title"]}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="feature flip" aria-labelledby="f4">
        <div class="wrap">
          <div class="feature-copy reveal">
            <span class="idx">04</span>
            <h2 class="h2" id="f4">{f[3]["h"]}</h2>
            <p class="lead">{f[3]["p"]}</p>
            {points(f[3]["points"])}
          </div>
          <div class="feature-art reveal">
            <div class="panel panel-bg panel-pad t-dark" aria-hidden="true">
              <p class="label">{t["ui_focus_label"]}</p>
              <div class="focus-nums">
                <div><b>28:00</b><small>{t["ui_focus_time"]}</small></div>
                <div><b>{t["ui_focus_score"]}</b><small>{t["ui_focus_score_label"]}</small></div>
                <div><b>0</b><small>{t["ui_focus_away"]}</small></div>
              </div>
              <hr class="hr">
              <p class="label">{t["ui_focus_chart"]}</p>
              <div class="bars">{bars}</div>
            </div>
          </div>
        </div>
      </section>

      <section class="feature" aria-labelledby="f5">
        <div class="wrap">
          <div class="feature-copy reveal">
            <span class="idx">05</span>
            <h2 class="h2" id="f5">{f[4]["h"]}</h2>
            <p class="lead">{f[4]["p"]}</p>
            {points(f[4]["points"])}
          </div>
          <div class="feature-art reveal">
            <div class="wallpaper">
              <span class="wp-date" aria-hidden="true">{t["ui_wp_date"]}</span>
              <div class="widget">
                <h3>{mark()}{t["ui_actions"]}</h3>
                {check(t["ui_action_1"])}{check(t["ui_action_2"])}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="feature flip" aria-labelledby="f6">
        <div class="wrap">
          <div class="feature-copy reveal">
            <span class="idx">06</span>
            <h2 class="h2" id="f6">{f[5]["h"]}</h2>
            <p class="lead">{f[5]["p"]}</p>
            {points(f[5]["points"])}
          </div>
          <div class="feature-art reveal">
            <div class="sync" aria-hidden="true">
              <div class="dev phone"><div class="glass">{mark()}<b></b><i></i><i></i><i></i><u></u></div>iPhone</div>
              <div class="dev tablet"><div class="glass">{mark()}<b></b><i></i><i></i><i></i><u></u></div>iPad</div>
              <div class="dev phone"><div class="glass">{mark()}<b></b><i></i><i></i><i></i><u></u></div>Android</div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <section class="section" aria-labelledby="trust">
      <div class="wrap">
        <div class="section-head reveal">
          <h2 class="h2" id="trust">{t["trust_h"]}</h2>
          <p class="lead">{t["trust_p"]}</p>
        </div>
        <div class="cells reveal">
          {"".join(f'<div class="cell"><span class="num">0{i}</span><h3 class="h3">{a}</h3><p>{b}</p></div>' for i, (a, b) in enumerate(t["trust"], 1))}
        </div>
        <p class="reveal" style="margin-top:28px"><a class="btn btn-line" href="{url(locale, "privacy/")}">{t["trust_link"]}</a></p>
      </div>
    </section>

    <section class="section band" id="pricing" aria-labelledby="pricing-h">
      <div class="wrap">
        <div class="section-head reveal">
          <h2 class="h2" id="pricing-h">{t["pricing_h"]}</h2>
          <p class="lead">{t["pricing_p"]}</p>
        </div>
        <div class="cells two reveal">
          <div class="cell"><span class="num">{t["price_free_label"]}</span><p class="price">{t["price_free"]}</p><p>{t["price_free_p"]}</p></div>
          <div class="cell"><span class="num">{t["price_paid_label"]}</span><p class="price">{t["price_paid"]}</p><p>{t["price_paid_p"]}</p>
            <div class="tag-row">{"".join(f'<span class="tag">{x}</span>' for x in t["plans"])}</div></div>
        </div>
      </div>
    </section>

    <section class="section" id="faq" aria-labelledby="faq-h">
      <div class="wrap split">
        <div class="reveal"><h2 class="h2" id="faq-h">{t["faq_h"]}</h2></div>
        <div class="faq reveal">{faq}</div>
      </div>
    </section>

    <section class="section" id="sermon-notes-guide" aria-labelledby="guide-h" style="border-top:1px solid var(--border)">
      <div class="wrap split">
        <div class="reveal"><h2 class="h2" id="guide-h">{t["guide_h"]}</h2></div>
        <div class="prose reveal">
          <p>{t["guide_p1"]}</p>
          <ol class="steps">{steps}</ol>
          <p>{t["guide_p2"]}</p>
        </div>
      </div>
    </section>

    <section class="download band" id="download" aria-labelledby="download-h">
      <div class="wrap">
        <div class="download-copy reveal">
          <h2 class="display" id="download-h" style="font-size:clamp(2.4rem,1.2rem + 5.6vw,5rem)">{t["download_h"]}</h2>
          <p class="lead">{t["download_p"]}</p>
          {store_buttons(t, placement="footer")}
          <div class="qr-row">
            <div class="qr"><img src="/assets/qr/app-store.svg" alt="{e(t["qr_ios_alt"])}" width="112" height="112" loading="lazy">{t["qr_ios"]}</div>
            <div class="qr"><img src="/assets/qr/google-play.svg" alt="{e(t["qr_play_alt"])}" width="112" height="112" loading="lazy">{t["qr_play"]}</div>
          </div>
        </div>
        {mark("mark-xl")}
      </div>
    </section>
  </main>
'''
    out += footer(locale, t, alternates)
    write(path, out)


def doc_page(locale, doc):
    t = LOCALES[locale]
    meta = DOCS[doc][locale]
    alternates = {l: PREFIX[l] + doc + '/' for l in ORDER}
    path = alternates[locale]
    body = (ROOT / 'content' / CONTENT_DIR[locale] / f'{doc}.html').read_text()

    toc, count = [], 0

    def give_id(match):
        nonlocal count
        count += 1
        attrs, inner = match.group(1), match.group(2)
        found = re.search(r'\bid="([^"]+)"', attrs)
        ident = found.group(1) if found else f'section-{count}'
        toc.append((ident, re.sub(r'<[^>]+>', '', inner)))
        return match.group(0) if found else f'<h2 id="{ident}"{attrs}>{inner}</h2>'

    body = re.sub(r'<h2([^>]*)>(.*?)</h2>', give_id, body, flags=re.S)
    has_nav = doc in ('privacy', 'terms')
    nav = ''
    if has_nav:
        nav = (f'<nav class="doc-nav" aria-label="{e(t["doc_toc"])}"><h2>{t["doc_toc"]}</h2>'
               + ''.join(f'<a href="#{i}">{label}</a>' for i, label in toc) + '</nav>')
    others = [d for d in ('terms', 'privacy', 'support', 'delete-account') if d != doc]
    labels = {'terms': t['doc_terms'], 'privacy': t['doc_privacy'], 'support': t['doc_support'], 'delete-account': t['doc_delete']}
    links = ''.join(f'<a class="btn btn-sm btn-line" href="{url(locale, d + "/")}">{labels[d]}</a>' for d in others)
    indented = '\n'.join(('          ' + line) if line else '' for line in body.rstrip('\n').split('\n'))

    out = head(locale, t, path=path, title=meta['title'], description=meta['description'], alternates=alternates,
               og_image=t['og_image'])
    out += header(locale, t, alternates, landing=False)
    out += f'''  <main id="main">
    <div class="wrap doc-layout{" has-nav" if has_nav else ""}">
      {nav}
      <article class="doc">
        <a class="doc-kicker" href="{url(locale)}">{I_LEFT}{t["doc_back"]}</a>
        <!-- content/{CONTENT_DIR[locale]}/{doc}.html -->
{indented}
        <div class="doc-links">{links}</div>
      </article>
    </div>
  </main>
'''
    out += footer(locale, t, alternates)
    write(path, out)


def app_page():
    """Download page that shared note images link to (was studio-hevv.com/selah/app)."""
    t = LOCALES['ko']
    copy = {l: {k: LOCALES[l][k] for k in ('app_title', 'app_lead', 'store_ios', 'store_play', 'app_more')}
            | {'home': PREFIX[l]} for l in ('en', 'es', 'pt-BR')}
    copy['pt'] = copy.pop('pt-BR')
    ios = 'https://apps.apple.com/app/apple-store/id6779875313?pt=128948450&ct=share-note-image&mt=8'
    play = ('https://play.google.com/store/apps/details?id=com.studio_hevv.selah'
            '&referrer=utm_source%3Dshare%26utm_medium%3Dnote_image%26utm_campaign%3Dshare-note-image')
    out = head('ko', t, path='/app/', title=t['app_title'], description=t['app_lead'], alternates={},
               og_image=t['og_image'], noindex=True)
    out += f'''<body>
  <main id="main" class="wrap gate">
    <div class="gate-inner">
      {mark()}
      <h1 data-i18n="app_title">{t["app_title"]}</h1>
      <p class="lead" data-i18n="app_lead">{t["app_lead"]}</p>
      <div class="stores">
        <a class="btn btn-lg" id="ios" data-store="ios" href="{e(ios)}"><span data-i18n="store_ios">{t["store_ios"]}</span>{I_ARROW}</a>
        <a class="btn btn-lg" id="android" data-store="play" href="{e(play)}"><span data-i18n="store_play">{t["store_play"]}</span>{I_ARROW}</a>
      </div>
      <a class="text-link" id="more" href="/" data-i18n="app_more">{t["app_more"]}</a>
    </div>
  </main>
  <script>
    (function () {{
      // Shared note images link here. ?src=<campaign> (letters, digits, '-', up to 30) replaces the
      // default campaign so later share surfaces are counted separately.
      var campaign = 'share-note-image';
      var src = new URLSearchParams(location.search).get('src');
      if (src && /^[a-z0-9-]{{1,30}}$/i.test(src)) campaign = 'share-' + src.toLowerCase();
      document.getElementById('ios').href =
        'https://apps.apple.com/app/apple-store/id6779875313?pt=128948450&ct=' + campaign + '&mt=8';
      document.getElementById('android').href =
        'https://play.google.com/store/apps/details?id=com.studio_hevv.selah&referrer=' +
        encodeURIComponent('utm_source=share&utm_medium=note_image&utm_campaign=' + campaign);

      var copy = {json.dumps(copy, ensure_ascii=False)};
      var lang = (navigator.language || 'ko').toLowerCase().slice(0, 2);
      var t = copy[lang];
      if (t) {{
        document.documentElement.lang = lang === 'pt' ? 'pt-BR' : lang;
        document.title = t.app_title;
        document.querySelectorAll('[data-i18n]').forEach(function (el) {{ el.textContent = t[el.getAttribute('data-i18n')]; }});
        document.getElementById('more').href = t.home;
      }}
    }})();
  </script>
</body>
</html>
'''
    write('/app/', out)


def not_found():
    t = LOCALES['ko']
    out = head('ko', t, path='/404.html', title='페이지를 찾을 수 없어요 — 셀라 Selah',
               description='찾으시는 페이지가 없어요.', alternates={}, og_image=t['og_image'], noindex=True)
    out += f'''<body>
  <main id="main" class="wrap gate">
    <div class="gate-inner">
      {mark()}
      <h1>페이지를 찾을 수 없어요</h1>
      <p class="lead">주소가 바뀌었거나 없는 페이지예요.<br><span lang="en">This page doesn’t exist.</span></p>
      <div class="stores">
        <a class="btn btn-lg" href="/">셀라 홈으로</a>
        <a class="btn btn-lg btn-line" href="/en/" lang="en">Selah home</a>
      </div>
    </div>
  </main>
</body>
</html>
'''
    (ROOT / '404.html').write_text(out)


PAGES = []


def write(path, text):
    target = ROOT / path.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    PAGES.append(path)


def sitemap():
    urls = ''.join(f'  <url><loc>{ORIGIN}{p}</loc></url>\n' for p in PAGES if p != '/app/')
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + urls + '</urlset>\n')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\n')


def main():
    for locale in ORDER:
        landing(locale)
        for doc in DOCS:
            doc_page(locale, doc)
    app_page()
    not_found()
    build_word_card.write_pages()  # 2027 Word Card (SEL-1340); kept out of the sitemap like /app/
    sitemap()
    print(f'built {len(PAGES)} pages')


if __name__ == '__main__':
    main()
