"""Namunalar banki: muharrirning haqiqiy tahrirlari (oldin → keyin) va «tegmang» namunalari.

Manbalar (bank_qur):
  1. Ikki versiya farqi — gaplar juftlanadi, o'zgarganlari tahrir namunasi bo'ladi
     (docx boblar: tahrirlangan → yakuniy; PDF: tarjimon varianti → bosma kitob).
  2. Tahririy ekspertiza qaydlari (tahrir_*.docx): tavsiya bosma kitobda qo'llangan
     bo'lsa — qabul qilingan namuna, qo'llanmagan bo'lsa — rad etilgan; «YUTUQ» — tegmang namunasi.
Sinov uchun ajratilgan boblar (sinov_boblari) bankka kirmaydi.

Tanlash (Bank.tanla): abzatsga so'z o'zaklari bo'yicha eng o'xshash qabul qilingan tahrirlar
va «tegmang» namunalari. Model qayta o'qitilmaydi — namunalar har abzats ko'rsatmasiga qo'shiladi.
"""

from __future__ import annotations

import difflib
import glob
import json
import math
import re
from collections import Counter
from pathlib import Path

from .kirish import imlo_belgilarini_tekisla

STANDART_BANK = Path(__file__).resolve().parent.parent / "bank" / "namunalar.jsonl"
SOZ = re.compile(r"[\wʻʼ-]+")
GAP_CHEGARASI = re.compile(r"(?<=[.!?…»”])\s+(?=[«“\"—A-ZOGSCʻ0-9])")


def toza(matn: str) -> str:
    matn = matn.replace("‘", "ʻ").replace("’", "ʼ").replace("‑", "-").replace("‐", "-")
    return re.sub(r"\s+", " ", imlo_belgilarini_tekisla(matn)).strip()


def sozlar(matn: str) -> list[str]:
    return SOZ.findall(matn.lower())


def gaplar(matn: str) -> list[str]:
    return [gap.strip() for gap in GAP_CHEGARASI.split(toza(matn)) if gap.strip()]


def oxshashlik(birinchi: str, ikkinchi: str) -> float:
    return difflib.SequenceMatcher(None, sozlar(birinchi), sozlar(ikkinchi), autojunk=False).ratio()


def gaplarni_juftla(oldin: list[str], keyin: list[str], oyna: int = 25, chegara: float = 0.45):
    """Tartibni saqlagan holda har bir «oldin» gapiga «keyin»dagi eng o'xshash gapni topadi."""
    juftlar, joy = [], 0
    for gap in oldin:
        eng, eng_ball = None, 0.0
        for nomzod in range(joy, min(len(keyin), joy + oyna)):
            ball = oxshashlik(gap, keyin[nomzod])
            if ball > eng_ball:
                eng, eng_ball = nomzod, ball
        if eng is not None and eng_ball >= chegara:
            juftlar.append((gap, keyin[eng], eng_ball))
            joy = eng + 1
    return juftlar


def _tahrir_yozuvlari(juftlar, manba: str, kitob: str, bob: str) -> list[dict]:
    natija = []
    for oldin, keyin, ball in juftlar:
        soni, keyin_soni = len(sozlar(oldin)), len(sozlar(keyin))
        # Faqat so'zlari o'zgargan juftlar: tinish, tire turi, bo'sh joy farqi uslub namunasi emas.
        # Juftlash ishonchli bo'lsin: o'xshashlik ≥ 0,55 va uzunlik nisbati 0,6–1,6.
        if sozlar(oldin) == sozlar(keyin) or not (5 <= soni <= 60) or not (0.55 <= ball < 0.98):
            continue
        if not (0.6 <= keyin_soni / soni <= 1.6):
            continue
        natija.append({"turi": "tahrir", "manba": manba, "kitob": kitob, "bob": bob,
                       "oldin": oldin, "keyin": keyin, "oxshashlik": round(ball, 3),
                       "tur": "", "sabab": "", "qabul": True})
    return natija


# --- manbalar ------------------------------------------------------------------

