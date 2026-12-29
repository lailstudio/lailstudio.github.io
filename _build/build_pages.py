#!/usr/bin/env python3
"""앱 상세 페이지·홈 앱 카드·sitemap.xml 을 생성한다.

입력: apps.json(앱·등록 언어), langs.json(언어 코드), store.json(등록정보),
      images.json(이미지 경로), home_cards.json(홈 카드 순서·기존 문구)
출력: apps/{slug}/{lang}/index.html, apps/{slug}/index.html(기본 언어로 이동),
      index.html 의 APP-CARDS 마커 사이, sitemap.xml

순서: fetch_store.py → fetch_images.py → build_pages.py
사용: python3 -I _build/build_pages.py
"""
import datetime
import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(ROOT)
BASE = "https://lailstudio.lailmoa.com"
# Google Analytics 4 (속성: Lail Studio 홈페이지)
GA_TAG = """  <script async src="https://www.googletagmanager.com/gtag/js?id=G-VTL7SGJW0V"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());
    gtag('config', 'G-VTL7SGJW0V');
  </script>"""


def load(name):
    return json.load(open(os.path.join(ROOT, name), encoding="utf-8"))


APPS = load("apps.json")
LANGS = load("langs.json")
STORE = load("store.json")
IMAGES = load("images.json")
HOME = load("home_cards.json")

