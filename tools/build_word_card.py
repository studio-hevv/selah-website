#!/usr/bin/env python3
"""Write the Selah 2027 Word Card web pages (SEL-1340) for ko, en, es and pt-BR.

`python3 tools/build.py` writes the pages (it calls write_pages()). Rebuild the verse data or QR codes with

    python3 tools/build_word_card.py --bible-dir <selah repo>/common/bible [--qr]

Outputs (commit them):
  word-card/, en/word-card/, es/word-card/, pt-br/word-card/   one static shell per language (own OG tags)
  assets/word-card/data/<lang>.json              the 541 passages of word-card-verses.csv in that
                                                  language's default translation (same mapping as
                                                  the app's BibleTranslation.defaultForLanguage). A row is
                                                  [book, chapter, verse, chapters, verses, text]; a range of two
                                                  or three verses (the CSV's end_verse) has a 7th item, its end
                                                  verse, and its text is the verses joined with one space,
                                                  plus `retired`: verses that left the list after the page
                                                  went public (tools/word-card-retired.csv). They are never
                                                  drawn, but a card someone already received still opens.

The verse list is the app's list (selah repo common/bible/word-card-verses.csv); never edit the
JSON by hand. The store QR in the install sheet (computers) needs `uvx segno` (run with --qr; skipped otherwise and
the existing SVGs are kept).
"""
import argparse
import csv
import json
import sqlite3
import subprocess
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets' / 'word-card'
ORIGIN = 'https://selah.studio-hevv.com'
BASE = '/assets/word-card/'
ASSET_VERSION = '20261218d'
YEAR = '2027'

# lang -> (html lang, page path, og:locale, translation db, books.csv name column)
LOCALES = {
    'ko': ('ko', '/word-card/', 'ko_KR', 'krv', 'ko_name'),
    'en': ('en', '/en/word-card/', 'en_US', 'web', 'en_name'),
    'es': ('es', '/es/word-card/', 'es_ES', 'rvr1909', 'es_name'),
    'pt-br': ('pt-BR', '/pt-br/word-card/', 'pt_BR', 'blivre', 'pt_BR_name'),
}
OWN_NAME = {'ko': '한국어', 'en': 'English', 'es': 'Español', 'pt-br': 'Português'}

# Attribution the translation's licence requires (selah repo common/bible/LICENSES.md).
# Only translations whose licence requires a credit get one (F-word-card-save-share); WEB and
# RVR1909 are public domain with no required credit, so en and es have none.
ATTRIBUTION = {
    'ko': {
        'page': '성경전서 개역한글판 © 대한성서공회(1961)',
        # short form for the image (owner 2026-12-13); the page keeps the full form above
        'image': '개역한글 © 대한성서공회',
    },
    'pt-br': {
        # BibleTranslation.BLIVRE.license, word for word.
        'page': 'CC BY 4.0 — Todas as Escrituras em português citadas são da Bíblia Livre (BLIVRE), '
                'Copyright © Diego Santos, Mario Sérgio, e Marco Teles, '
                'http://sites.google.com/site/biblialivre/ - fevereiro de 2018. '
                'https://creativecommons.org/licenses/by/4.0/br/',
        # LICENSES.md allows the short name "BLIVRE" where space is short, always with the version date;
        # CC BY 4.0 §3.a.1.A.iv needs the licence URI, which the image travels without the page.
        # Image: author, version date, licence name and URI (CC BY 4.0 §3.a.1), two lines at most.
        'image': 'Bíblia Livre (BLIVRE) © Diego Santos, Mario Sérgio, e Marco Teles, fevereiro de 2018 · '
                 'CC BY 4.0 https://creativecommons.org/licenses/by/4.0/br/',
    },
}

