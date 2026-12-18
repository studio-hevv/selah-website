# selah-website

[selah.studio-hevv.com](https://selah.studio-hevv.com) — 셀라(Selah: 예배 말씀 노트) 제품 사이트. GitHub Pages가 `main` 루트를 그대로 서빙한다.

## 구조

| 경로 | 내용 |
|---|---|
| `tools/build.py` | 페이지 생성기. 랜딩 4개 언어, 문서 16쪽, `/app/`, `404.html`, `sitemap.xml`, `robots.txt`를 만든다 |
| `tools/locales.py` | 랜딩과 공통 머리·바닥의 문구(ko·en·es·pt-BR) |
| `content/<언어>/<문서>.html` | 이용약관·개인정보 처리방침·지원·계정 삭제 본문. **적힌 그대로 게시된다** — 빌드는 `<h2>`에 id만 붙인다 |
| `assets/site.css`, `assets/site.js` | 스타일과 동작. 색·모서리·간격은 selah 저장소 `common/design/tokens.json`을 따른다 |
| `index.html`, `en/`, `privacy/` … | 빌드 결과(커밋한다) |

## 고치는 법

```sh
python3 tools/build.py                 # 문구나 본문을 고친 뒤
python3 -m unittest discover tests     # 링크·언어·본문 일치 확인
python3 -m http.server 8765            # http://localhost:8765 미리보기
```

- 약관·방침을 고칠 때는 `content/` 아래 네 언어를 함께 고친다. 같은 본문이 `studio-hevv.com/selah/…`(구 주소, `studio-hevv.github.io` 저장소)에도 남아 있는 동안은 그쪽도 함께 고친다.
- `/app/`은 앱이 공유 이미지에 넣는 다운로드 주소다. `id="ios"`, `id="android"`, `?src=` 처리를 바꾸지 않는다.
- CSS나 JS를 고치면 `tools/build.py`의 `ASSET_VERSION`을 올린다.

## 주소

| 주소 | 내용 |
|---|---|
| `/`, `/en/`, `/es/`, `/pt-br/` | 랜딩 |
| `/privacy/`, `/terms/`, `/support/`, `/delete-account/` (+ 언어 접두) | 문서 |
| `/app/` | 공유 다운로드 페이지(noindex) |

## 말씀 카드 영상

`/word-card/` 결과 화면의 [저장]·[공유]는 이미지와 영상 중에서 고르게 한다. 영상은 브라우저가 앱과 같은 MP4(1080×1920, 30fps, H.264, 소리 없음, 길이는 앱 `RevealTimeline.VIDEO_DURATION`)를 직접 만든다. 서버는 쓰지 않는다.

- 시간표와 길이는 `assets/word-card/word-card.js`의 `VIDEO`에 있다. 앱 값이 바뀌면 같이 바꾸고 `VIDEO.DESIGN`을 올린다(IndexedDB에 남은 영상을 다시 만들게 한다).
- WebCodecs로 인코딩하고 [Mediabunny](https://github.com/Vanilagy/mediabunny)(MPL-2.0)로 MP4에 담는다. `assets/word-card/vendor/mediabunny-mp4.min.mjs`는 고치지 않은 원본을 필요한 부분만 묶은 파일이다. 다시 만드는 법:
  ```sh
  npm i mediabunny@1.66.8 esbuild@0.24.0
  echo 'export { Output, Mp4OutputFormat, BufferTarget, CanvasSource } from "mediabunny";' > entry.mjs
  npx esbuild entry.mjs --bundle --minify --format=esm --legal-comments=inline --outfile=mediabunny-mp4.min.mjs
  ```
  버전을 바꾸면 `word-card.js`의 `MEDIABUNNY` 주소의 `?v=`도 바꾼다.
- 브라우저가 "된다"고 답한 H.264 프로필도 프레임을 돌려주지 않을 때가 있다(iOS 시뮬레이터의 Main·High). 그래서 High → Main → Baseline 순으로 8프레임을 시험해 돌려주는 첫 프로필을 쓴다. WebCodecs가 없으면 MP4 MediaRecorder로 실시간 녹화한다. 둘 다 안 되는 곳과 인앱 브라우저(카카오톡 등)에서는 영상 선택을 숨기고 "영상 저장은 셀라 앱에서" 안내를 보인다.
- 분석 이벤트: `word_card_save`·`word_card_share`의 `format`(image|video), 영상에는 `engine`(webcodecs|recorder)과 `cached`(0|1)를 붙이고, 실패하면 `word_card_video_failed`(`engine`, `stage` make|save|share, `reason`)를 보낸다. 이름·구절은 보내지 않는다.