# 화면 문구 (스토어 본문이 아닌 사이트 UI 라벨). 키: Play Console 언어 코드
UI = {
    "ko-KR": ("한국어", "Google Play에서 받기", "스크린샷", "앱 소개", "전체 앱 보기", "개인정보처리방침", "문의", "언어"),
    "en-US": ("English", "Get it on Google Play", "Screenshots", "About this app", "All apps", "Privacy Policy", "Contact", "Language"),
    "en-IN": ("English (India)", "Get it on Google Play", "Screenshots", "About this app", "All apps", "Privacy Policy", "Contact", "Language"),
    "ja-JP": ("日本語", "Google Play で手に入れよう", "スクリーンショット", "アプリについて", "すべてのアプリ", "プライバシーポリシー", "お問い合わせ", "言語"),
    "zh-CN": ("简体中文", "在 Google Play 上获取", "屏幕截图", "关于此应用", "全部应用", "隐私政策", "联系我们", "语言"),
    "zh-TW": ("繁體中文", "在 Google Play 上取得", "螢幕截圖", "關於這個應用程式", "所有應用程式", "隱私權政策", "聯絡我們", "語言"),
    "zh-HK": ("繁體中文（香港）", "在 Google Play 下載", "螢幕截圖", "關於此應用程式", "所有應用程式", "私隱政策", "聯絡我們", "語言"),
    "es-419": ("Español (Latinoamérica)", "Disponible en Google Play", "Capturas de pantalla", "Acerca de esta app", "Todas las apps", "Política de privacidad", "Contacto", "Idioma"),
    "es-ES": ("Español (España)", "Disponible en Google Play", "Capturas de pantalla", "Acerca de esta aplicación", "Todas las aplicaciones", "Política de privacidad", "Contacto", "Idioma"),
    "pt-BR": ("Português (Brasil)", "Disponível no Google Play", "Capturas de tela", "Sobre este app", "Todos os apps", "Política de Privacidade", "Contato", "Idioma"),
    "pt-PT": ("Português (Portugal)", "Disponível no Google Play", "Capturas de ecrã", "Acerca desta aplicação", "Todas as aplicações", "Política de Privacidade", "Contacto", "Idioma"),
    "fr-FR": ("Français", "Disponible sur Google Play", "Captures d'écran", "À propos de cette application", "Toutes les applications", "Politique de confidentialité", "Contact", "Langue"),
    "de-DE": ("Deutsch", "Jetzt bei Google Play", "Screenshots", "Über diese App", "Alle Apps", "Datenschutzerklärung", "Kontakt", "Sprache"),
    "it-IT": ("Italiano", "Disponibile su Google Play", "Screenshot", "Informazioni su questa app", "Tutte le app", "Informativa sulla privacy", "Contatti", "Lingua"),
    "nl-NL": ("Nederlands", "Ontdek het op Google Play", "Screenshots", "Over deze app", "Alle apps", "Privacybeleid", "Contact", "Taal"),
    "pl-PL": ("Polski", "Pobierz z Google Play", "Zrzuty ekranu", "Informacje o aplikacji", "Wszystkie aplikacje", "Polityka prywatności", "Kontakt", "Język"),
    "cs-CZ": ("Čeština", "Nyní na Google Play", "Snímky obrazovky", "O aplikaci", "Všechny aplikace", "Zásady ochrany soukromí", "Kontakt", "Jazyk"),
    "ro": ("Română", "Descarcă de pe Google Play", "Capturi de ecran", "Despre această aplicație", "Toate aplicațiile", "Politica de confidențialitate", "Contact", "Limbă"),
    "ru-RU": ("Русский", "Доступно в Google Play", "Скриншоты", "Об этом приложении", "Все приложения", "Политика конфиденциальности", "Контакты", "Язык"),
    "uk": ("Українська", "Завантажити з Google Play", "Знімки екрана", "Про цей додаток", "Усі додатки", "Політика конфіденційності", "Контакти", "Мова"),
    "tr-TR": ("Türkçe", "Google Play'den edinin", "Ekran görüntüleri", "Bu uygulama hakkında", "Tüm uygulamalar", "Gizlilik Politikası", "İletişim", "Dil"),
    "ar": ("العربية", "احصل عليه من Google Play", "لقطات الشاشة", "لمحة عن هذا التطبيق", "جميع التطبيقات", "سياسة الخصوصية", "اتصل بنا", "اللغة"),
    "hi-IN": ("हिन्दी", "Google Play पर पाएं", "स्क्रीनशॉट", "इस ऐप के बारे में", "सभी ऐप", "गोपनीयता नीति", "संपर्क करें", "भाषा"),
    "id": ("Bahasa Indonesia", "Dapatkan di Google Play", "Screenshot", "Tentang aplikasi ini", "Semua aplikasi", "Kebijakan Privasi", "Kontak", "Bahasa"),
    "ms": ("Bahasa Melayu", "Dapatkan di Google Play", "Tangkapan skrin", "Perihal apl ini", "Semua apl", "Dasar Privasi", "Hubungi", "Bahasa"),
    "ms-MY": ("Bahasa Melayu", "Dapatkan di Google Play", "Tangkapan skrin", "Perihal apl ini", "Semua apl", "Dasar Privasi", "Hubungi", "Bahasa"),
    "fil": ("Filipino", "Kunin ito sa Google Play", "Mga screenshot", "Tungkol sa app na ito", "Lahat ng app", "Patakaran sa Privacy", "Makipag-ugnayan", "Wika"),
    "vi": ("Tiếng Việt", "Tải trên Google Play", "Ảnh chụp màn hình", "Giới thiệu ứng dụng", "Tất cả ứng dụng", "Chính sách quyền riêng tư", "Liên hệ", "Ngôn ngữ"),
    "th": ("ไทย", "ดาวน์โหลดจาก Google Play", "ภาพหน้าจอ", "เกี่ยวกับแอปนี้", "แอปทั้งหมด", "นโยบายความเป็นส่วนตัว", "ติดต่อ", "ภาษา"),
    "my-MM": ("မြန်မာ", "Google Play တွင် ရယူပါ", "ဖန်သားပြင်ဓာတ်ပုံများ", "ဤအက်ပ်အကြောင်း", "အက်ပ်အားလုံး", "ကိုယ်ရေးအချက်အလက် မူဝါဒ", "ဆက်သွယ်ရန်", "ဘာသာစကား"),
    "ml-IN": ("മലയാളം", "Google Play-യിൽ നിന്ന് നേടുക", "സ്ക്രീൻഷോട്ടുകൾ", "ഈ ആപ്പിനെക്കുറിച്ച്", "എല്ലാ ആപ്പുകളും", "സ്വകാര്യതാ നയം", "ബന്ധപ്പെടുക", "ഭാഷ"),
    "ta-IN": ("தமிழ்", "Google Play-இல் பெறுக", "ஸ்கிரீன்ஷாட்கள்", "இந்த ஆப்ஸ் பற்றி", "அனைத்து ஆப்ஸ்", "தனியுரிமைக் கொள்கை", "தொடர்புக்கு", "மொழி"),
    "te-IN": ("తెలుగు", "Google Playలో పొందండి", "స్క్రీన్‌షాట్‌లు", "ఈ యాప్ గురించి", "అన్ని యాప్‌లు", "గోప్యతా విధానం", "సంప్రదించండి", "భాష"),
    "sw": ("Kiswahili", "Ipate kwenye Google Play", "Picha za skrini", "Kuhusu programu hii", "Programu zote", "Sera ya Faragha", "Wasiliana nasi", "Lugha"),
}
RTL = {"ar"}
KEYS = ("native", "play", "shots", "about", "all", "privacy", "contact", "language")