def docx_juftlik(ildiz: Path, kitob: str = "", sinov_boblari=()) -> list[dict]:
    """Kitob papkasi: Tahrir/1. Tahrirlangan boblar → Tahrir/2. Yakuniy tahrir."""
    kitob = kitob or ildiz.name
    import docx

    def oqi(fayl):
        qatorlar = [p.text.strip() for p in docx.Document(fayl).paragraphs if p.text.strip()]
        oxir = next((i for i, qator in enumerate(qatorlar) if qator.startswith("Dastlab 20")), len(qatorlar))
        return " ".join(qatorlar[2:oxir])

    natija = []
    for fayl in sorted(glob.glob(str(ildiz / "Tahrir" / "1. Tahrirlangan boblar" / "*.docx"))):
        raqam = Path(fayl).name[:3]
        if raqam in sinov_boblari:
            continue
        yakuniy = glob.glob(str(ildiz / "Tahrir" / "2. Yakuniy tahrir" / f"{raqam}-*.docx"))
        if not yakuniy:
            continue
        juftlar = gaplarni_juftla(gaplar(oqi(fayl)), gaplar(oqi(yakuniy[0])))
        natija += _tahrir_yozuvlari(juftlar, "docx: tahrirlangan → yakuniy", kitob, raqam)
    return natija


def pdf_juftlik(tarjimon_pdf: Path, bosma_pdf: Path, kitob: str = "", sinov_boblari=()) -> list[dict]:
    """PDF: tarjimon varianti → bosma kitob, bob-ma-bob."""
    kitob = kitob or bosma_pdf.stem
    from .pdf_matn import abzatslar, boblar

    andoza = r"(19[67]\d|TUN|SUBH)"
    oldin_boblar, keyin_boblar = boblar(tarjimon_pdf, andoza), boblar(bosma_pdf, andoza)
    natija = []
    for nom, sahifalar in oldin_boblar.items():
        if nom in sinov_boblari or nom not in keyin_boblar:
            continue
        oldin = gaplar(" ".join(abzatslar(tarjimon_pdf, sahifalar)))
        keyin = gaplar(" ".join(abzatslar(bosma_pdf, keyin_boblar[nom])))
        natija += _tahrir_yozuvlari(gaplarni_juftla(oldin, keyin), "pdf: tarjimon → bosma", kitob, nom)
    return natija


def _iqtibos(matn: str) -> str:
    """“...matn...” → matn (qo'shtirnoq va uch nuqtasiz)."""
    matn = toza(matn).strip("“”\"«» ")
    return re.sub(r"^(\.\.\.|…)\s*|\s*(\.\.\.|…)$", "", matn).strip("“”\"«» ")


def ekspertiza(papka: Path, bosma_matni: str, kitob: str = "", sinov_boblari=()) -> list[dict]:
    """tahrir_YYYY.docx jadvallari: № | Bet | Bet asl | Xato kodi | Jiddiylik | Asl | Tarjimada | Izoh | Tavsiya."""
    import docx

    bosma = " ".join(sozlar(toza(bosma_matni)))
    natija = []
    for fayl in sorted(glob.glob(str(papka / "tahrir_1*.docx"))):
        bob = Path(fayl).stem.removeprefix("tahrir_")
        if bob.split("_")[0] in sinov_boblari:
            continue
        for jadval in docx.Document(fayl).tables:
            bolim = ""
            for qator in jadval.rows[1:]:
                kataklar = [katak.text.strip() for katak in qator.cells]
                if len(set(kataklar)) == 1:
                    bolim = kataklar[0].upper()  # bo'lim sarlavhasi: «YAQIN … O'QISH» yoki «TIZIMLI …»
                    continue
                # Faqat aniq parchali «yaqin o'qish» qaydlari; tizimli (global) hisoblar emas.
                if len(kataklar) < 9 or "YAQIN" not in bolim:
                    continue
                kod, jiddiylik, asl, tarjimada, izoh, tavsiya = kataklar[3:9]
                parcha = _iqtibos(tarjimada)
                if len(sozlar(parcha)) < 3:
                    continue
                yutuq = "YUTUQ" in (kod + jiddiylik).upper()
                # «...» bilan qisqartirilgan parcha — har bir bo'lagi alohida qidiriladi.
                bolaklar = [" ".join(sozlar(bolak)) for bolak in re.split(r"\.\.\.|…", parcha) if len(sozlar(bolak)) >= 2]
                saqlangan = bool(bolaklar) and all(bolak in bosma for bolak in bolaklar)
                natija.append({
                    "turi": "tegmang" if yutuq else "tahrir",
                    "manba": "pdf: ekspertiza", "kitob": kitob or papka.name, "bob": bob,
                    "asl": asl, "oldin": parcha, "keyin": toza(tavsiya), "tur": kod, "sabab": toza(izoh),
                    # YUTUQ — kitobda o'zgarmay qolgani kutiladi; boshqalari — o'zgargan bo'lsa qabul qilingan.
                    "qabul": saqlangan if yutuq else not saqlangan,
                })
    return natija


