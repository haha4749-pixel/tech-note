"""바뀐 글을 네이버·빙 등에 알린다(IndexNow). 배포가 끝나 사이트에 반영된 뒤에 실행한다.

  python tools/indexnow.py                     오늘 바뀐 글만, 보내지 않고 목록만 보기
  python tools/indexnow.py --since 2026-12-24  그날 이후 바뀐 글
  python tools/indexnow.py --all --send        전부 보내기(첫 배포 때 한 번만)
"""
import argparse
import datetime
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
ENDPOINTS = ["https://searchadvisor.naver.com/indexnow", "https://api.indexnow.org/indexnow"]


def find_key():
    keys = [p.stem for p in ROOT.glob("*.txt")
            if re.fullmatch(r"[0-9a-f]{32}", p.stem) and p.read_text("utf-8").strip() == p.stem]
    if len(keys) != 1:
        sys.exit(f"[멈춤] 키 파일이 {len(keys)}개예요. 저장소 맨 위에 하나만 있어야 해요.")
    return keys[0]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "technote-indexnow/1.0", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def pick(xml, since):
    out = []
    for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
        loc = re.search(r"<loc>\s*(.*?)\s*</loc>", block)
        mod = re.search(r"<lastmod>\s*(\d{4}-\d{2}-\d{2})", block)
        if loc and (since is None or (mod and mod.group(1) >= since)):
            out.append(loc.group(1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default=datetime.date.today().isoformat())
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--site", default="https://technotehq.com")
    ap.add_argument("--endpoint", action="append")
    a = ap.parse_args()
    key = find_key()

    code, body = get(f"{a.site}/{key}.txt")
    if code != 200 or body.strip() != key:
        sys.exit(f"[멈춤] 사이트에 키 파일이 아직 없어요(응답 {code}). 배포가 끝난 뒤 다시 실행하세요.")
    code, xml = get(f"{a.site}/sitemap.xml")
    if code != 200:
        sys.exit(f"[멈춤] 사이트맵을 읽지 못했어요(응답 {code}).")
    urls = pick(xml, None if a.all else a.since)
    if not urls:
        print("알릴 글이 없어요.")
        return
    bad = [u for u in urls if get(u)[0] != 200]
    if bad:
        sys.exit("[멈춤] 열리지 않는 주소가 있어요:\n" + "\n".join(bad))
    print(f"대상 {len(urls)}개")
    print("\n".join(urls))
    if not a.send:
        print("아직 보내지 않았어요. 보내려면 --send 를 붙이세요.")
        return
    data = json.dumps({"host": urlparse(a.site).netloc, "key": key, "urlList": urls}).encode("utf-8")
    failed = False
    for ep in a.endpoint or ENDPOINTS:
        req = urllib.request.Request(ep, data=data, headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                status = r.status
        except urllib.error.HTTPError as e:
            status = e.code
        except OSError as e:
            status = f"연결 실패({e})"
        ok = status in (200, 202)
        failed |= not ok
        print(f"{urlparse(ep).netloc}: {status} {'접수' if ok else '실패'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()