PRIVACY = {"time-call": "/privacy/timecall/", "gugu-rush": "/gugu-rush/privacy.html"}

# Google Play 교사 추천(Teacher Approved) 승인 앱. 구글 로고는 쓰지 않고 글자로만 표시한다
TEACHER_APPROVED = {
    "time-rush": {"ko-KR": "Google Play 교사 추천 앱", "en-US": "Teacher Approved on Google Play"},
}

# Play 카테고리 → schema.org applicationCategory
CATEGORY = {"EDUCATION": "EducationalApplication", "TOOLS": "UtilitiesApplication",
            "PRODUCTIVITY": "BusinessApplication", "FINANCE": "FinanceApplication",
            "LIFESTYLE": "LifestyleApplication", "PHOTOGRAPHY": "MultimediaApplication",
            "COMMUNICATION": "CommunicationApplication", "BOOKS_AND_REFERENCE": "ReferenceApplication"}


def e(s):
    return html.escape(s or "", quote=True)


def ui(code):
    return dict(zip(KEYS, UI[code]))


def page_url(slug, code):
    return f"/apps/{slug}/{LANGS[code]['dir']}/"


def default_lang(slug):
    langs = APPS[slug]["langs"]
    for c in ("ko-KR", "en-US"):
        if c in langs:
            return c
    return langs[0]


def img(url):
    return IMAGES[url.split("=")[0]]


def play_link(slug, code):
    return f"https://play.google.com/store/apps/details?id={APPS[slug]['package']}&hl={LANGS[code]['hl']}"


def category(cat):
    if not cat:
        return None
    if cat.startswith("GAME"):
        return "GameApplication"
    return CATEGORY.get(cat, "MobileApplication")


BULLET = re.compile(r"^\s*[■◆▶●★【\[]")


def render_full(text):
    """스토어 '자세한 설명' 을 문단 HTML 로. 한 줄짜리 ■/◆/【】 줄은 소제목으로."""
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        if len(lines) == 1 and BULLET.match(lines[0]) and len(lines[0]) <= 60:
            out.append(f"<h3>{e(lines[0].lstrip('■◆▶●★ ').strip())}</h3>")
            continue
        if BULLET.match(lines[0]) and len(lines[0]) <= 60 and len(lines) > 1:
            out.append(f"<h3>{e(lines[0].lstrip('■◆▶●★ ').strip())}</h3>")
            lines = lines[1:]
        out.append("<p>" + "<br>".join(e(l) for l in lines) + "</p>")
    return "\n        ".join(out)


