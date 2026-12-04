#!/usr/bin/env python3
"""bilsemnova.com/kunye/ sayfasının bilgilerini (site/src/data/kunye.ts) doldurur.

Ad, adres ve e-posta uygulamanın gizlilik politikasındaki "veri sorumlusu" bölümünden okunur;
künye ile yasal metinler böylece hep aynı kalır. Betik kunye.ts'yi her seferinde baştan yazar:
adres değişirse önce yasal metinleri güncelleyin, sonra betiği yeniden çalıştırın.

Değerleri yalnız çalıştıran kişi görür; yazmadan önce onay ister.

Kullanım (site klasöründe):
  python3 araclar/kunye_doldur.py <uygulama deposu>/docs/yasal/gizlilik.md
  python3 araclar/kunye_doldur.py <gizlilik.md> --telefon "0 212 000 00 00"
  python3 araclar/kunye_doldur.py --denetle      # dolu mu? Değer yazdırmaz.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HEDEF = Path(__file__).resolve().parent.parent / "src" / "data" / "kunye.ts"

BASLIK = """\
// /kunye/ sayfasının içerik sağlayıcı bilgileri (5651 sayılı Kanun m.3, Yönetmelik m.5).
// Elle düzenlemeyin: site/araclar/kunye_doldur.py bu dosyayı uygulamanın gizlilik politikasındaki
// veri sorumlusu bilgilerinden baştan yazar; künye ile yasal metinler böylece hep aynı kalır.
// Köşeli parantezli değer = henüz doldurulmadı. O durumda yayın derlemesi (astro build) bilerek durur.
"""

YER_TUTUCU = re.compile(r"\[[^\]]*\]")
EPOSTA = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)
TELEFON = re.compile(r"^\+?[0-9 ()-]{7,20}$")


def dur(mesaj: str) -> None:
    print(f"HATA: {mesaj}\nHiçbir dosya değişmedi.", file=sys.stderr)
    sys.exit(1)


def temizle(metin: str) -> str:
    """Markdown işaretlerini ve fazla boşlukları atar."""
    metin = metin.strip().rstrip("\\").replace("**", "").replace("__", "")
    return re.sub(r"\s+", " ", metin).strip()


def oku(gizlilik: Path) -> dict[str, str]:
    try:
        satirlar = gizlilik.read_text(encoding="utf-8").splitlines()
    except OSError as hata:
        dur(f"{gizlilik} okunamadı ({hata.strerror}).")
    basliklar = [i for i, s in enumerate(satirlar) if s.rstrip().endswith("veri sorumlusu:")]
    if len(basliklar) != 1:
        dur(f"{gizlilik.name} içinde tek bir 'veri sorumlusu:' satırı bekleniyordu, {len(basliklar)} bulundu.")
    i = basliklar[0] + 1
    while i < len(satirlar) and not satirlar[i].strip():
        i += 1
    if i >= len(satirlar):
        dur("'veri sorumlusu:' satırından sonra ad/unvan satırı yok.")
    bilgi = {"ad": temizle(satirlar[i])}
    for satir in satirlar[i + 1 : i + 6]:
        if not satir.strip():
            break
        if satir.startswith("Adres:"):
            bilgi["adres"] = temizle(satir[len("Adres:") :])
        elif satir.startswith("E-posta:"):
            bilgi["eposta"] = temizle(satir[len("E-posta:") :])
    for alan in ("adres", "eposta"):
        if not bilgi.get(alan):
            dur(f"Ad/unvan satırının hemen altında '{'Adres:' if alan == 'adres' else 'E-posta:'}' satırı bulunamadı.")
    return bilgi


def denetle_degerler(bilgi: dict[str, str]) -> None:
    for alan, deger in bilgi.items():
        if alan == "telefon" and not deger:
            continue
        if not deger or YER_TUTUCU.search(deger):
            dur(f"'{alan}' boş ya da köşeli parantezli yer tutucu. Yasal metinler doldurulmuş mu?")
        if len(deger) > 200 or any(ord(c) < 32 for c in deger):
            dur(f"'{alan}' beklenmedik biçimde (çok uzun ya da denetim karakteri içeriyor).")
    if not EPOSTA.match(bilgi["eposta"]):
        dur("E-posta adresi geçerli görünmüyor.")
    if bilgi["telefon"] and not TELEFON.match(bilgi["telefon"]):
        dur("Telefon yalnız rakam, boşluk, +, ( ) ve - içerebilir.")


def dosya_metni(bilgi: dict[str, str]) -> str:
    j = lambda deger: json.dumps(deger, ensure_ascii=False)  # noqa: E731 (TS string sözdizimiyle aynı)
    return (
        BASLIK
        + "export const KUNYE = {\n"
        + f"  ad: {j(bilgi['ad'])},\n"
        + f"  adres: {j(bilgi['adres'])},\n"
        + f"  eposta: {j(bilgi['eposta'])},\n"
        + "  // Boşsa sayfada telefon satırı çıkmaz.\n"
        + f"  telefon: {j(bilgi['telefon'])},\n"
        + "};\n"
    )


def yaz(metin: str) -> None:
    tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=HEDEF.parent, delete=False, suffix=".tmp")
    with tmp:
        tmp.write(metin)
    os.replace(tmp.name, HEDEF)


def denetle_dosya() -> int:
    """Değerleri yazdırmadan kunye.ts'nin dolu olup olmadığını söyler."""
    metin = HEDEF.read_text(encoding="utf-8")
    eksik = [alan for alan in ("ad", "adres", "eposta") if re.search(rf'^\s*{alan}: "(\[[^"]*\])?",$', metin, re.M)]
    telefon = re.search(r'^\s*telefon: "[^"]+",$', metin, re.M) is not None
    if eksik:
        print(f"Künye DOLDURULMAMIŞ: {', '.join(eksik)} boş ya da yer tutucu.")
        return 1
    print(f"Künye dolu (ad, adres, e-posta; telefon: {'var' if telefon else 'yok'}).")
    return 0


