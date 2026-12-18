# 테크노트 (TechNote)

일하는 사람을 위한 IT·테크·AI·업무 자동화 블로그. 서버·DB·외부 요청이 없는 정적 사이트입니다.
배포 예정 주소: `https://technotehq.com/` (저장소 `tech-note`, GitHub Pages)

## 구조

```
index.html                     홈 — 최근 글, 검색, 카테고리 필터
posts/*.html                   글 5편 (Article JSON-LD · 목차 · FAQ · 관련 글)
about.html                     소개 (운영자, 글 쓰는 방식, 제휴 고지)
contact.html                   문의 (GitHub 이슈)
privacy.html                   개인정보처리방침
terms.html                     이용약관
assets/css/style.css           디자인 (라이트/다크, 반응형)
assets/js/app.js               테마 · 홈 검색/필터 · 목차 · 진행률 · 코드 복사
assets/js/posts.js             글 목록 메타데이터 (홈 필터가 참조)
assets/img/og-default.png      OpenGraph/Twitter 카드 이미지 (1200×630)
assets/favicon.svg             파비콘
sitemap.xml  robots.txt  ads.txt  feed.xml  404.html  .nojekyll
qa/                            검증 스크린샷·리포트
tools/qa.py                    헤드리스 Chromium 검증 스크립트
```

## 글 목록 (2026-12-17 첫 5편)

| 슬러그 | 제목 | 카테고리 |
| --- | --- | --- |
| `ai-work-prompt-patterns` | ChatGPT·Claude 업무용 프롬프트 6가지 패턴 | AI·업무 자동화 |
| `excel-sheets-notion` | 엑셀 vs 구글시트 vs 노션 — 정산·재고 관리 선택 기준 | 엑셀·시트·노션 |
| `nocode-automation-n8n-make` | n8n·Make 노코드 자동화 입문, 첫 3개 워크플로 | AI·업무 자동화 |
| `pdf-data-extraction` | PDF·스펙 문서에서 데이터 뽑을 때 실수 줄이는 7가지 방법 | 데이터·문서 정리 |
| `it-security-checklist` | 중소기업·개인사업자 IT 보안 기본 체크리스트 | IT 보안 |

## 글을 추가할 때

1. `posts/` 에 기존 글 하나를 복사해 파일명(슬러그)을 바꿉니다.
2. `<title>`, `description`, `canonical`, `og:*`, Article JSON-LD의 `headline`·`datePublished`·`mainEntityOfPage`를 고칩니다.
3. 본문은 `.prose` 안에, 소제목은 `<h2 id="...">` 형식으로 씁니다(목차가 자동 생성됩니다).
4. `index.html`에 카드(`data-post`, `data-cat`, `data-search`)를 추가하고, 카테고리 개수 표시를 갱신합니다.
5. `assets/js/posts.js`, `sitemap.xml`, `feed.xml`에 항목을 추가합니다.
6. `python3 tools/qa.py`로 검증합니다.

카테고리 키: `ai`(AI·업무 자동화), `office`(엑셀·시트·노션), `data`(데이터·문서 정리), `security`(IT 보안)

## 로컬에서 보기

상대 경로만 쓰므로 `index.html`을 브라우저로 열어도 동작합니다.
서브패스(`/tech-note/`) 배포를 그대로 확인하려면:

```
cd work && python3 -m http.server 8080
# http://localhost:8080/tech-note/
```

## 검증

```
LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu:/workspace/.sysroot/lib/x86_64-linux-gnu \
  python3 tools/qa.py
```

결과는 `qa/verify-report.json`, 스크린샷은 `qa/*.png`에 저장됩니다.

## 배포 (아직 실행하지 않음)

```
git clone https://github.com/haha4749-pixel/tech-note.git
# 이 폴더의 파일을 복사한 뒤
git add -A && git commit -m "테크노트 첫 5편" && git push origin main
```

GitHub 저장소 Settings → Pages → Source: `Deploy from a branch` → `main` / `/ (root)`.
배포 후 해야 할 일: 애드센스 신청, `ads.txt`에 게시자 ID 기입, 서치콘솔·사이트맵 제출.

## 운영 메모

- 외부 요청 없음: 폰트·스크립트·이미지 모두 로컬. 예외는 2026-12-18 AdSense 신청 때 모든 페이지 `<head>`에 넣은 애드센스 코드 스니펫·메타 태그(`ca-pub-3835490034758177`)뿐이며, `ads.txt`에 같은 게시자 ID 레코드(`google.com, pub-3835490034758177, DIRECT, f08c47fec0942fa0`)가 있다. 새 글을 `queued/`에서 `posts/`로 옮길 때도 이 두 태그와 애드센스 스크립트가 그대로 따라온다.
- 개인정보: 회원가입·폼·댓글 없음. 테마 설정만 `localStorage`(`tn-theme`)에 저장.
- 문의 채널: GitHub 이슈. 공개 이메일은 두지 않음(스팸·사칭 방지).