# Wording: selah repo .artifacts/word-card-copy.md "웹 문구" (draft) with the owner's decisions
# ("Word Card" capitalised, es/pt "para {year}"). Keys marked "agent" are not in the draft and were
# added for this page (listed in the PR).
COPY = {
    'ko': {
        'page_title': f'{YEAR}년 말씀 카드 받기 · 셀라',
        'og_title': f'{YEAR}년 말씀 카드 받기 · 셀라',
        'description': f'이름을 쓰고 {YEAR}년 한 해 동안 붙들 말씀을 받아요.',
        'title_before': '', 'title_after': f'님의 {YEAR}년 말씀 카드',
        'name_placeholder': '이름',
        'intro': '한 해 동안 붙들 주님의 말씀 한 구절을 받아 보세요',
        'receive': '말씀 받기',
        'card_title_name': f'{{name}}님의 {YEAR} 말씀 카드', 'card_title': f'{YEAR} 말씀 카드',
        'save': '저장', 'share': '공유', 'keep': '이 말씀 1년 동안 간직하기',
        'sheet_app_name': '셀라 Selah', 'sheet_app_subtitle': '예배 말씀 노트',
        'sheet_headline': ['나만의 설교 노트 셀라에서', '이 말씀을 1년 동안 간직해요'],
        'sheet_home_label': '셀라 홈',  # agent (Figma W3 label)
        'sheet_intro': '셀라는 들은 말씀을 기록하는 예배 노트예요.',
        'features': [['말씀 카드', '받은 말씀을 홈에 1년 동안'], ['예배 노트', '매주 설교를 차곡차곡 기록'],
                     ['성경 본문', '노트 옆에서 바로 펼쳐 보기'], ['다짐 위젯', '실천 다짐을 홈 화면에서']],
        'store_ios': 'App Store에서 무료로 받기', 'store_android': 'Google Play에서 무료로 받기',
        'close': '닫기',  # agent
        'store_qr': '폰 카메라로 QR을 찍으면 스토어가 열려요.',  # agent (PC sheet)
        'pc_note': '폰에서 셀라를 받아 이 말씀을 간직해요',  # owner 2026-12-13 (Windows and other computers)
        'share_text': f'{YEAR}년 말씀 카드를 받았어요. 앱 설치 없이 나만의 한 해 말씀을 받아 보세요.',
        'copied': '링크를 복사했어요',  # agent
        'save_hint': '이미지를 길게 눌러 사진에 저장하세요.',  # agent
        # save/share choice and video (app strings word_card_save_*, word_card_share_*, word_card_video_progress; SEL-1398 wording without the length)
        'save_image': '이미지로 저장', 'save_image_detail': '세로 9:16 · 사진 앱에 저장',
        'save_video': '영상으로 저장', 'save_video_detail': '받는 순간을 담은 영상',
        'share_sheet_title': '친구에게 공유', 'share_sheet_subtitle': f'친구도 앱 설치 없이 {YEAR}년의 말씀을 받을 수 있어요.',
        'share_image': '이미지로 보내기', 'share_image_detail': '카드 이미지와 받기 링크를 함께 보내요',
        'share_video': '영상으로 보내기', 'share_video_detail': '받는 순간을 담은 영상과 받기 링크',
        'video_progress': '영상을 만들고 있어요', 'video_ready': '영상이 준비됐어요',  # video_ready: agent
        'saved_video': '영상을 저장했어요.', 'save_failed': '저장하지 못했어요. 다시 시도해 주세요.', 'cancel': '취소',
        'video_hint': '영상 저장은 셀라 앱에서 할 수 있어요.', 'video_hint_link': '앱 받기',  # riley (item 135): shown only where the browser can't make the video
        'download': '이미지 내려받기',  # agent
        'name_hint': '이름은 2~10자로 써 주세요.',  # agent
        'image_alt': f'{YEAR} 말씀 카드 이미지',  # agent
        'stage_label': '셀라 마크',  # agent (aria)
        'bridge': '받은 말씀으로 하나뿐인 빛을 그리고 있어요', 'bridge_name': '{name}님에게 주신 말씀으로 하나뿐인 빛을 그리고 있어요', 'a11y_theme': '밝은 화면과 어두운 화면 바꾸기',
    },
    'en': {
        'page_title': f'Get Your {YEAR} Word Card · Selah',
        'og_title': f'Get Your {YEAR} Word Card · Selah',
        'description': f'Enter your name and get a verse to hold on to through {YEAR}.',
        'title_before': '', 'title_after': f"'s {YEAR} Word Card",
        'name_placeholder': 'Name',
        'intro': "Receive a verse of the Lord's word to hold on to all year",
        'receive': 'Get a Verse',
        'card_title_name': f"{{name}}'s {YEAR} Word Card", 'card_title': f'{YEAR} Word Card',
        'save': 'Save', 'share': 'Share', 'keep': 'Keep This Verse All Year',
        'sheet_app_name': 'Selah', 'sheet_app_subtitle': 'Sermon & Church Notes',
        'sheet_headline': ['Keep this verse all year', 'in Selah, your own sermon notes'],
        'sheet_home_label': 'Selah Home',
        'sheet_intro': 'Selah is a church notes app for writing down the messages you hear.',
        'features': [['Word Card', 'your verse on your home screen all year'],
                     ['Church notes', 'write down every sermon, week by week'],
                     ['Bible passages', 'open them right beside your notes'],
                     ['Commitment widget', 'your commitment on your home screen']],
        'store_ios': 'Get It Free on the App Store', 'store_android': 'Get It Free on Google Play',
        'close': 'Close',
        'store_qr': "Scan the QR code with your phone's camera to open the store.",
        'pc_note': 'Get Selah on your phone to keep this verse',
        'share_text': f'I got my {YEAR} Word Card. Get yours too, no app needed.',
        'copied': 'Link copied',
        'save_hint': 'Press and hold the image to save it.',
        'save_image': 'Save as image', 'save_image_detail': 'Portrait 9:16 · saved to Photos',
        'save_video': 'Save as video', 'save_video_detail': 'A video of the moment you got it',
        'share_sheet_title': 'Share with a friend', 'share_sheet_subtitle': f'Your friend can get their {YEAR} verse too, no app needed.',
        'share_image': 'Send as image', 'share_image_detail': 'Sends the card image with a link to get a verse',
        'share_video': 'Send as video', 'share_video_detail': 'The video with a link to get a verse',
        'video_progress': 'Making the video', 'video_ready': 'Your video is ready',
        'saved_video': 'Video saved', 'save_failed': "Couldn't save. Try again.", 'cancel': 'Cancel',
        'video_hint': 'To save as a video, use the Selah app.', 'video_hint_link': 'Get the App',  # riley (item 135): shown only where the browser can't make the video
        'download': 'Download Image',
        'name_hint': 'Use 2 to 10 characters for your name.',
        'image_alt': f'{YEAR} Word Card image',
        'stage_label': 'Selah mark',
        'bridge': 'Drawing a one-of-a-kind light from your verse', 'bridge_name': 'Drawing a one-of-a-kind light from the verse given to {name}', 'a11y_theme': 'Switch between light and dark',
    },
    'es': {
        'page_title': f'Recibe tu tarjeta de la Palabra para {YEAR} · Selah',
        'og_title': f'Recibe tu tarjeta de la Palabra para {YEAR} · Selah',
        'description': f'Escribe tu nombre y recibe un versículo al cual aferrarte durante {YEAR}.',
        'title_before': 'Tarjeta de la Palabra de ', 'title_after': f' para {YEAR}',
        'name_placeholder': 'Nombre',
        'intro': 'Recibe un versículo de la Palabra del Señor para aferrarte a él todo el año',
        'receive': 'Recibir un versículo',
        'card_title_name': f'Tarjeta de la Palabra de {{name}} para {YEAR}',
        'card_title': f'Tarjeta de la Palabra para {YEAR}',
        'save': 'Guardar', 'share': 'Compartir', 'keep': 'Guardar este versículo todo el año',
        'sheet_app_name': 'Selah', 'sheet_app_subtitle': 'Notas de Culto',
        'sheet_headline': ['Guarda este versículo todo el año', 'en Selah, tus notas de culto'],
        'sheet_home_label': 'Inicio de Selah',
        'sheet_intro': 'Selah es una app de notas de culto para escribir los mensajes que escuchas.',
        'features': [['Tarjeta de la Palabra', 'tu versículo en la pantalla de inicio todo el año'],
                     ['Notas de culto', 'escribe cada sermón, semana a semana'],
                     ['Pasajes bíblicos', 'ábrelos junto a tus notas'],
                     ['Widget de compromiso', 'tu compromiso en la pantalla de inicio']],
        'store_ios': 'Descárgala gratis en el App Store', 'store_android': 'Descárgala gratis en Google Play',
        'close': 'Cerrar',
        'store_qr': 'Escanea el código QR con la cámara de tu celular para abrir la tienda.',
        'pc_note': 'Descarga Selah en tu celular para guardar este versículo',
        'share_text': f'Recibí mi Tarjeta de la Palabra para {YEAR}. Recibe la tuya sin instalar nada.',
        'copied': 'Enlace copiado',
        'save_hint': 'Mantén presionada la imagen para guardarla.',
        'save_image': 'Guardar como imagen', 'save_image_detail': 'Vertical 9:16 · se guarda en Fotos',
        'save_video': 'Guardar como video', 'save_video_detail': 'Un video del momento en que la recibiste',
        'share_sheet_title': 'Compartir con un amigo', 'share_sheet_subtitle': f'Tu amigo también puede recibir su palabra para {YEAR} sin instalar ninguna app.',
        'share_image': 'Enviar como imagen', 'share_image_detail': 'Envía la imagen de la tarjeta con un enlace para recibir una palabra',
        'share_video': 'Enviar como video', 'share_video_detail': 'El video con un enlace para recibir una palabra',
        'video_progress': 'Creando el video', 'video_ready': 'Tu video está listo',
        'saved_video': 'Video guardado', 'save_failed': 'No se pudo guardar. Inténtalo de nuevo.', 'cancel': 'Cancelar',
        'video_hint': 'Para guardar como video, usa la app Selah.', 'video_hint_link': 'Descargar la app',  # riley (item 135): shown only where the browser can't make the video
        'download': 'Descargar imagen',
        'name_hint': 'Escribe un nombre de 2 a 10 caracteres.',
        'image_alt': f'Imagen de la tarjeta de la Palabra para {YEAR}',
        'stage_label': 'Marca de Selah',
        'bridge': 'Dibujando una luz única con tu versículo', 'bridge_name': 'Dibujando una luz única con el versículo para {name}', 'a11y_theme': 'Cambiar entre modo claro y oscuro',
    },
    'pt-br': {
        'page_title': f'Receba seu cartão da Palavra para {YEAR} · Selah',
        'og_title': f'Receba seu cartão da Palavra para {YEAR} · Selah',
        'description': f'Escreva seu nome e receba um versículo para se apegar durante {YEAR}.',
        'title_before': 'Cartão da Palavra de ', 'title_after': f' para {YEAR}',
        'name_placeholder': 'Nome',
        'intro': 'Receba um versículo da Palavra do Senhor para guardar no coração o ano inteiro',
        'receive': 'Receber um versículo',
        'card_title_name': f'Cartão da Palavra de {{name}} para {YEAR}',
        'card_title': f'Cartão da Palavra para {YEAR}',
        'save': 'Salvar', 'share': 'Compartilhar', 'keep': 'Guardar este versículo o ano todo',
        'sheet_app_name': 'Selah', 'sheet_app_subtitle': 'Notas de Culto',
        'sheet_headline': ['Guarde este versículo o ano todo', 'no Selah, suas notas de culto'],
        'sheet_home_label': 'Início do Selah',
        'sheet_intro': 'O Selah é um app de notas de culto para anotar as mensagens que você ouve.',
        'features': [['Cartão da Palavra', 'seu versículo na tela inicial o ano todo'],
                     ['Notas de culto', 'anote cada pregação, semana após semana'],
                     ['Passagens bíblicas', 'abra ao lado das suas notas'],
                     ['Widget de compromisso', 'seu compromisso na tela inicial']],
        'store_ios': 'Baixe grátis na App Store', 'store_android': 'Baixe grátis no Google Play',
        'close': 'Fechar',
        'store_qr': 'Aponte a câmera do celular para o código QR para abrir a loja.',
        'pc_note': 'Baixe o Selah no celular para guardar este versículo',
        'share_text': f'Recebi meu Cartão da Palavra para {YEAR}. Receba o seu sem instalar nada.',
        'copied': 'Link copiado',
        'save_hint': 'Toque e segure a imagem para salvá-la.',
        'save_image': 'Salvar como imagem', 'save_image_detail': 'Vertical 9:16 · salva no app Fotos',
        'save_video': 'Salvar como vídeo', 'save_video_detail': 'Um vídeo do momento em que você recebeu',
        'share_sheet_title': 'Compartilhar com um amigo', 'share_sheet_subtitle': f'Seu amigo também pode receber a palavra dele para {YEAR} sem instalar nenhum app.',
        'share_image': 'Enviar como imagem', 'share_image_detail': 'Envia a imagem do cartão com um link para receber uma palavra',
        'share_video': 'Enviar como vídeo', 'share_video_detail': 'O vídeo com um link para receber uma palavra',
        'video_progress': 'Criando o vídeo', 'video_ready': 'Seu vídeo está pronto',
        'saved_video': 'Vídeo salvo', 'save_failed': 'Não foi possível salvar. Tente novamente.', 'cancel': 'Cancelar',
        'video_hint': 'Para salvar como vídeo, use o app Selah.', 'video_hint_link': 'Baixar o app',  # riley (item 135): shown only where the browser can't make the video
        'download': 'Baixar imagem',
        'name_hint': 'Use de 2 a 10 caracteres no nome.',
        'image_alt': f'Imagem do cartão da Palavra para {YEAR}',
        'stage_label': 'Marca do Selah',
        'bridge': 'Desenhando uma luz única com o seu versículo', 'bridge_name': 'Desenhando uma luz única com o versículo para {name}', 'a11y_theme': 'Alternar entre modo claro e escuro',
    },
}


