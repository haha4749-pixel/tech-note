#!/usr/bin/env python3
"""테크노트 정적 사이트 검증 (헤드리스 Chromium)

검사 항목
- 10개 페이지 로드, 콘솔 오류 0 / 페이지 예외 0 / 실패한 요청 0
- title·description·canonical·h1 존재, JSON-LD 파싱
- 내부 링크(상대 경로) 전부 200, 이미지 로드
- 홈 검색·카테고리 필터 동작
- 글 페이지 목차 생성, 테마 전환·유지
- 모바일(390px) 가로 넘침 없음
- 스크린샷 저장(qa/)

사용:
  cd work/tech-blog
  LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu:/workspace/.sysroot/lib/x86_64-linux-gnu \
    python3 tools/qa.py
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # work/tech-blog
WORK = ROOT.parent                                     # work
BASE = "/"
QA = ROOT / "qa"

# AdSense 스니펫이 스스로 불러오는 보조 스크립트(광고 트래픽 품질 측정) 호스트.
# 페이지를 빠르게 넘길 때 생기는 ERR_ABORTED는 실패가 아니므로 실패 요청에서 제외한다.
ADSENSE_AUX_PREFIXES = (
    "https://pagead2.googlesyndication.com/",
    "https://ep1.adtrafficquality.google/",
    "https://ep2.adtrafficquality.google/",
    "https://www.google.com/recaptcha/",
)


def is_adsense_aux(url: str) -> bool:
    return any(url.startswith(p) for p in ADSENSE_AUX_PREFIXES)

PAGES = [
    "index.html",
    "posts/ai-work-prompt-patterns.html",
    "posts/excel-sheets-notion.html",
    "posts/nocode-automation-n8n-make.html",
    "posts/pdf-data-extraction.html",
    "posts/it-security-checklist.html",
    "posts/google-sheets-query-arrayformula.html",
    "posts/chatgpt-meeting-notes-quotes.html",
    "posts/cloud-backup-comparison-office.html",
    "posts/office-network-printer-troubleshooting.html",
    "posts/excel-xlookup-vs-vlookup.html",
    "posts/spreadsheet-slow-checklist.html",
    "posts/excel-pivot-table-practical-guide.html",
    "posts/pdf-edit-ocr-practical-guide.html",
    "posts/work-account-password-2fa-guide.html",
    "posts/hometax-e-tax-invoice-automation.html",
    "posts/notion-database-task-management.html",
    "posts/saas-pricing-comparison-checklist.html",
    "posts/meeting-recording-transcription-guide.html",
    "posts/excel-conditional-formatting-data-validation.html",
    "posts/cloud-file-sharing-permission-check.html",
    "posts/excel-remove-duplicates-practical-guide.html",
    "posts/excel-split-sheets-by-supplier.html",
    "posts/excel-save-sheet-as-separate-file.html",
    "posts/excel-combine-multiple-files.html",
    "posts/excel-inventory-management-template.html",
    "posts/excel-convert-text-to-number.html",
    "posts/korea-ai-assistant-agents-2026-12.html",
    "posts/ces-2027-preview-korea-time-robots.html",
    "about.html",
    "contact.html",
    "privacy.html",
    "terms.html",
]

results: list[dict] = []
errors: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append({"check": name, "ok": bool(ok), "detail": detail})
    if not ok:
        errors.append(f"{name}: {detail}")
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail and not ok else ""))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def prepare_root() -> Path:
    """커스텀 도메인 루트(/)와 같은 레이아웃: ROOT의 공개 파일을 .qa-root에 심볼릭 링크한다."""
    root = WORK / ".qa-root"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir()
    skip = {".git", "qa", "queued", "tools"}
    for p in ROOT.iterdir():
        if p.name in skip:
            continue
        (root / p.name).symlink_to(p, target_is_directory=p.is_dir())
    return root


def main() -> int:
    from playwright.sync_api import sync_playwright

    QA.mkdir(exist_ok=True)
    root = prepare_root()
    port = free_port()
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=str(root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    base_url = f"http://127.0.0.1:{port}{BASE}"
    # 서버 준비 대기
    for _ in range(50):
        try:
            urllib.request.urlopen(base_url + "index.html", timeout=1).read(1)
            break
        except Exception:
            time.sleep(0.1)

    console_errors: list[str] = []
    failed_requests: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
            page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))

            def on_request_failed(r):
                if is_adsense_aux(r.url) and "ERR_ABORTED" in str(r.failure):
                    return
                failed_requests.append(f"{r.url} ({r.failure})")

            page.on("requestfailed", on_request_failed)

            # ---------- 페이지별 기본 검사 ----------
            for rel in PAGES:
                console_errors.clear()
                failed_requests.clear()
                url = base_url + rel
                resp = page.goto(url, wait_until="load")
                check(f"{rel} 상태 200", resp is not None and resp.status == 200,
                      f"status={getattr(resp, 'status', None)}")
                title = page.title()
                check(f"{rel} title", len(title) > 8, title)
                desc = page.get_attribute('meta[name="description"]', "content")
                check(f"{rel} meta description", bool(desc) and len(desc) > 40, str(desc)[:40])
                canon = page.get_attribute('link[rel="canonical"]', "href")
                check(f"{rel} canonical", bool(canon) and canon.startswith("https://technotehq.com/"), str(canon))
                check(f"{rel} h1 1개", page.locator("h1").count() == 1,
                      f"h1={page.locator('h1').count()}")
                # JSON-LD
                lds = page.eval_on_selector_all(
                    'script[type="application/ld+json"]', "els => els.map(e => e.textContent)")
                ok_ld = True
                for txt in lds:
                    try:
                        json.loads(txt)
                    except Exception as e:  # noqa: BLE001
                        ok_ld = False
                        errors.append(f"{rel} JSON-LD parse: {e}")
                check(f"{rel} JSON-LD 파싱", ok_ld and len(lds) >= 1, f"{len(lds)}개")
                # 이미지
                broken = page.eval_on_selector_all(
                    "img", "els => els.filter(e => !e.complete || e.naturalWidth === 0).map(e => e.currentSrc)")
                check(f"{rel} 이미지 로드", not broken, str(broken))
                # 콘솔
                check(f"{rel} 콘솔 오류 0", not console_errors, "; ".join(console_errors[:3]))
                check(f"{rel} 실패 요청 0", not failed_requests, "; ".join(failed_requests[:3]))
                # 외부 스크립트/폰트 요청이 없는지(자체 호스트 + 승인된 AdSense 스니펫 + 쿠키 없는 Cloudflare Web Analytics 방문 측정만)
                ext = page.eval_on_selector_all(
                    "script[src], link[rel=\"stylesheet\"], link[rel=\"icon\"], link[rel=\"preload\"], img[src]", "els => els.map(e => e.src || e.href).filter(u => u && !u.startsWith(location.origin) && !u.startsWith('https://pagead2.googlesyndication.com/') && !u.includes('adtrafficquality.google/') && !u.startsWith('https://static.cloudflareinsights.com/'))")
                check(f"{rel} 외부 리소스 없음", not ext, str(ext))
                # AdSense 사이트 소유권 확인용 메타 태그·코드 스니펫
                ads_meta = page.get_attribute('meta[name="google-adsense-account"]', "content")
                check(f"{rel} AdSense 메타 태그", ads_meta == "ca-pub-3835490034758177", str(ads_meta))
                ads_src = page.get_attribute('script[src*="adsbygoogle.js"]', "src")
                check(f"{rel} AdSense 코드 스니펫", bool(ads_src) and "client=ca-pub-3835490034758177" in str(ads_src), str(ads_src))

            # ---------- 내부 링크 전부 확인 ----------
            links: set[str] = set()
            for rel in PAGES:
                page.goto(base_url + rel, wait_until="load")
                hrefs = page.eval_on_selector_all(
                    "a[href]", "els => els.map(e => e.getAttribute('href'))")
                for h in hrefs:
                    if not h or h.startswith("#") or h.startswith("mailto:"):
                        continue
                    if h.startswith("http"):
                        continue
                    links.add(str(page.evaluate("h => new URL(h, location.href).href", h)))
            bad = []
            for u in sorted(links):
                if not u.startswith(base_url.replace(BASE, BASE)) and BASE not in u:
                    continue
                try:
                    code = urllib.request.urlopen(u, timeout=5).getcode()
                    if code != 200:
                        bad.append(f"{u} → {code}")
                except Exception as e:  # noqa: BLE001
                    bad.append(f"{u} → {e}")
            check(f"내부 링크 {len(links)}개 200", not bad, "; ".join(bad[:5]))
            ads_txt = (ROOT / "ads.txt").read_text(encoding="utf-8")
            check("ads.txt AdSense 레코드", "google.com, pub-3835490034758177, DIRECT, f08c47fec0942fa0" in ads_txt)

            # ---------- 검색 · 필터 ----------
            page.goto(base_url + "index.html", wait_until="load")
            total = page.locator("[data-post]:visible").count()
            check("홈 카드 28개 표시", total == 28, f"{total}")
            page.click('[data-filter="office"]')
            page.wait_for_timeout(120)
            office_cat = page.locator("[data-post]:visible").count()
            check("엑셀·시트·노션 필터 13개", office_cat == 13, f"{office_cat}")
            page.click('[data-filter="data"]')
            page.wait_for_timeout(120)
            data_cat = page.locator("[data-post]:visible").count()
            check("데이터·문서 정리 필터 2개", data_cat == 2, f"{data_cat}")
            page.click('[data-filter="security"]')
            page.wait_for_timeout(120)
            sec = page.locator("[data-post]:visible").count()
            check("보안 필터 4개", sec == 4, f"{sec}")
            page.click('[data-filter="it"]')
            page.wait_for_timeout(120)
            itcat = page.locator("[data-post]:visible").count()
            check("IT·업무환경 필터 3개", itcat == 3, f"{itcat}")
            page.click('[data-filter="all"]')
            page.fill("#q", "n8n")
            page.wait_for_timeout(150)
            n8n = page.locator("[data-post]:visible").count()
            check("검색 'n8n' 1개", n8n == 1, f"{n8n}")
            page.fill("#q", "없는검색어zzz")
            page.wait_for_timeout(150)
            empty = page.locator("#empty-state").is_visible()
            check("빈 결과 안내 표시", empty)
            page.goto(base_url + "index.html?cat=ai", wait_until="load")
            page.wait_for_timeout(150)
            ai = page.locator("[data-post]:visible").count()
            check("?cat=ai 링크 6개", ai == 6, f"{ai}")
            check("?cat=ai 칩 활성", page.get_attribute('[data-filter="ai"]', "aria-pressed") == "true")
            page.goto(base_url + "index.html?cat=office", wait_until="load")
            page.wait_for_timeout(150)
            office_url = page.locator("[data-post]:visible").count()
            check("?cat=office 링크 13개", office_url == 13, f"{office_url}")
            page.goto(base_url + "index.html?cat=data", wait_until="load")
            page.wait_for_timeout(150)
            data_url = page.locator("[data-post]:visible").count()
            check("?cat=data 링크 2개", data_url == 2, f"{data_url}")
            page.goto(base_url + "index.html?cat=security", wait_until="load")
            page.wait_for_timeout(150)
            sec_url = page.locator("[data-post]:visible").count()
            check("?cat=security 링크 4개", sec_url == 4, f"{sec_url}")
            page.goto(base_url + "index.html?cat=it", wait_until="load")
            page.wait_for_timeout(150)
            it_url = page.locator("[data-post]:visible").count()
            check("?cat=it 링크 3개", it_url == 3, f"{it_url}")

            # ---------- 글 페이지 기능 ----------
            post = base_url + "posts/pdf-data-extraction.html"
            page.goto(post, wait_until="load")
            toc = page.locator(".toc[data-toc] a").count()
            check("목차 링크 생성", toc >= 8, f"{toc}")
            toc_mobile = page.locator("[data-toc-mobile] a").count()
            check("모바일 목차 생성", toc_mobile >= 8, f"{toc_mobile}")
            # 진행률 바
            page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.6)")
            page.wait_for_timeout(250)
            width = page.eval_on_selector(".progress span", "e => e.style.width")
            check("읽기 진행률 갱신", width not in ("", "0%"), str(width))
            # 코드 복사 버튼 (클립보드는 헤드리스 권한 문제로 생성만 확인)
            check("코드 복사 버튼", page.locator(".copy-btn").count() >= 1)
            # 테마 전환 + 유지
            page.click("[data-theme-toggle]")
            page.wait_for_timeout(120)
            theme = page.evaluate("document.documentElement.getAttribute('data-theme')")
            check("다크 모드 전환", theme == "dark", str(theme))
            page.reload(wait_until="load")
            theme2 = page.evaluate("document.documentElement.getAttribute('data-theme')")
            check("테마 새로고침 유지", theme2 == "dark", str(theme2))
            page.screenshot(path=str(QA / "04-post-desktop-dark.png"), full_page=False)
            page.click("[data-theme-toggle]")
            page.wait_for_timeout(120)
            check("라이트 복귀", page.evaluate("document.documentElement.getAttribute('data-theme')") == "light")
            page.evaluate("window.scrollTo(0,0)")

            # ---------- 스크린샷 ----------
            page.goto(base_url + "index.html", wait_until="load")
            page.wait_for_timeout(200)
            page.screenshot(path=str(QA / "01-home-desktop.png"), full_page=False)
            page.screenshot(path=str(QA / "02-home-desktop-full.png"), full_page=True)
            page.goto(base_url + "posts/ai-work-prompt-patterns.html", wait_until="load")
            page.wait_for_timeout(200)
            page.screenshot(path=str(QA / "03-post-desktop.png"), full_page=False)
            page.goto(base_url + "about.html", wait_until="load")
            page.screenshot(path=str(QA / "05-about-desktop.png"), full_page=False)

            # ---------- 모바일 ----------
            mob = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True)
            mp = mob.new_page()
            mob_errors = []
            mp.on("pageerror", lambda e: mob_errors.append(str(e)))
            for rel in ["index.html", "posts/it-security-checklist.html"]:
                mp.goto(base_url + rel, wait_until="load")
                mp.wait_for_timeout(200)
                overflow = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(f"모바일 가로 넘침 없음 ({rel})", overflow <= 1, f"{overflow}px")
                check(f"모바일 예외 없음 ({rel})", not mob_errors, "; ".join(mob_errors[:2]))
            mp.goto(base_url + "index.html", wait_until="load")
            mp.screenshot(path=str(QA / "06-home-mobile.png"), full_page=False)
            mp.goto(base_url + "posts/it-security-checklist.html", wait_until="load")
            mp.screenshot(path=str(QA / "07-post-mobile.png"), full_page=False)
            mob.close()

            # ---------- 본문 품질 ----------
            bad_words = ["TODO", "lorem ipsum", "플레이스홀더", "OOO", "미정)", "TBD"]
            hits = []
            for rel in PAGES:
                page.goto(base_url + rel, wait_until="load")
                text = page.inner_text("body")
                for w in bad_words:
                    if w.lower() in text.lower():
                        hits.append(f"{rel}:{w}")
            check("교체용 표시 문구 없음", not hits, ", ".join(hits[:5]))

            banned = ["알아보겠습니다", "결론적으로", "디지털 전환", "살겨보겠습니다", "것이 중요합니다", "업무시간 30"]
            banned_hits = []
            for rel in PAGES:
                page.goto(base_url + rel, wait_until="load")
                text = page.inner_text("body")
                for w in banned:
                    if w in text:
                        banned_hits.append(f"{rel}:{w}")
            check("금지 표현 없음", not banned_hits, ", ".join(banned_hits[:5]))

            browser.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:  # noqa: BLE001
            srv.kill()
        shutil.rmtree(root, ignore_errors=True)

    report = {
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base_url": BASE,
        "total": len(results),
        "passed": sum(1 for r in results if r["ok"]),
        "failed": len(errors),
        "errors": errors,
        "results": results,
    }
    (QA / "verify-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{report['passed']}/{report['total']} 통과, 실패 {report['failed']}건")
    if errors:
        print("\n실패 목록:")
        for e in errors:
            print(" -", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
