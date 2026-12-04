"""«Jahon adabiyoti» korpusi indeksi: ibora professional tarjimalarda qanchalik uchraydi.

Korpus (repoga kirmaydi, tarqatilmaydi): BITIKCHI_JAHON_MANBA muhit o'zgaruvchisi yoki --korpus
  matn/JA_YYYY-MM.txt   — har son, "=====[sahifa N]=====" bilan bo'lingan, asosan kirillda
  katalog.csv           — har sondagi tarjima asarlar va boshlanish sahifasi
  skan_ro_yxat.txt      — OCR bilan o'qilgan sonlar (ў/қ/ғ/ҳ xatolari bo'lishi mumkin)

Indeks — SQLite FTS5 (bitta fayl). Matn lotinga o'giriladi (oʻ gʻ — U+02BB, tutuq — U+02BC),
shuning uchun so'rov ham, natija ham nashriyot imlosida.

Har sahifaga taxminiy asar biriktiriladi: shu sondagi boshlanish sahifasi ≤ shu sahifa bo'lgan
oxirgi katalog yozuvi. Katalogda faqat tarjimalar bor, o'zbek mualliflarining asarlari oldingi
tarjimaga "yopishib" qolishi mumkin — shuning uchun "taxminiy".
"""

from __future__ import annotations

import csv
import os
import re
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path

STANDART_INDEKS = Path(__file__).resolve().parent.parent / "korpus" / "jahon_adabiyoti.sqlite"
STANDART_KORPUS = Path(os.environ.get("BITIKCHI_JAHON_MANBA") or STANDART_INDEKS.parent / "manba" / "jahon_adabiyoti")

# --- kirill → lotin ----------------------------------------------------------
# Jahon_adabiyoti/skript/parallel.py dagi lotin() qoidalari asosida, so'z bo'yicha ishlaydi.

UNLILAR = set("аеёиоуэюяў")
HARFLAR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ж": "j", "з": "z", "и": "i", "й": "y",
    "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "ʼ", "ы": "i", "ь": "",
    "э": "e", "ю": "yu", "я": "ya", "ё": "yo", "ў": "oʻ", "қ": "q", "ғ": "gʻ", "ҳ": "h",
}
KIRILL_SOZ = re.compile(r"[А-Яа-яЁёЎўҚқҒғҲҳ]+")


def _soz_lotin(moslik: re.Match) -> str:
    soz = moslik.group(0)
    kichik = soz.lower()
    qismlar = []
    for joy, harf in enumerate(kichik):
        oldingi = kichik[joy - 1] if joy else ""
        if harf == "е":
            qismlar.append("ye" if (not oldingi or oldingi in UNLILAR or oldingi in "ъь") else "e")
        elif harf == "ц":
            qismlar.append("ts" if oldingi in UNLILAR else "s")
        else:
            qismlar.append(HARFLAR.get(harf, harf))
    natija = "".join(qismlar)
    if len(soz) > 1 and soz.isupper():
        return natija.upper()
    if soz[0].isupper() and natija:
        return natija[0].upper() + natija[1:]
    return natija


def kirill_lotin(matn: str) -> str:
    return KIRILL_SOZ.sub(_soz_lotin, matn)


def apostroflarni_tekisla(matn: str) -> str:
    """Lotin sonlardagi o'/g' va tutuqni nashriyot belgilariga keltiradi (ʼ ga tegmaydi)."""
    matn = re.sub(r"([oOgG])['`‘’]", "\\1ʻ", matn)
    return re.sub(r"(?<=\w)['`’](?=\w)", "ʼ", matn)


def sahifa_tozala(matn: str) -> str:
    matn = re.sub(r"(\w)-\n(\w)", r"\1\2", matn)  # satr oxiridagi bo'g'in ko'chirish
    return apostroflarni_tekisla(kirill_lotin(matn))


# --- indeks qurish -------------------------------------------------------------

SAHIFA_BOSHI = re.compile(r"^=====\[sahifa (\d+)\]=====\s*$", re.M)

SXEMA = """
CREATE TABLE sahifalar (
    id INTEGER PRIMARY KEY,
    son TEXT, sahifa INTEGER, ocr INTEGER,
    muallif TEXT, asar TEXT, asl_til TEXT, manba_til TEXT, holat TEXT
);
CREATE VIRTUAL TABLE matnlar USING fts5(
    matn, tokenize = "unicode61 remove_diacritics 0 tokenchars 'ʻʼ'"
);
CREATE TABLE malumot (kalit TEXT PRIMARY KEY, qiymat TEXT);
"""


def _katalog_oqi(korpus: Path) -> dict[str, list[tuple[int, dict]]]:
    """son → [(boshlanish sahifasi, yozuv)], sahifa bo'yicha tartiblangan."""
    natija: dict[str, list[tuple[int, dict]]] = {}
    yol = korpus / "katalog.csv"
    if not yol.exists():
        return natija
    with yol.open(encoding="utf-8-sig", newline="") as fayl:
        for qator in csv.DictReader(fayl):
            try:
                bosh = int(qator["pdf_sahifa"])
            except (KeyError, ValueError):
                continue
            natija.setdefault(qator["son"], []).append((bosh, qator))
    for royxat in natija.values():
        royxat.sort(key=lambda juft: juft[0])
    return natija