CSS = """
    :root {
      --bg: #f7faff; --surface: #ffffff; --navy: #12275a; --blue: #2f8cff;
      --text: #15264a; --muted: #71809b; --line: #e4ebf5; --max: 1080px;
      --shadow: 0 12px 35px rgba(30, 63, 113, 0.08), 0 2px 8px rgba(30, 63, 113, 0.04);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; background: var(--bg); color: var(--text); line-height: 1.7;
      font-family: Pretendard, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans", Arial, sans-serif;
    }
    img { display: block; max-width: 100%; }
    a { color: inherit; text-decoration: none; }
    .wrap { width: min(calc(100% - 40px), var(--max)); margin-inline: auto; }
    .header { background: rgba(255,255,255,0.94); border-bottom: 1px solid var(--line); }
    .header .wrap { display: flex; align-items: center; justify-content: space-between; gap: 16px; min-height: 70px; }
    .brand img { width: 125px; height: 56px; object-fit: contain; object-position: left center; }
    .header nav { display: flex; gap: 20px; font-size: 14px; font-weight: 700; color: #32466d; }
    .header nav a:hover { color: var(--blue); }
    .hero { display: grid; grid-template-columns: 120px 1fr; gap: 28px; align-items: center; padding-block: 48px 32px; }
    .hero .icon { width: 120px; height: 120px; border-radius: 26px; box-shadow: var(--shadow); background: #fff; }
    h1 { margin: 0 0 8px; font-size: clamp(26px, 3.4vw, 38px); line-height: 1.25; letter-spacing: -0.03em; color: var(--navy); }
    .short { margin: 0 0 16px; font-size: 17px; color: #40577e; }
    .award { display: inline-block; margin: 0 0 16px; padding: 6px 14px; border-radius: 999px; background: #e6f6ec; color: #146c3a; font-size: 14px; font-weight: 800; }
    .meta { display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; font-size: 14px; color: var(--muted); }
    .play {
      display: inline-flex; align-items: center; gap: 8px; padding: 12px 20px; border-radius: 999px;
      background: var(--navy); color: #fff; font-weight: 800; font-size: 15px;
    }
    .play:hover { background: var(--blue); }
    .feature-img { width: 100%; height: auto; aspect-ratio: 1024 / 500; object-fit: cover; border-radius: 24px; box-shadow: var(--shadow); background: #edf3fb; }
    section { padding-block: 28px; }
    h2 { margin: 0 0 16px; font-size: 22px; color: var(--navy); letter-spacing: -0.02em; }
    .shots { display: flex; gap: 14px; overflow-x: auto; scroll-snap-type: x mandatory; padding-bottom: 10px; }
    .shots img {
      flex: 0 0 auto; width: 220px; height: auto; aspect-ratio: 9 / 16; object-fit: cover;
      border-radius: 16px; border: 1px solid var(--line); background: #fff; scroll-snap-align: start;
    }
    .about { background: var(--surface); border: 1px solid var(--line); border-radius: 24px; padding: 28px 32px; box-shadow: var(--shadow); }
    .about h3 { margin: 22px 0 6px; font-size: 17px; color: var(--navy); }
    .about p { margin: 0 0 12px; color: #2e4470; overflow-wrap: anywhere; }
    .langs { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; padding: 0; list-style: none; font-size: 14px; }
    .langs a { display: inline-block; padding: 6px 12px; border: 1px solid var(--line); border-radius: 999px; background: #fff; }
    .langs a[aria-current="page"] { background: var(--navy); color: #fff; border-color: var(--navy); }
    footer { margin-top: 40px; background: #fff; border-top: 1px solid var(--line); font-size: 13px; color: var(--muted); }
    footer .wrap { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px 24px; padding-block: 28px; }
    footer nav { display: flex; flex-wrap: wrap; gap: 8px 20px; font-weight: 700; color: #516380; }
    @media (max-width: 600px) {
      .wrap { width: calc(100% - 28px); }
      .hero { grid-template-columns: 1fr; gap: 18px; padding-top: 32px; }
      .hero .icon { width: 88px; height: 88px; border-radius: 20px; }
      .shots img { width: 160px; }
      .about { padding: 22px 18px; }
    }
"""