def url(lang):
    return ORIGIN + LOCALES[lang][1]


RETIRED_CSV = ROOT / 'tools' / 'word-card-retired.csv'


def build_data(bible_dir):
    verses = list(csv.DictReader(open(bible_dir / 'word-card-verses.csv', encoding='utf-8')))
    # A stored card is {b, c, v} (a range also has e, its end verse); the page reads its text from this data.
    # Keep removed verses as lookup-only rows so cards received before the list changed keep opening. A single
    # verse that a range took in (Prov 3:5 -> Prov 3:5-6) is retired too: the stored {b, c, v} without e is
    # that one verse, not the range.
    retired = list(csv.DictReader(open(RETIRED_CSV, encoding='utf-8')))
    end_of = lambda v: int(v.get('end_verse') or v['verse'])
    key = lambda v: (v['osis'], int(v['chapter']), int(v['verse']), end_of(v))
    overlap = {key(v) for v in verses} & {key(v) for v in retired}
    if overlap:
        raise SystemExit(f'{RETIRED_CSV.name}: back in the list, remove from retired: {sorted(overlap)}')
    books = list(csv.DictReader(open(bible_dir / 'books.csv', encoding='utf-8')))
    order = {b['osis']: int(b['order']) for b in books}
    # Chapter and verse counts drive the mark's arm lengths (F-word-card-mark). Take them from one
    # translation (krv) so the same verse draws the same mark in every language.
    krv = sqlite3.connect(bible_dir / 'bible_krv.db')
    chapters = {osis: krv.execute('select max(chapter) from verses where book_id=?', (osis,)).fetchone()[0]
                for osis in order}
    for lang, (_, _, _, db, col) in LOCALES.items():
        con = sqlite3.connect(bible_dir / f'bible_{db}.db')

        def row(v):
            osis, ch, vs, end = v['osis'], int(v['chapter']), int(v['verse']), end_of(v)
            if not vs <= end <= vs + 2:
                raise SystemExit(f'bad range {osis} {ch}:{vs}-{end} (a range is two or three verses)')
            parts = []
            for n in range(vs, end + 1):
                text = con.execute('select text from verses where book_id=? and chapter=? and verse=?',
                                   (osis, ch, n)).fetchone()
                if not text or not text[0].strip():
                    raise SystemExit(f'{db}: missing {osis} {ch}:{n}')
                parts.append(text[0].strip().lstrip('¶').strip())
            # The mark is drawn from the first verse (the same range always draws the same mark).
            vcount = krv.execute('select max(verse) from verses where book_id=? and chapter=?',
                                 (osis, ch)).fetchone()[0]
            # Same join as the app (WordCardPassage.join): one space between verses.
            return [order[osis], ch, vs, chapters[osis], vcount, ' '.join(parts)] + ([end] if end > vs else [])

        rows = [row(v) for v in verses]
        data = {
            'lang': LOCALES[lang][0],
            'translation': db,
            'books': [b[col] for b in sorted(books, key=lambda b: int(b['order']))],
            'verses': rows,
            'retired': [row(v) for v in retired],
        }
        path = ASSETS / 'data' / f'{lang}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        print(f'{path.relative_to(ROOT)}: {len(rows)} verses ({db})')


