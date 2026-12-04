"""Sayqallangan abzatslarni vyorstka matniga qaytarish.

Vyorstka matni (masalan Kitob_toliq.txt) — har qatorda bir abzats; @BOB, @IQTIBOS, @ROYXAT kabi
teglangan qatorlar vyorstka uchun, tegsiz qatorlar — oddiy abzatslar. `tayyorla` paytida tegsiz qatorlar
tarjima.txt ga olingan, tartib.json esa abzats raqami → qator indeksini saqlaydi.

Bu modul teskari yo'lni bosadi: ish papkasidagi yakuniy taklif (yoki muharrir qarori) tegishli qatorga
qo'yiladi, apostrof belgilari kitobdagi shaklga (‘ ’) qaytariladi, teglangan qatorlar o'z holicha qoladi.
Asl fayl o'zgarmaydi — natija alohida faylga yoziladi.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .kirish import OG_APOSTROF, hammasini_yukla, oqi_json

# tayyorla ʻ ʼ ga keltiradi (kirish.py); vyorstkada kitob ‘ ’ bilan terilgan.
KITOB_BELGILARI = str.maketrans({"ʻ": "‘", "ʼ": "’"})


def _meyorlashtir(matn: str) -> str:
    """Solishtirish uchun: apostrof shakllari va bo'shliqlar farqini yo'qotadi."""
    matn = OG_APOSTROF.sub("\\1ʻ", matn)
    matn = re.sub(r"(?<=\w)['`’](?=\w)", "ʼ", matn)
    return re.sub(r"\s+", " ", matn).strip()


def vyorstkaga(ish: Path, toliq: Path, chiqish: Path, tartib: Path | None = None,
               qarorlar: Path | None = None) -> dict:
    """ish papkasidagi takliflarni vyorstka matniga qo'yib, alohida faylga yozadi.

    qarorlar berilsa (hisobotdan saqlangan qarorlar.json) — faqat «qabul» va «tahrir» qarorli
    abzatslar o'zgaradi; berilmasa — hamma taklif qo'yiladi (muharrir qo'lda ko'rishi uchun)."""
    sozlamalar, bandlar, natijalar = hammasini_yukla(ish)
    manba = Path(sozlamalar["manba"])
    tartib = tartib or manba / "tartib.json"
    tartib_royxati = json.loads(Path(tartib).read_text(encoding="utf-8"))
    qator_raqami = {int(t["abzats"]): int(t["qator"]) for t in tartib_royxati}
    qaror_lugati = {int(k): v for k, v in (oqi_json(qarorlar, {}) or {}).items()} if qarorlar else {}

    with open(toliq, encoding="utf-8-sig", newline="") as fayl:
        xom = fayl.read()
    qator_oxiri = "\r\n" if "\r\n" in xom else "\n"   # asl faylning qator oxiri saqlanadi
    qatorlar = xom.replace("\r\n", "\n").split("\n")
    sanoq = {"ozgardi": 0, "ozgarmadi": 0, "mos_emas": 0, "qaror_bilan_qoldi": 0}
    mos_emas: list[int] = []
    for band in bandlar:
        raqam = band["id"]
        indeks = qator_raqami.get(raqam)
        if indeks is None or indeks >= len(qatorlar):
            mos_emas.append(raqam)
            continue
        asl_qator = qatorlar[indeks]
        if asl_qator.startswith("@") or _meyorlashtir(asl_qator) != _meyorlashtir(band["tarjima"]):
            # Qator ish papkasidagi tarjimaga mos kelmaydi — vyorstka o'zgargan bo'lsa kerak; tegilmaydi.
            mos_emas.append(raqam)
            continue
        natija = natijalar.get(raqam) or {}
        taklif = (natija.get("taklif") or "").strip()
        if qarorlar:
            qaror = qaror_lugati.get(raqam, {}).get("qaror")
            if qaror == "tahrir":
                taklif = qaror_lugati[raqam].get("matn", "").strip()
            elif qaror != "qabul":
                sanoq["qaror_bilan_qoldi"] += 1
                continue
        if not taklif or _meyorlashtir(taklif) == _meyorlashtir(band["tarjima"]):
            sanoq["ozgarmadi"] += 1
            continue
        qatorlar[indeks] = taklif.translate(KITOB_BELGILARI)
        sanoq["ozgardi"] += 1
    sanoq["mos_emas"] = len(mos_emas)

    chiqish.parent.mkdir(parents=True, exist_ok=True)
    with open(chiqish, "w", encoding="utf-8", newline="") as fayl:
        fayl.write(qator_oxiri.join(qatorlar))
    return {**sanoq, "mos_emas_royxati": mos_emas, "qatorlar": len(qatorlar), "chiqish": str(chiqish)}