def build_page(slug, code):
    d = STORE[slug][code]
    t = ui(code)
    a = APPS[slug]
    lang = LANGS[code]["lang"]
    url = BASE + page_url(slug, code)
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{LANGS[c]["lang"]}" href="{BASE}{page_url(slug, c)}">' for c in a["langs"]
    ) + f'\n  <link rel="alternate" hreflang="x-default" href="{BASE}{page_url(slug, default_lang(slug))}">'
    feature = feature_image(slug, code)
    og_image = BASE + (feature or img(d["icon"]))
    ld = {
        "@context": "https://schema.org",
        "@type": "MobileApplication",
        "name": d["name"],
        "description": d["short"],
        "operatingSystem": "Android",
        "inLanguage": lang,
        "url": url,
        "image": BASE + img(d["icon"]),
        "installUrl": play_link(slug, code),
        "publisher": {"@type": "Organization", "name": "Lail Studio", "url": BASE + "/"},
    }
    if category(d.get("category")):
        ld["applicationCategory"] = category(d["category"])
    if d.get("screenshots"):
        ld["screenshot"] = [BASE + img(s) for s in d["screenshots"]]
    if d.get("rating") and d.get("ratingCount"):
        ld["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": round(float(d["rating"]), 1),
                                 "ratingCount": int(d["ratingCount"])}
    rating = ""
    if "aggregateRating" in ld:
        r = ld["aggregateRating"]
        rating = f'<span>★ {r["ratingValue"]} ({r["ratingCount"]:,})</span>'
    award = TEACHER_APPROVED.get(slug, {}).get(code, "")
    award_html = f'<p class="award">✓ {e(award)}</p>' if award else ""
    if award:
        ld["award"] = award
    shots = "\n          ".join(
        f'<img src="{img(s)}" alt="{e(d["name"])} — {e(t["shots"])} {i + 1}" width="440" height="782" loading="lazy" decoding="async">'
        for i, s in enumerate(d["screenshots"])
    )
    langs = "\n          ".join(
        f'<li><a href="{page_url(slug, c)}" hreflang="{LANGS[c]["lang"]}" lang="{LANGS[c]["lang"]}"'
        + (' aria-current="page"' if c == code else "") + f">{e(UI[c][0])}</a></li>"
        for c in a["langs"]
    )
    feature_html = (f'<img class="feature-img" src="{feature}" alt="{e(d["name"])}" width="1024" height="500">'
                    if feature else "")
    privacy = PRIVACY.get(slug, "/privacy")
    ld_json = json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/")
    dir_attr = ' dir="rtl"' if code in RTL else ""
    return f"""<!doctype html>
<html lang="{lang}"{dir_attr}>
<head>
  <meta charset="utf-8">
{GA_TAG}
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(d["name"])} | Lail Studio</title>
  <meta name="description" content="{e(d["short"])}">
  <link rel="canonical" href="{url}">
{alternates}
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Lail Studio">
  <meta property="og:title" content="{e(d["name"])}">
  <meta property="og:description" content="{e(d["short"])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{og_image}">
  <link rel="icon" href="{img(d["icon"])}">
  <script type="application/ld+json">
{ld_json}
  </script>
  <style>{CSS}  </style>
</head>
<body>
  <!-- 이 파일은 _build/build_pages.py 로 생성됩니다. 직접 고치지 말고 생성기를 수정하세요. -->
  <header class="header">
    <div class="wrap">
      <a class="brand" href="/" aria-label="Lail Studio"><img src="/assets/logo.png" alt="Lail Studio" width="125" height="56"></a>
      <nav>
        <a href="/#works">{e(t["all"])}</a>
        <a href="mailto:lailstudio.app@gmail.com">{e(t["contact"])}</a>
      </nav>
    </div>
  </header>
  <main class="wrap">
    <div class="hero">
      <img class="icon" src="{img(d["icon"])}" alt="{e(d["name"])}" width="120" height="120">
      <div>
        <h1>{e(d["name"])}</h1>
        <p class="short">{e(d["short"])}</p>
        {award_html}
        <div class="meta">
          <a class="play" href="{play_link(slug, code)}" rel="noopener">▶ {e(t["play"])}</a>
          {rating}
          <span>Lail Studio · Android</span>
        </div>
      </div>
    </div>
    {feature_html}
    <section aria-labelledby="shots">
      <h2 id="shots">{e(t["shots"])}</h2>
      <div class="shots">
          {shots}
      </div>
    </section>
    <section aria-labelledby="about">
      <h2 id="about">{e(t["about"])}</h2>
      <div class="about">
        {render_full(d["full"])}
      </div>
    </section>
    <section aria-labelledby="language">
      <h2 id="language">{e(t["language"])}</h2>
      <ul class="langs">
          {langs}
      </ul>
    </section>
  </main>
  <footer>
    <div class="wrap">
      <div>© {datetime.date.today().year} Lail Studio</div>
      <nav>
        <a href="/#works">{e(t["all"])}</a>
        <a href="{privacy}">{e(t["privacy"])}</a>
        <a href="mailto:lailstudio.app@gmail.com">{e(t["contact"])}</a>
      </nav>
    </div>
  </footer>
</body>
</html>
"""


_features = None


