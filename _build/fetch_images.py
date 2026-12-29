#!/usr/bin/env python3
"""store.json·features.json 의 이미지 주소를 받아 assets/apps/{slug}/ 에 저장한다.

- 아이콘: 256px webp(투명 유지), 피처 그래픽: 1024px 폭 JPEG, 스크린샷: 440px 폭 JPEG(화면 표시 220px 의 2배)
  (원본이 PNG 라 webp 로 받으면 무손실이 되어 커지므로 사진류는 JPEG 로 받는다)
- 같은 주소는 한 번만 받는다. 결과 매핑은 _build/images.json (원본 주소 → 사이트 경로)

사용: python3 -I _build/fetch_images.py
"""
import concurrent.futures as cf
import hashlib
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(ROOT)
STORE = json.load(open(os.path.join(ROOT, "store.json"), encoding="utf-8"))
FEATURES = json.load(open(os.path.join(ROOT, "features.json"), encoding="utf-8"))


def base(url):
    return url.split("=")[0]


def plan():
    jobs = {}
    for slug, langs in STORE.items():
        for data in langs.values():
            icon = base(data["icon"])
            jobs.setdefault(icon, (slug, f"icon-{hashlib.sha1(icon.encode()).hexdigest()[:8]}.webp", "s256-rw"))
            for shot in data["screenshots"]:
                b = base(shot)
                jobs.setdefault(b, (slug, f"shot-{hashlib.sha1(b.encode()).hexdigest()[:8]}.jpg", "w440-rj-l80"))
        # dict 값은 assets 에 직접 넣어 둔 언어별 대표 이미지라 받지 않는다
        if isinstance(FEATURES.get(slug), str):
            f = base(FEATURES[slug])
            jobs.setdefault(f, (slug, "feature.jpg", "w1024-rj-l85"))
    return jobs


def download(item):
    url, (slug, name, size) = item
    rel = f"/assets/apps/{slug}/{name}"
    path = os.path.join(SITE, rel.lstrip("/"))
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(f"{url}={size}", headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=60).read()
        ok = data[:3] == b"\xff\xd8\xff" if name.endswith(".jpg") else (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
        if not ok:
            raise RuntimeError(f"unexpected image format: {url}")
        with open(path, "wb") as fh:
            fh.write(data)
    return url, rel


def main():
    jobs = plan()
    with cf.ThreadPoolExecutor(16) as ex:
        mapping = dict(ex.map(download, jobs.items()))
    json.dump(mapping, open(os.path.join(ROOT, "images.json"), "w"), indent=1)
    print(f"images={len(mapping)}")


if __name__ == "__main__":
    main()