def bank_qur(chiqish: Path = STANDART_BANK, *, docx_papka: Path | None = None, tarjimon_pdf: Path | None = None,
             bosma_pdf: Path | None = None, ekspertiza_papka: Path | None = None, kitob: str = "",
             sinov_boblari=()) -> dict:
    yozuvlar = []
    if docx_papka:
        yozuvlar += docx_juftlik(docx_papka, kitob, sinov_boblari)
    if tarjimon_pdf and bosma_pdf:
        yozuvlar += pdf_juftlik(tarjimon_pdf, bosma_pdf, kitob, sinov_boblari)
        if ekspertiza_papka:
            import pymupdf
            bosma = " ".join(sahifa.get_text() for sahifa in pymupdf.open(bosma_pdf))
            yozuvlar += ekspertiza(ekspertiza_papka, bosma.replace("\xad\n", "").replace("\xad", ""),
                                   kitob or bosma_pdf.stem, sinov_boblari)
    chiqish.parent.mkdir(parents=True, exist_ok=True)
    with chiqish.open("w", encoding="utf-8") as fayl:
        for yozuv in yozuvlar:
            fayl.write(json.dumps(yozuv, ensure_ascii=False) + "\n")
    return dict(Counter((yozuv["manba"], yozuv["turi"], yozuv["qabul"]) for yozuv in yozuvlar))


def qarorlardan(ish: Path, qarorlar: dict, sozlamalar: dict, bandlar: list[dict], natijalar: dict) -> list[dict]:
    """Muharrir qarorlari → bank yozuvlari (o'rganish halqasi):
      qabul  → tarjima → taklif gaplari «tahrir» (muharrir Bitikchi yechimini tasdiqladi);
      tahrir → tarjima → muharrir matni gaplari «tahrir» (muharrirning o'z yechimi);
      rad    → Bitikchi o'zgartirgan, muharrir qaytargan gaplar «tegmang» (tarjimon yechimi to'g'ri edi)."""
    yozuvlar = []
    kitob, manba = sozlamalar["kitob"], "muharrir qarori"
    for band in bandlar:
        qaror = qarorlar.get(band["id"], {})
        taklif = (natijalar.get(band["id"]) or {}).get("taklif", "")
        if not taklif or taklif.strip() == band["tarjima"].strip():
            continue
        bob = f"§{band['id']}"
        if qaror.get("qaror") == "qabul":
            yozuvlar += _tahrir_yozuvlari(gaplarni_juftla(gaplar(band["tarjima"]), gaplar(taklif)), manba, kitob, bob)
        elif qaror.get("qaror") == "tahrir" and qaror.get("matn"):
            yozuvlar += _tahrir_yozuvlari(gaplarni_juftla(gaplar(band["tarjima"]), gaplar(qaror["matn"])), manba, kitob, bob)
        elif qaror.get("qaror") == "rad":
            for oldin, keyin, ball in gaplarni_juftla(gaplar(band["tarjima"]), gaplar(taklif)):
                if sozlar(oldin) != sozlar(keyin) and 5 <= len(sozlar(oldin)) <= 60:
                    yozuvlar.append({"turi": "tegmang", "manba": manba, "kitob": kitob, "bob": bob,
                                     "oldin": oldin, "keyin": "", "oxshashlik": round(ball, 3),
                                     "tur": "", "sabab": "muharrir Bitikchi tahririni rad etdi", "qabul": True})
    return yozuvlar


