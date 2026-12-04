"""Vyorstka qilingan kitob PDF'idan abzatslar va boblarni ajratish.

Qoidalar: asosiy matn — berilgan o'lcham oralig'idagi shrift; yangi abzats — chekinish
(sahifadagi eng chap x dan > 6 pt o'ngda) yoki sarlavha; sarlavha — katta shrift (yoki Avenir
shriftidagi ≥ 9,5 pt qator); izoh raqamlari, bet osti izohlari, kolontitul va bet raqami tashlanadi;
yumshoq tire (U+00AD) bilan ko'chirilgan so'zlar birlashtiriladi.
"""

from __future__ import annotations

import re
from pathlib import Path

HARF = re.compile(r"[A-Za-zʻʼ‘’А-я]")


def _tartib(qator):
    return (qator[1], qator[0])


def _uzunlik(span):
    return len(span["text"].strip())


def sahifa_qatorlari(sahifa, sarlavha_min: float):
    qatorlar = []
    for blok in sahifa.get_text("dict")["blocks"]:
        for qator in blok.get("lines", []):
            spanlar = [sp for sp in qator["spans"] if sp["text"].strip() or sp["text"] == " "]
            if not spanlar:
                continue
            eng_uzun = max(spanlar, key=_uzunlik)
            olcham = eng_uzun["size"]
            if "Avenir" in eng_uzun["font"] and olcham >= 9.5:
                olcham = 99
            elif max(sp["size"] for sp in spanlar) >= sarlavha_min:
                olcham = 99
            qatorlar.append((qator["bbox"][0], qator["bbox"][1], olcham, spanlar))
    return sorted(qatorlar, key=_tartib)


def abzatslar(yol: Path, sahifalar, matn_olcham=(10.5, 11.5), sarlavha_min=15.5, mayda_max=7.5,
              sarlavha_belgisi: str = "") -> list[str]:
    """Sahifalar oralig'idagi abzatslar. sarlavha_belgisi berilsa, sarlavhalar shu belgi bilan boshlanadi."""
    import pymupdf

    doc = pymupdf.open(yol)
    natija, joriy = [], []

    def yop(sarlavha=False):
        if joriy:
            matn = re.sub(r"\s+", " ", "".join(joriy)).strip()
            if HARF.search(matn):
                natija.append((sarlavha_belgisi if sarlavha else "") + matn)
            joriy.clear()

    for raqam in sahifalar:
        qatorlar = sahifa_qatorlari(doc[raqam], sarlavha_min)
        matn_x = [qq[0] for qq in qatorlar if matn_olcham[0] <= qq[2] <= matn_olcham[1]]
        chap = min(matn_x) if matn_x else 0
        for x_koord, _y, olcham, spanlar in qatorlar:
            if olcham == 99:
                yop()
                joriy.append(" ".join(sp["text"] for sp in spanlar))
                yop(sarlavha=True)
                continue
            if not (matn_olcham[0] <= olcham <= matn_olcham[1]):
                continue
            if x_koord > chap + 6:
                yop()
            qism = "".join(sp["text"] for sp in spanlar if sp["size"] > mayda_max)
            if joriy:
                oldingi = joriy[-1]
                if oldingi.endswith("\xad") or qism.startswith("\xad"):
                    pass
                elif re.search(r"[a-zʻ‘]-$", oldingi) and re.match(r"[a-zʻ‘]", qism):
                    joriy[-1] = oldingi[:-1]
                else:
                    joriy.append(" ")
            joriy.append(qism)
    yop()
    return [a.replace("\xad", "").replace("\xa0", " ").replace(" ", " ").strip() for a in natija]


def boblar(yol: Path, sarlavha_andoza: str, sarlavha_min=15.5) -> dict[str, range]:
    """Sarlavha andozasiga mos (masalan yil yoki «TUN») katta shriftli qatorlar bo'yicha bob → sahifalar.
    Bir xil nomli ikkinchi bob (masalan 1975 ikki qismda) «1975-2» bo'ladi."""
    import pymupdf

    doc = pymupdf.open(yol)
    boshlar = []
    for raqam in range(doc.page_count):
        for _x, _y, olcham, spanlar in sahifa_qatorlari(doc[raqam], sarlavha_min):
            matn = "".join(sp["text"] for sp in spanlar).strip()
            if olcham == 99 and re.fullmatch(sarlavha_andoza, matn):
                nom = matn
                while nom in [bb[0] for bb in boshlar]:
                    nom += "-2"
                boshlar.append((nom, raqam))
                break
    natija = {}
    for tartib, (nom, bosh) in enumerate(boshlar):
        oxir = boshlar[tartib + 1][1] if tartib + 1 < len(boshlar) else doc.page_count
        natija[nom] = range(bosh, oxir)
    return natija