# On a Mac the install sheet shows the App Store button only (Selah's Mac app is the same App Store app).
# On Windows and other computers it shows both store buttons and a QR to the store link page (/app/, which
# opens the right store for the phone). /app/ turns ?src=wordcard-2027 into campaign share-wordcard-2027.
STORE_QR_URL = ORIGIN + '/app/?src=wordcard-2027'


def build_qr():
    out = ASSETS / 'store-qr.svg'
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['uvx', 'segno', '--error', 'M', '--scale', '4', '--border', '2', '--dark', '#1a1a1a',
                    '--light', '#ffffff', '--output', str(out), STORE_QR_URL], check=True)


SELAH_MARK = ('<svg class="mark" viewBox="-10 -10 20 20" aria-hidden="true"><g stroke="currentColor" '
              'stroke-width="2.2" stroke-linecap="round"><path d="M-8 0H8"/><path d="M-4.6 -8.06L4.6 8.06"/>'
              '<path d="M4.6 -8.06L-4.6 8.06"/></g></svg>')


def page(lang):
    hl, page_path, og_locale, _, _ = LOCALES[lang]
    c = COPY[lang]
    e = lambda s: escape(s, quote=True)
    assets = f'{BASE}'
    alternates = '\n'.join(
        f'  <link rel="alternate" hreflang="{LOCALES[l][0]}" href="{url(l)}" />' for l in LOCALES
    ) + f'\n  <link rel="alternate" hreflang="x-default" href="{url("ko")}" />'
    langs = ' · '.join(
        (f'<a href="{LOCALES[l][1]}" data-lang="{l}" hreflang="{LOCALES[l][0]}"'
         + (' aria-current="page"' if l == lang else '') + f'>{OWN_NAME[l]}</a>')
        for l in LOCALES)
    attribution = ATTRIBUTION.get(lang)
    attr_html = f'<p class="attribution" id="attribution">{e(attribution["page"])}</p>' if attribution else ''
    config = {
        'lang': lang, 'year': YEAR, 'url': url(lang),
        'data': f'{BASE}data/{lang}.json?v={ASSET_VERSION}',
        'attribution': attribution['image'] if attribution else '',
        'copy': c,
    }
    # The ko page is the default link. Visitors whose browser prefers another language go to their page
    # (unless they picked a language on this page): en/es/pt to theirs, any other language to en, as the
    # app does (owner 2026-12-13).
    redirect = '' if lang != 'ko' else f'''
  <script>
    (function () {{
      var target = null;
      try {{ target = localStorage.getItem('selah.wordCard.lang'); }} catch (e) {{}}
      if (!target) {{
        // first preferred language only, folded like the app's BibleTranslation.supportedUiLanguage
        var l = String((navigator.languages && navigator.languages[0]) || navigator.language || 'en').toLowerCase().split('-')[0];
        target = l === 'ko' || l === 'es' ? l : l === 'pt' ? 'pt-br' : 'en';
      }}
      if (/^(en|es|pt-br)$/.test(target)) location.replace('/' + target + '/word-card/' + location.search);
    }})();
  </script>'''
    config_json = json.dumps(config, ensure_ascii=False).replace('</', '<\\/')
    features = ''.join(f'<li><b>{e(k)}</b><span>{e(v)}</span></li>' for k, v in c['features'])
    return f'''<!DOCTYPE html>
<html lang="{hl}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="#111111" id="themeColor" />
  <title>{e(c['page_title'])}</title>
  <meta name="description" content="{e(c['description'])}" />
  <link rel="canonical" href="{url(lang)}" />
{alternates}
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <link rel="icon" type="image/png" sizes="32x32" href="/assets/icons/selah-32.png" />
  <link rel="apple-touch-icon" href="/assets/icons/selah-apple-touch.png" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="Selah" />
  <meta property="og:locale" content="{og_locale}" />
  <meta property="og:title" content="{e(c['og_title'])}" />
  <meta property="og:description" content="{e(c['description'])}" />
  <meta property="og:url" content="{url(lang)}" />
  <meta property="og:image" content="{ORIGIN}/assets/og/word-card.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{e(c['og_title'])}" />
  <meta name="twitter:description" content="{e(c['description'])}" />
  <meta name="twitter:image" content="{ORIGIN}/assets/og/word-card.png" />
  <script>(function(d){{var t='dark';try{{if(localStorage.getItem('selah.wordCard.theme')==='light')t='light'}}catch(e){{}}d.setAttribute('data-theme',t);var c=t==='light'?'#FFFFFF':'#111111';d.style.backgroundColor=c;var m=document.getElementById('themeColor');if(m)m.content=c}})(document.documentElement)</script>{redirect}
  <link rel="stylesheet" href="{assets}word-card.css?v={ASSET_VERSION}" />
</head>
<body>
  <div class="app" id="app" data-view="receive">
    <header class="brand">{SELAH_MARK}<span>Selah</span></header>
    <button class="theme-toggle" id="themeToggle" type="button" aria-label="{e(c['a11y_theme'])}"><svg class="i-moon" viewBox="0 0 20 20" aria-hidden="true"><path d="M16.5 11.6A6.8 6.8 0 018.4 3.5a6.8 6.8 0 108.1 8.1z"/></svg><svg class="i-sun" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="3.4"/><path d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M4.7 15.3l1.4-1.4M13.9 6.1l1.4-1.4"/></svg></button>

    <main class="phone" id="phone">
      <p class="card-title" id="cardTitle" aria-live="polite"></p>
      <div class="stage" id="stage" role="img" aria-label="{e(c['stage_label'])}">
        <canvas id="cv" aria-hidden="true"></canvas>
      </div>

      <section class="intro" id="intro">
        <h1 class="name-title"><span>{e(c['title_before'])}</span><input id="name" type="text" inputmode="text" autocomplete="off" autocapitalize="words" enterkeyhint="done" maxlength="10" placeholder="{e(c['name_placeholder'])}" aria-label="{e(c['name_placeholder'])}" /><span>{e(c['title_after'])}</span></h1>
        <p class="intro-text">{e(c['intro'])}</p>
        <p class="name-hint" id="nameHint" role="alert" hidden>{e(c['name_hint'])}</p>
        <div class="bottom">
          <button class="btn primary" id="receive" type="button">{e(c['receive'])}</button>
        </div>
      </section>

      <section class="result" id="result" hidden>
        <p class="bridge" id="bridge" aria-hidden="true">{e(c['bridge'])}</p>
        <div class="readout" id="readout" aria-hidden="true"><span id="rb"></span><span id="rc"></span><span id="rcol"></span><span id="rv"></span><span id="re"></span><span class="measure" id="rm"></span></div>
        <h2 class="sr-only" id="refText"></h2>
        <p class="verse" id="verse"></p>
        <div class="bottom" id="actions">
          <div class="pair">
            <button class="btn ghost" id="save" type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 19.5h14"/></svg><span>{e(c['save'])}</span></button>
            <button class="btn ghost" id="share" type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7.5 7.5 12 3l4.5 4.5M5 12v7.5h14V12"/></svg><span>{e(c['share'])}</span></button>
          </div>
          <p class="video-hint" id="videoHint" hidden>{e(c['video_hint'])} <button type="button" id="videoHintApp">{e(c['video_hint_link'])}</button></p>
          <button class="btn primary" id="keep" type="button">{e(c['keep'])}</button>
          {attr_html}
        </div>
      </section>
    </main>


    <footer class="langs" aria-label="Language">{langs}</footer>
  </div>

  <div class="scrim" id="scrim" hidden></div>
  <section class="sheet" id="sheet" role="dialog" aria-modal="true" aria-labelledby="sheetTitle" hidden>
    <div class="grab" aria-hidden="true"></div>
    <div class="app-row">
      <img src="/assets/icons/selah-256.png" width="52" height="52" alt="" />
      <div><b>{e(c['sheet_app_name'])}</b><small>{e(c['sheet_app_subtitle'])}</small></div>
      <button class="close" id="sheetClose" type="button" aria-label="{e(c['close'])}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>
    </div>
    <h2 id="sheetTitle">{e(c['sheet_headline'][0])}<br />{e(c['sheet_headline'][1])}</h2>
    <div class="home-preview">
      <small>{e(c['sheet_home_label'])}</small>
      <div class="home-card"><div><small id="homeLabel"></small><p id="homeVerse"></p></div><canvas id="homeMark" aria-hidden="true"></canvas></div>
    </div>
    <p class="sheet-intro">{e(c['sheet_intro'])}</p>
    <ul class="features">{features}</ul>
    <p class="pc-note" id="pcNote" hidden>{e(c['pc_note'])}</p>
    <div class="stores">
      <a class="btn primary" id="storeIos" href="https://apps.apple.com/app/apple-store/id6779875313?pt=128948450&amp;ct=wordcard-2027&amp;mt=8">{e(c['store_ios'])}</a>
      <a class="btn primary" id="storeAndroid" href="https://play.google.com/store/apps/details?id=com.studio_hevv.selah&amp;referrer=utm_source%3Dweb%26utm_medium%3Dword_card%26utm_campaign%3Dwordcard-2027">{e(c['store_android'])}</a>
    </div>
    <div class="store-qr" id="storeQr" hidden>
      <img src="{BASE}store-qr.svg" width="88" height="88" alt="QR: {STORE_QR_URL}" />
      <p>{e(c['store_qr'])}</p>
    </div>
  </section>

  <section class="sheet choose" id="chooser" role="dialog" aria-modal="true" aria-labelledby="chooserTitle" hidden>
    <div class="grab" aria-hidden="true"></div>
    <h2 id="chooserTitle"></h2>
    <p class="choose-sub" id="chooserSub"></p>
    <button class="choice" id="chooseImage" type="button"><b></b><small></small></button>
    <button class="choice" id="chooseVideo" type="button"><b></b><small></small></button>
    <button class="btn ghost" id="chooserCancel" type="button">{e(c['cancel'])}</button>
  </section>

  <div class="progress" id="videoProgress" role="dialog" aria-modal="true" aria-labelledby="videoProgressTitle" hidden>
    <div class="progress-box">
      <p id="videoProgressTitle">{e(c['video_progress'])}</p>
      <div class="bar" role="progressbar" aria-labelledby="videoProgressTitle" aria-valuemin="0" aria-valuemax="100" id="videoBar"><i></i></div>
      <div class="progress-actions">
        <button class="btn ghost" id="videoCancel" type="button">{e(c['cancel'])}</button>
        <button class="btn primary" id="videoGo" type="button" hidden></button>
      </div>
    </div>
  </div>

  <div class="overlay" id="overlay" role="dialog" aria-modal="true" hidden>
    <img id="overlayImg" alt="{e(c['image_alt'])}" />
    <p>{e(c['save_hint'])}</p>
    <div class="overlay-actions">
      <a class="btn ghost" id="overlayDownload" download="selah-word-card-{YEAR}.png">{e(c['download'])}</a>
      <button class="btn primary" id="overlayClose" type="button">{e(c['close'])}</button>
    </div>
  </div>
  <div class="toast" id="toast" role="status" hidden></div>

  <script id="config" type="application/json">{config_json}</script>
  <script src="{assets}word-card.js?v={ASSET_VERSION}" defer></script>
</body>
</html>
'''


def write_pages():
    for lang, (_, page_path, *_rest) in LOCALES.items():
        path = ROOT / page_path.strip('/') / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page(lang), encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bible-dir', type=Path, help='selah repo common/bible (rebuilds data/*.json)')
    ap.add_argument('--qr', action='store_true', help='regenerate store-qr.svg with uvx segno')
    args = ap.parse_args()
    if args.bible_dir:
        build_data(args.bible_dir)
    if args.qr:
        build_qr()
    write_pages()


if __name__ == '__main__':
    main()
