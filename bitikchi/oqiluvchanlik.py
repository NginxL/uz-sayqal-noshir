"""O'qiluvchanlik ko'rsatkichlari: «ravon bo'ldimi» degan savolga raqam bilan javob.

Har bir ko'rsatkich matnning butun bobi uchun hisoblanadi va tahrirdan oldin / Bitikchidan keyin /
muharrirdan keyin solishtiriladi. Bu sifat bahosi emas, yo'nalish ko'rsatkichi: masalan, kalka
belgilari va «-ning» zanjirlari kamaysa — matn o'zbekchaga yaqinlashgan.
Ro'yxatlar: GREAT_BOOKS_USLUB.md 12.6–12.8 va TAHRIR_ZANJIRI/03_SAYQAL.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .bank import gaplar, sozlar
from .tekshiruv import EDI

UZUN_GAP = 35
OLMOSHLAR = {"u", "uning", "unga", "uni", "undan", "unda", "ular", "ularning", "ularga", "ularni", "oʻzining", "oʻzini"}
# Kalka va idoraviy klishe belgilari (kontekstsiz sanaladi — signal, hukm emas).
KALKALAR = re.compile(
    r"\b(hisoblanadi|hisoblanardi|tomonidan|ega\s+boʻl\w*|taʼsir\s+koʻrsat\w*|yordam\s+koʻrsat\w*|"
    r"olib\s+bor(di|adi|ish\w*)|qaysiki|shundayki|mazkur|faoliyat\s+koʻrsat\w*|oʻz\s+aksini\s+top\w*|"
    r"boʻlib\s+hisoblan\w*|jarayoni\b)", re.I)
NING = re.compile(r"\w+ning\b", re.I)

KORSATKICHLAR = [
    ("gap_uzunligi", "O'rtacha gap uzunligi (so'z)", "{:.1f}"),
    ("uzun_gaplar", f"{UZUN_GAP}+ so'zli gaplar", "{:d}"),
    ("ning_zanjiri", "«-ning» zanjiri (gapda 3+)", "{:d}"),
    ("olmosh", "Olmosh zichligi (1000 so'zga)", "{:.1f}"),
    ("kalka", "Kalka belgilari (1000 so'zga)", "{:.1f}"),
    ("edi", "«edi» 2 tadan ko'p abzatslar", "{:d}"),
]
# Korpus bo'lsa qo'shiladi (korpus_ishora.py): ikki korpus solishtiruvidan topilgan birikmalar.
KORPUS_KORSATKICHLARI = [
    ("tarjima_izi", "Tarjima izi birikmalari (1000 so'zga)", "{:.1f}"),
    ("galiz", "Oʻzbek nasrida uchramaydigan juftlar (1000 so'zga)", "{:.1f}"),
]
# O'zbek nasri me'yori bilan solishtirsa bo'ladigan (hajmga bog'liq bo'lmagan) ko'rsatkichlar.
MEYORLI = {"gap_uzunligi", "olmosh", "kalka", "tarjima_izi", "galiz"}
MEYOR_FAYLI = Path(__file__).resolve().parent.parent / "korpus" / "meyorlar.json"


KICHIK_GAP = re.compile(r"(?<=[.!?…])\s+")


def olchov(abzatslar: list[str], ishorachi=None, kichik_harf: bool = False) -> dict:
    """kichik_harf — korpus matni (hammasi kichik harfda): gaplar faqat tinish belgisi bo'yicha ajratiladi."""
    matn = " ".join(abzatslar)
    gap_royxati = [gap for gap in KICHIK_GAP.split(matn) if gap.strip()] if kichik_harf else gaplar(matn)
    soz_soni = max(len(sozlar(matn)), 1)
    uzunliklar = [len(sozlar(gap)) for gap in gap_royxati] or [0]
    return {
        "sozlar": soz_soni,
        "gap_uzunligi": sum(uzunliklar) / len(uzunliklar),
        "uzun_gaplar": sum(uzunlik > UZUN_GAP for uzunlik in uzunliklar),
        "ning_zanjiri": sum(len(NING.findall(gap)) >= 3 for gap in gap_royxati),
        "olmosh": 1000 * sum(soz in OLMOSHLAR for soz in sozlar(matn)) / soz_soni,
        "kalka": 1000 * len(KALKALAR.findall(matn.replace("‘", "ʻ").replace("'", "ʻ"))) / soz_soni,
        "edi": sum(len(EDI.findall(abzats)) > 2 for abzats in abzatslar),
        **(_korpus_olchovi(abzatslar, ishorachi, soz_soni) if ishorachi else {}),
    }


def _korpus_olchovi(abzatslar: list[str], ishorachi, soz_soni: int) -> dict:
    izlar = galizlar = 0
    ishorachi.oldindan_yukla(abzatslar)
    for abzats in abzatslar:
        for ishora in ishorachi.abzats(abzats, cheksiz=True):
            if ishora["tur"] == "tarjima izi":
                izlar += 1
            else:
                galizlar += 1
    return {"tarjima_izi": 1000 * izlar / soz_soni, "galiz": 1000 * galizlar / soz_soni}


def meyorlar() -> dict:
    """O'zbek asl nasri me'yorlari (bitikchi/ozbek_korpus.meyor_qur yaratadi), bo'lmasa — bo'sh."""
    return json.loads(MEYOR_FAYLI.read_text(encoding="utf-8")) if MEYOR_FAYLI.exists() else {}
