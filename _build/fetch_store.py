#!/usr/bin/env python3
"""Google Play 공개 스토어 페이지에서 앱 등록정보를 받아 _build/store.json 으로 저장한다.

- 언어 목록은 Play Console 에 실제로 등록된 언어만 쓴다 (apps.json 의 langs).
  공개 페이지는 등록하지 않은 언어도 Google 자동 번역으로 보여 주므로 전부 받지 않는다.
- 공개 페이지가 없는 앱(심사 중 등)은 store_override.json 에 손으로 넣은 값을 쓴다.

사용: python3 -I _build/fetch_store.py
"""
import concurrent.futures as cf
import html
import json
import os
import re
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
APPS = json.load(open(os.path.join(ROOT, "apps.json"), encoding="utf-8"))
LANGS = json.load(open(os.path.join(ROOT, "langs.json"), encoding="utf-8"))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def fetch(pkg, hl):
    url = f"https://play.google.com/store/apps/details?id={pkg}&hl={hl}&gl=US"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": hl})
    last = None
    for _ in range(3):
        try:
            return urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last = e
        except OSError as e:
            last = e
        time.sleep(2)
    raise last


def parse(s):
    app = {}
    for block in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', s, re.S):
        try:
            o = json.loads(block)
        except ValueError:
            continue
        if o.get("@type") == "SoftwareApplication":
            app = o
    m = re.search(r'data-g-id="description"[^>]*>(.*?)</div>', s, re.S)
    full = ""
    if m:
        full = re.sub(r"<br\s*/?>", "\n", m.group(1))
        full = html.unescape(re.sub(r"<[^>]+>", "", full)).strip()
    shots = []
    for tag in re.findall(r"<img[^>]*>", s):
        if "data-screenshot-index" not in tag:
            continue
        src = re.search(r'src="(https://play-lh\.googleusercontent\.com/[A-Za-z0-9_\-/]+)', tag)
        if src and src.group(1) not in shots:
            shots.append(src.group(1))
    rating = app.get("aggregateRating") or {}
    feature = re.search(r'<meta property="og:image" content="(https://play-lh\.googleusercontent\.com/[A-Za-z0-9_\-/]+)', s)
    return {
        "feature": feature.group(1) if feature else None,
        "name": html.unescape(app.get("name") or ""),
        "short": html.unescape(app.get("description") or ""),
        "full": full,
        "category": app.get("applicationCategory"),
        "icon": app.get("image"),
        "rating": rating.get("ratingValue"),
        "ratingCount": rating.get("ratingCount"),
        "screenshots": shots,
    }


def job(slug, lang):
    pkg = APPS[slug]["package"]
    return slug, lang, parse(fetch(pkg, LANGS[lang]["hl"]))


def main():
    override_path = os.path.join(ROOT, "store_override.json")
    override = json.load(open(override_path, encoding="utf-8")) if os.path.exists(override_path) else {}
    tasks = [(slug, lang) for slug, a in APPS.items() if slug not in override for lang in a["langs"]]
    out = {}
    with cf.ThreadPoolExecutor(6) as ex:
        for slug, lang, data in ex.map(lambda t: job(*t), tasks):
            out.setdefault(slug, {})[lang] = data
    for slug, data in override.items():
        out[slug] = data
    # 검산: 이름·짧은 설명·자세한 설명이 비어 있으면 실패로 본다
    bad = [(s, l) for s, d in out.items() for l, v in d.items() if not (v["name"] and v["short"] and v["full"])]
    json.dump(out, open(os.path.join(ROOT, "store.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"apps={len(out)} pages={sum(len(d) for d in out.values())} empty={bad}")


if __name__ == "__main__":
    main()