def main() -> int:
    ayr = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ayr.add_argument("gizlilik", nargs="?", type=Path, help="uygulama deposundaki docs/yasal/gizlilik.md")
    ayr.add_argument("--telefon", default="", help="künyede gösterilecek telefon (verilmezse telefon satırı çıkmaz)")
    ayr.add_argument("--evet", action="store_true", help="onay sormadan yaz")
    ayr.add_argument("--denetle", action="store_true", help="yalnız denetle; değer yazdırmaz")
    arg = ayr.parse_args()

    if arg.denetle:
        return denetle_dosya()
    if arg.gizlilik is None:
        ayr.error("gizlilik.md yolu gerekli (ya da --denetle).")

    bilgi = oku(arg.gizlilik.expanduser())
    bilgi["telefon"] = temizle(arg.telefon)
    denetle_degerler(bilgi)

    # Ad ve adres yalnız gerçek bir terminalde gösterilir; günlüğe ya da başka bir araca düşmez.
    terminal = sys.stdin.isatty() and sys.stdout.isatty()
    if not arg.evet and not terminal:
        dur("Onay için terminalde çalıştırın (ya da --evet).")
    if terminal:
        print("bilsemnova.com/kunye/ sayfasında HERKESE AÇIK yayımlanacak bilgiler:\n")
        print(f"  Ad / unvan : {bilgi['ad']}")
        print(f"  Adres      : {bilgi['adres']}")
        print(f"  E-posta    : {bilgi['eposta']}")
        print(f"  Telefon    : {bilgi['telefon'] or '(yok, satır gösterilmez)'}\n")
    if not arg.evet:
        if input("Doğru mu? Yazılsın mı? [e/H] ").strip().lower() not in ("e", "evet"):
            print("Vazgeçildi, hiçbir dosya değişmedi.")
            return 1

    yaz(dosya_metni(bilgi))
    print(f"\nYazıldı: {HEDEF}")
    return denetle_dosya()


if __name__ == "__main__":
    sys.exit(main())