def _asar_top(royxat: list[tuple[int, dict]], sahifa: int) -> dict:
    topilgan = {}
    for bosh, qator in royxat:
        if bosh > sahifa:
            break
        topilgan = qator
    return topilgan


# --- PDF → matn ---------------------------------------------------------------
# Jurnalning eski sonlari cp1251 asosidagi o'zbek kirill shriftlarida terilgan: Ў ў Қ қ Ғ ғ Ҳ ҳ
# PDF matnida boshqa (Latin-1) belgilar bo'lib chiqadi — shu jadval bilan tiklanadi.
ESKI_SHRIFT = {0xA4: "Ў", 0xB4: "ў", 0xB5: "ҳ", 0xA3: "Қ", 0xA5: "Ҳ", 0xB3: "қ", 0xA2: "Ғ", 0xB2: "ғ",
               0xB1: "ё", 0xA8: "Ё", 0xB8: "ё"}
SKANER_CHEGARASI = 200  # sahifada o'rtacha shundan kam belgi — matnsiz (skaner) son, OCR kerak


def _eski_shriftmi(matn: str) -> bool:
    lotin1 = sum(1 for belgi in matn if 0xC0 <= ord(belgi) <= 0xFF)
    kirill = sum(1 for belgi in matn if 0x400 <= ord(belgi) <= 0x4FF)
    return lotin1 > 200 and lotin1 > kirill


def _eski_shriftni_tuzat(matn: str) -> str:
    natija = []
    for belgi in matn:
        kod = ord(belgi)
        if kod in ESKI_SHRIFT:
            natija.append(ESKI_SHRIFT[kod])
        elif 0xA0 <= kod <= 0xFF:
            natija.append(bytes([kod]).decode("cp1251", errors="replace"))
        else:
            natija.append(belgi)
    return "".join(natija)


def pdf_matnga(pdf_papka: Path, korpus: Path = STANDART_KORPUS) -> dict:
    """JA_YYYY-MM.pdf → <korpus>/matn/JA_YYYY-MM.txt, har sahifa «=====[sahifa N]=====» bilan.

    Tayyor matn fayllari qayta yozilmaydi. Matni deyarli yo'q sonlar (skaner) qaytariladi: ularni OCR
    bilan o'qib, nomini skan_ro_yxat.txt ga yozing.
    """
    import pymupdf

    matn_papka = korpus / "matn"
    matn_papka.mkdir(parents=True, exist_ok=True)
    yozildi, skaner = 0, []
    for pdf in sorted(pdf_papka.glob("JA_*.pdf")):
        chiqish = matn_papka / (pdf.stem + ".txt")
        if chiqish.exists() and chiqish.stat().st_size > 0:
            continue
        hujjat = pymupdf.open(pdf)
        sahifalar = [sahifa.get_text() for sahifa in hujjat]
        matn = "\n".join(f"\n=====[sahifa {raqam}]=====\n{sahifa}" for raqam, sahifa in enumerate(sahifalar, start=1))
        if _eski_shriftmi(matn):
            matn = _eski_shriftni_tuzat(matn)
        chiqish.write_text(matn, encoding="utf-8")
        yozildi += 1
        if sum(len(sahifa.strip()) for sahifa in sahifalar) < SKANER_CHEGARASI * max(len(sahifalar), 1):
            skaner.append(pdf.stem)
    return {"yozildi": yozildi, "skaner": skaner}


def indeks_qur(korpus: Path = STANDART_KORPUS, indeks: Path = STANDART_INDEKS) -> dict:
    matn_papka = korpus / "matn"
    fayllar = sorted(matn_papka.glob("JA_*.txt"))
    if not fayllar:
        raise SystemExit(f"Korpus matnlari topilmadi: {matn_papka}")
    katalog = _katalog_oqi(korpus)
    skan_yol = korpus / "skan_ro_yxat.txt"
    ocr_sonlar = set(skan_yol.read_text(encoding="utf-8").split()) if skan_yol.exists() else set()

    indeks.parent.mkdir(parents=True, exist_ok=True)
    vaqtincha = indeks.with_suffix(".tmp")
    vaqtincha.unlink(missing_ok=True)
    baza = sqlite3.connect(vaqtincha)
    baza.executescript(SXEMA)

    boshlanish = time.time()
    sahifa_soni = belgi_soni = 0
    for tartib, fayl in enumerate(fayllar, start=1):
        son = fayl.stem.removeprefix("JA_")
        matn = fayl.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        qismlar = SAHIFA_BOSHI.split(matn)  # ['', '1', matn1, '2', matn2, ...]
        royxat = katalog.get(son, [])
        for joy in range(1, len(qismlar) - 1, 2):
            sahifa = int(qismlar[joy])
            toza = sahifa_tozala(qismlar[joy + 1]).strip()
            if len(toza) < 40:
                continue
            asar = _asar_top(royxat, sahifa)
            kursor = baza.execute(
                "INSERT INTO sahifalar (son, sahifa, ocr, muallif, asar, asl_til, manba_til, holat)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (son, sahifa, int(fayl.stem in ocr_sonlar), asar.get("muallif", ""),
                 asar.get("asar_asl") or asar.get("asar_uz", ""), asar.get("asl_til", ""),
                 asar.get("manba_til", ""), asar.get("holat", "")),
            )
            baza.execute("INSERT INTO matnlar (rowid, matn) VALUES (?, ?)", (kursor.lastrowid, toza))
            sahifa_soni += 1
            belgi_soni += len(toza)
        if tartib % 20 == 0 or tartib == len(fayllar):
            baza.commit()
            print(f"  {tartib}/{len(fayllar)} son, {sahifa_soni} sahifa, {time.time() - boshlanish:.0f} s", flush=True)

    baza.execute("INSERT INTO matnlar (matnlar) VALUES ('optimize')")
    malumot = {
        "korpus": str(korpus), "sonlar": str(len(fayllar)), "sahifalar": str(sahifa_soni),
        "belgilar": str(belgi_soni), "qurilgan": time.strftime("%Y-%m-%d %H:%M"),
    }
    baza.executemany("INSERT INTO malumot VALUES (?, ?)", malumot.items())
    baza.commit()
    baza.close()
    vaqtincha.replace(indeks)
    return malumot


