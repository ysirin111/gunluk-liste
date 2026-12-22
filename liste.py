"""Titles published today on two sites, written as one small page.

Reads each site's sitemap, opens only the pages it has not seen before and keeps the ones dated today (Istanbul).
The site addresses come from the environment (A_SITESI, B_SITESI) and are never written to the state, the page or the
log: this repository is public. Standard library only.
"""
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ISTANBUL = timezone(timedelta(hours=3))
AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
GUNLER = "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar".split()
SITELER = {"a": "Bi-Ha", "b": "Bi-Bu"}


def getir(url):
    istek = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; gunluk-liste/1.0)"})
    with urllib.request.urlopen(istek, timeout=25) as y:
        return y.read().decode("utf-8", "replace")


def kimlik(url):
    return hashlib.sha256(url.encode()).hexdigest()[:16]


def oku(govde):
    """(title, publication time) of a page; the time is None on pages that are not articles."""
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", govde, re.S)
    zaman = re.search(r'"datePublished":"([^"]+)"', govde) or re.search(
        r'meta__published[^>]*>.*?datetime="([^"]+)"', govde, re.S)
    baslik = " ".join(html.unescape(re.sub(r"<[^>]+>", "", h1[1])).split()) if h1 else ""
    return baslik, istanbul(zaman[1]) if zaman else None


def istanbul(zaman):
    """The same moment on Istanbul's clock; a bare date stays as it is."""
    t = datetime.fromisoformat(zaman)
    return t.astimezone(ISTANBUL).isoformat() if t.tzinfo else zaman


def dene(get, url):
    try:
        return get(url)
    except Exception as hata:  # any network failure: the page is tried again on the next run
        print("okunamadı:", type(hata).__name__)  # the type only: the message can carry the address
        return None


def site_guncelle(eski, kok, bugun, get):
    harita = dene(get, kok + "/sitemap.xml") or ""
    adresler = re.findall(r"<loc>([^<]+)</loc>", harita)
    if not adresler or "</urlset>" not in harita:  # an answer that is cut off would empty the list
        print("bir siteye ulaşılamadı, listesi olduğu gibi kaldı")
        return {"bugun": [y for y in eski.get("bugun", []) if y["z"][:10] == bugun], "gorulen": eski.get("gorulen", [])}
    kimlikler = {kimlik(u): u for u in map(html.unescape, adresler)}
    gorulen = set(eski.get("gorulen", [])) & kimlikler.keys()
    yeni_kimlik = [k for k in kimlikler if k not in gorulen]
    with ThreadPoolExecutor(1 if len(yeni_kimlik) < 5 else 8) as havuz:
        govdeler = list(havuz.map(lambda k: dene(get, kimlikler[k]), yeni_kimlik))
    yeni = []
    for k, govde in zip(yeni_kimlik, govdeler):
        if govde is None:
            continue
        baslik, zaman = oku(govde)
        if not baslik:  # not the page itself (maintenance): read it again on the next run
            continue
        gorulen.add(k)
        if zaman and zaman[:10] == bugun:
            yeni.append({"k": k, "t": baslik, "z": zaman})
    yeni.sort(key=lambda y: y["z"], reverse=True)
    kalan = [y for y in eski.get("bugun", []) if y["z"][:10] == bugun and y["k"] in kimlikler]
    return {"bugun": yeni + kalan, "gorulen": sorted(gorulen)}


def guncelle(durum, siteler, bugun, get=getir):
    return {"gun": bugun, **{ad: site_guncelle(durum.get(ad, {}), kok, bugun, get) for ad, kok in siteler.items()}}


def sayfa(durum):
    g = date.fromisoformat(durum["gun"])
    bolumler = ""
    for ad, isim in SITELER.items():
        yazilar = durum[ad]["bugun"]
        liste = "".join(f"<li>{html.escape(y['t'], quote=False)}</li>" for y in yazilar)
        icerik = f"<ul>{liste}</ul>" if yazilar else "<p>Bugün henüz içerik yok.</p>"
        bolumler += f"<section><h2>{isim} <span>{len(yazilar)}</span></h2>{icerik}</section>\n"
    tarih = f"{g.day} {AYLAR[g.month - 1]} {g.year} {GUNLER[g.weekday()]}"
    return SABLON.replace("%TARIH%", tarih).replace("%BOLUMLER%", bolumler)


SABLON = """<!doctype html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<meta http-equiv="refresh" content="300">
<title>Günlük liste</title>
<style>
:root { color-scheme: light dark; --zemin: #fff; --yazi: #1c1c1e; --soluk: #6b6b70; --cizgi: #e3e3e6; }
@media (prefers-color-scheme: dark) { :root { --zemin: #161618; --yazi: #ececee; --soluk: #9a9aa0; --cizgi: #2e2e32; } }
* { box-sizing: border-box; margin: 0; }
body { max-width: 1080px; margin: 0 auto; padding: 28px 20px 60px; background: var(--zemin); color: var(--yazi); font: 16px/1.45 system-ui, sans-serif; }
h1 { font-size: 20px; font-weight: 600; }
main { display: grid; gap: 36px 48px; margin-top: 28px; }
@media (min-width: 800px) { main { grid-template-columns: 1fr 1fr; align-items: start; } }
h2 { padding-bottom: 10px; border-bottom: 2px solid var(--yazi); font-size: 18px; font-weight: 600; }
h2 span { color: var(--soluk); font-weight: 400; }
ul { padding: 0; list-style: none; }
li { padding: 11px 0; border-bottom: 1px solid var(--cizgi); overflow-wrap: anywhere; }
p { padding: 11px 0; color: var(--soluk); }
</style>
</head>
<body>
<h1>%TARIH%</h1>
<main>
%BOLUMLER%</main>
</body>
</html>
"""


def main():
    siteler = {ad: os.environ[f"{ad.upper()}_SITESI"].rstrip("/") for ad in SITELER}
    durum_yolu, cikti = Path("durum.json"), Path(sys.argv[1] if len(sys.argv) > 1 else "cikti")
    durum = json.loads(durum_yolu.read_text("utf-8")) if durum_yolu.exists() else {}
    durum = guncelle(durum, siteler, datetime.now(ISTANBUL).date().isoformat())
    durum_yolu.write_text(json.dumps(durum, ensure_ascii=False, indent=0) + "\n", "utf-8")
    cikti.mkdir(exist_ok=True)
    (cikti / "index.html").write_text(sayfa(durum), "utf-8")
    print(", ".join(f"{isim}: {len(durum[ad]['bugun'])}" for ad, isim in SITELER.items()))


if __name__ == "__main__":
    main()