def load_features():
    global _features
    if _features is None:
        _features = load("features.json")
    return _features


def feature_image(slug, code):
    """대표 이미지 경로. 값이 dict 면 언어별 사이트 경로(없으면 default), 문자열이면 원본 주소."""
    v = load_features().get(slug)
    if isinstance(v, dict):
        return v.get(code) or v["default"]
    return IMAGES.get((v or "").split("=")[0])


def build_redirect(slug):
    target = page_url(slug, default_lang(slug))
    links = "\n".join(
        f'  <link rel="alternate" hreflang="{LANGS[c]["lang"]}" href="{BASE}{page_url(slug, c)}">' for c in APPS[slug]["langs"]
    )
    name = STORE[slug][default_lang(slug)]["name"]
    return f"""<!doctype html>
<html lang="{LANGS[default_lang(slug)]["lang"]}">
<head>
  <meta charset="utf-8">
  <title>{e(name)} | Lail Studio</title>
  <link rel="canonical" href="{BASE}{target}">
{links}
  <meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
  <!-- 이 파일은 _build/build_pages.py 로 생성됩니다. -->
  <p><a href="{target}">{e(name)}</a></p>
</body>
</html>
"""


def home_cards():
    cards = []
    for item in HOME:
        slug = item["slug"]
        code = default_lang(slug)
        d = STORE[slug][code]
        title = item.get("title") or d["name"]
        desc = item.get("desc") or d["short"]
        image = item.get("image") or feature_image(slug, code)
        href = f"/apps/{slug}/"
        cards.append(f"""        <article class="card">
          <div class="feature">
            <img src="{image}" alt="{e(title)}" loading="lazy">
          </div>
          <div class="info">
            <h2><a href="{href}">{e(title)}</a></h2>
            <p>{e(desc)}</p>
            <a class="card-link" href="{href}">자세히 보기</a>
          </div>
        </article>""")
    return "\n\n".join(cards)


def update_home():
    path = os.path.join(SITE, "index.html")
    s = open(path, encoding="utf-8").read()
    start, end = "<!-- APP-CARDS:START", "<!-- APP-CARDS:END -->"
    i, j = s.index(start), s.index(end)
    head = s[:i] + "<!-- APP-CARDS:START (_build/build_pages.py 가 생성) -->\n"
    s = head + home_cards() + "\n        " + s[j:]
    open(path, "w", encoding="utf-8").write(s)


def write_sitemap(today):
    static = [("/", "1.0"), ("/privacy.html", "0.3"), ("/gugu-rush/privacy.html", "0.3")]
    rows = [f"  <url>\n    <loc>{BASE}{p}</loc>\n    <lastmod>{today}</lastmod>\n    <priority>{pr}</priority>\n  </url>"
            for p, pr in static]
    for slug, a in APPS.items():
        alts = "\n".join(
            f'    <xhtml:link rel="alternate" hreflang="{LANGS[c]["lang"]}" href="{BASE}{page_url(slug, c)}"/>' for c in a["langs"]
        )
        for c in a["langs"]:
            rows.append(f"  <url>\n    <loc>{BASE}{page_url(slug, c)}</loc>\n{alts}\n    <lastmod>{today}</lastmod>\n    <priority>0.8</priority>\n  </url>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
           + "\n".join(rows) + "\n</urlset>\n")
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write(xml)


def main():
    missing = sorted({c for a in APPS.values() for c in a["langs"]} - set(UI))
    if missing:
        raise SystemExit(f"UI 문구 없는 언어: {missing}")
    out_dir = os.path.join(SITE, "apps")
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    count = 0
    for slug, a in APPS.items():
        os.makedirs(os.path.join(out_dir, slug), exist_ok=True)
        open(os.path.join(out_dir, slug, "index.html"), "w", encoding="utf-8").write(build_redirect(slug))
        for code in a["langs"]:
            p = os.path.join(out_dir, slug, LANGS[code]["dir"])
            os.makedirs(p, exist_ok=True)
            open(os.path.join(p, "index.html"), "w", encoding="utf-8").write(build_page(slug, code))
            count += 1
    update_home()
    write_sitemap(datetime.date.today().isoformat())
    print(f"pages={count} apps={len(APPS)}")


if __name__ == "__main__":
    main()