def bankga_qosh(yozuvlar: list[dict], chiqish: Path = STANDART_BANK) -> int:
    """Yozuvlarni bankga qo'shadi (bor yozuvlar — kitob, bob va oldin bo'yicha — qayta yozilmaydi)."""
    if not yozuvlar:
        return 0
    chiqish.parent.mkdir(parents=True, exist_ok=True)
    bor = set()
    if chiqish.exists():
        for qator in chiqish.read_text(encoding="utf-8").splitlines():
            if qator.strip():
                yozuv = json.loads(qator)
                bor.add((yozuv.get("kitob"), yozuv.get("bob"), yozuv["oldin"]))
    yangi = [yozuv for yozuv in yozuvlar if (yozuv["kitob"], yozuv["bob"], yozuv["oldin"]) not in bor]
    with chiqish.open("a", encoding="utf-8") as fayl:
        for yozuv in yangi:
            fayl.write(json.dumps(yozuv, ensure_ascii=False) + "\n")
    return len(yangi)


# --- tanlash -----------------------------------------------------------------

def _ozaklar(matn: str) -> set[str]:
    return {soz[:5] for soz in sozlar(matn) if len(soz) >= 4}


class Bank:
    def __init__(self, yol: Path = STANDART_BANK):
        self.yozuvlar = [json.loads(qator) for qator in yol.read_text(encoding="utf-8").splitlines() if qator.strip()]
        self.ozaklar = [_ozaklar(yozuv["oldin"]) for yozuv in self.yozuvlar]
        hujjat_soni = Counter(ozak for toplam in self.ozaklar for ozak in toplam)
        self.idf = {ozak: math.log(len(self.yozuvlar) / soni) for ozak, soni in hujjat_soni.items()}

    def _ball(self, ozaklar: set[str], tartib: int) -> float:
        umumiy = ozaklar & self.ozaklar[tartib]
        return sum(self.idf.get(ozak, 0) for ozak in umumiy) / math.sqrt(len(self.ozaklar[tartib]) + 1)

    def tanla(self, matn: str, tahrir: int = 8, tegmang: int = 2, faol: bool = False, kitob: str = "") -> list[dict]:
        """faol=True (kuchli, sayqal): faqat mazmunli qayta yozishlar — bitta harf yoki imlo
        tuzatishi (gaplar o'xshashligi > 0,9) uslub namunasi sifatida olinmaydi.
        kitob — shu kitob bo'yicha muharrir qarorlaridan tushgan yozuvlar ustun (ball 1,5 barobar)."""
        ozaklar = _ozaklar(matn)
        tahrirlar, saqlanganlar, korilgan = [], [], set()

        def ball(raqam: int) -> float:
            ustunlik = 1.5 if kitob and self.yozuvlar[raqam].get("kitob") == kitob else 1.0
            return self._ball(ozaklar, raqam) * ustunlik

        for tartib in sorted(range(len(self.yozuvlar)), key=lambda raqam: -ball(raqam)):
            yozuv = self.yozuvlar[tartib]
            if not yozuv.get("qabul") or yozuv["oldin"] in korilgan:
                continue
            if faol and yozuv["turi"] == "tahrir" and yozuv.get("oxshashlik", 0) > 0.9:
                continue
            korilgan.add(yozuv["oldin"])
            if yozuv["turi"] == "tegmang" and len(saqlanganlar) < tegmang:
                saqlanganlar.append(yozuv)
            elif yozuv["turi"] == "tahrir" and len(tahrirlar) < tahrir:
                tahrirlar.append(yozuv)
            if len(tahrirlar) >= tahrir and len(saqlanganlar) >= tegmang:
                break
        return tahrirlar + saqlanganlar
