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