# --- qidiruv ---------------------------------------------------------------------

SOZ_BELGI = r"[\wʻʼ]"


@dataclass
class Natija:
    ibora: str
    uchrash: int = 0
    sahifalar: int = 0
    sonlar: int = 0
    misollar: list[dict] = field(default_factory=list)


def _sozlarga(ibora: str) -> list[str]:
    toza = apostroflarni_tekisla(kirill_lotin(ibora)).lower()
    return re.findall(r"[\wʻʼ]+\*?", toza)


def _fts_sorov(sozlar: list[str]) -> str:
    qismlar = []
    for soz in sozlar:
        asos = soz.rstrip("*")
        qismlar.append(f'"{asos}"' + (" *" if soz.endswith("*") else ""))
    return " + ".join(qismlar)


def _regex(sozlar: list[str]) -> re.Pattern:
    qismlar = []
    for soz in sozlar:
        asos = re.escape(soz.rstrip("*"))
        qismlar.append(asos + (SOZ_BELGI + "*" if soz.endswith("*") else ""))
    return re.compile(rf"(?<!{SOZ_BELGI})" + r"[^\wʻʼ]+".join(qismlar) + rf"(?!{SOZ_BELGI})", re.I)


class Korpus:
    def __init__(self, indeks: Path = STANDART_INDEKS):
        if not indeks.exists():
            raise SystemExit(f"Korpus indeksi yo'q: {indeks}\nAvval: python bitikchi.py korpus-qur")
        self.baza = sqlite3.connect(f"file:{indeks.as_posix()}?mode=ro", uri=True)

    def malumot(self) -> dict:
        return dict(self.baza.execute("SELECT kalit, qiymat FROM malumot"))

    def sana(self, ibora: str, misol: int = 3, ocrsiz: bool = False,
             muallifsiz: str = "", kontekst: int = 70) -> Natija:
        """Iborani sanaydi. Oxiri * bo'lgan so'z — qo'shimchali shakllar ham (daraja* → darajada, darajasi).

        muallifsiz — shu muallifning asarlari sanalmaydi (o'sha asarning tarjimasidan ko'chirmaslik uchun).
        """
        sozlar = _sozlarga(ibora)
        natija = Natija(ibora=" ".join(sozlar))
        if not sozlar:
            return natija
        shart, qiymatlar = "matnlar MATCH ?", [_fts_sorov(sozlar)]
        if ocrsiz:
            shart += " AND s.ocr = 0"
        if muallifsiz:
            shart += " AND s.muallif NOT LIKE ?"
            qiymatlar.append(f"%{muallifsiz}%")
        qatorlar = self.baza.execute(
            "SELECT s.son, s.sahifa, s.muallif, s.asar, s.ocr, matnlar.matn FROM matnlar"
            f" JOIN sahifalar s ON s.id = matnlar.rowid WHERE {shart}",
            qiymatlar,
        )
        andoza = _regex(sozlar)
        sonlar = set()
        for son, sahifa, muallif, asar, ocr, matn in qatorlar:
            topildi = list(andoza.finditer(matn))
            if not topildi:
                continue
            natija.uchrash += len(topildi)
            natija.sahifalar += 1
            sonlar.add(son)
            if len(natija.misollar) < misol:
                bosh, oxir = topildi[0].span()
                parcha = matn[max(0, bosh - kontekst):oxir + kontekst]
                natija.misollar.append({
                    "son": son, "sahifa": sahifa, "muallif": muallif, "asar": asar, "ocr": bool(ocr),
                    "matn": re.sub(r"\s+", " ", parcha).strip(),
                })
        natija.sonlar = len(sonlar)
        return natija
