"""Muharrir uchun Word (.docx) solishtirma jadval: asliyat | tarjima | taklif | tuzatishlar | qaror.

Albom (landshaft) A4. Tarjima ustunida o'chirilgan so'zlar qizil va ustidan chizilgan,
taklif ustunida qo'shilganlari yashil. Har bir tuzatish turi bilan (majburiy — qizil, uslub — kulrang),
model izohi va «Jahon adabiyoti» korpusi ogohlantirishi bilan. Oxirgi ustun — qo'lda belgilash uchun.
"""

from __future__ import annotations

import collections
import difflib
import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from .kirish import abzatslarga_ajrat, hammasini_yukla, imlo_belgilarini_tekisla, matn_oqi
from .olchov import solishtir
from .tekshiruv import ozgarish_ulushi, tekshir
from .turlar import guruh, tur_nomi
from .uslublar import USLUBLAR

TOKEN = re.compile(r"\s+|[\w‘’ʻʼ'-]+|[^\w\s]")
QIZIL, YASHIL, KUL, SIYOH = RGBColor(0xB4, 0x23, 0x18), RGBColor(0x1F, 0x7A, 0x4D), RGBColor(0x6A, 0x6F, 0x76), RGBColor(0x1F, 0x23, 0x28)
SODIQLIK = {"toliq": "to'liq sodiq", "qisman": "qisman sodiq", "shubhali": "SHUBHALI"}

# Ustun kengliklari, mm (A4 albom: 297 − 2×12 = 273).
USTUNLAR = [("№", 9), ("Asliyat", 55), ("Kitobdagi tarjima", 62), ("Bitikchi taklifi", 62), ("Tuzatishlar va izoh", 63), ("Qaror", 22)]
# Mezon rejimi: Bitikchi taklifi muharrirning haqiqiy yakuniy tahriri bilan yonma-yon.
USTUNLAR_MEZON = [("№", 8), ("Asliyat", 44), ("Tahrirdan oldin", 51), ("Bitikchi taklifi", 52), ("Yakuniy tahrir (muharrir)", 52), ("Tuzatishlar va moslik", 66)]


def _kitob_belgilari(matn: str) -> str:
    """ʻ → ‘, ʼ → ’ (kitob shu belgilar bilan terilgan bo'lsa)."""
    return matn.replace("ʻ", "‘").replace("ʼ", "’")


def _shd(element, rang: str) -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), rang)
    element.append(shd)


def _katak_rangi(katak, rang: str) -> None:
    _shd(katak._tc.get_or_add_tcPr(), rang)


def _run(paragraf, matn: str, *, rang=None, qalin=False, kursiv=False, chiz=False, fon=None, olcham=None):
    run = paragraf.add_run(matn)
    run.bold, run.italic = qalin, kursiv
    run.font.strike = chiz
    if rang is not None:
        run.font.color.rgb = rang
    if olcham:
        run.font.size = Pt(olcham)
    if fon:
        _shd(run._r.get_or_add_rPr(), fon)
    return run


def _paragraf(katak, birinchi: bool):
    paragraf = katak.paragraphs[0] if birinchi else katak.add_paragraph()
    paragraf.paragraph_format.space_after = Pt(3)
    return paragraf


def _diff(eski: str, yangi: str):
    """(eski: [(matn, o'chirilganmi)], yangi: [(matn, qo'shilganmi)])."""
    a_tok, b_tok = TOKEN.findall(eski), TOKEN.findall(yangi)
    chap, ong = [], []
    for amal, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_tok, b_tok, autojunk=False).get_opcodes():
        if amal == "equal":
            chap.append(("".join(a_tok[i1:i2]), False))
            ong.append(("".join(b_tok[j1:j2]), False))
        else:
            if i2 > i1:
                chap.append(("".join(a_tok[i1:i2]), True))
            if j2 > j1:
                ong.append(("".join(b_tok[j1:j2]), True))
    return chap, ong


def _qatorli_diff(paragraf, eski: str, yangi: str) -> None:
    """Bitta katakda: o'chirilgan — qizil, ustidan chizilgan; qo'shilgan — yashil."""
    a_tok, b_tok = TOKEN.findall(eski), TOKEN.findall(yangi)
    for amal, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_tok, b_tok, autojunk=False).get_opcodes():
        if amal == "equal":
            _run(paragraf, "".join(a_tok[i1:i2]))
            continue
        if i2 > i1:
            _run(paragraf, "".join(a_tok[i1:i2]), rang=QIZIL, chiz=True, fon="FDE8E6")
        if j2 > j1:
            _run(paragraf, "".join(b_tok[j1:j2]), rang=YASHIL, fon="E3F4EA")


def _sarlavha_qatori(qator) -> None:
    trpr = qator._tr.get_or_add_trPr()
    belgi = OxmlElement("w:tblHeader")
    belgi.set(qn("w:val"), "true")
    trpr.append(belgi)


def word_yarat(ish: Path, chiqish: Path, nom: str = "", kitob_belgilari: bool = False,
               korpus: bool = True, mezon: Path | None = None) -> Path:
    sozlamalar, bandlar, natijalar = hammasini_yukla(ish)
    belgi = _kitob_belgilari if kitob_belgilari else (lambda matn: matn)
    glossariy = sozlamalar.get("glossariy", [])
    ustunlar = USTUNLAR_MEZON if mezon else USTUNLAR

    mezonlar: list[str] = []
    if mezon:
        mezonlar = abzatslarga_ajrat(imlo_belgilarini_tekisla(matn_oqi(mezon)))
        if len(mezonlar) != len(bandlar):
            raise SystemExit(f"Mezonda {len(mezonlar)} abzats, ishda {len(bandlar)} — soni teng bo'lishi kerak.")

    from . import xarita as xarita_moduli
    xarita = xarita_moduli.yukla(ish)
    dalilchi = None
    if korpus:
        from .hisobot import _dalilchi_yukla
        dalilchi = _dalilchi_yukla(None, [g["tarjima"] for g in glossariy])
    darvoza = None
    if dalilchi and dalilchi.ishorachi:
        from .korpus_ishora import Darvoza
        darvoza = Darvoza(dalilchi.ishorachi.ngramm, [g["tarjima"] for g in glossariy])
        darvoza.oldindan_yukla([band["tarjima"] for band in bandlar]
                               + [natijalar[band["id"]].get("taklif", "") for band in bandlar if band["id"] in natijalar])
        if dalilchi:
            dalilchi.oldindan_yukla(
                (band["tarjima"], natijalar[band["id"]].get("taklif", ""), natijalar[band["id"]].get("ozgarishlar", []))
                for band in bandlar if band["id"] in natijalar)

    hujjat = Document()
    uslub = hujjat.styles["Normal"]
    uslub.font.name = "Times New Roman"
    uslub.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    uslub.font.size = Pt(10)

    bolim = hujjat.sections[0]
    bolim.orientation = WD_ORIENT.LANDSCAPE
    bolim.page_width, bolim.page_height = Mm(297), Mm(210)
    for tomon in ("left_margin", "right_margin"):
        setattr(bolim, tomon, Mm(12))
    bolim.top_margin = bolim.bottom_margin = Mm(14)

    # --- statistika ---
    ozgargan, turlar, shubhali = 0, collections.Counter(), 0
    for band in bandlar:
        natija = natijalar.get(band["id"])
        if not natija:
            continue
        if ozgarish_ulushi(band["tarjima"], natija.get("taklif", "")) > 0 or natija.get("taklif", "").strip() != band["tarjima"].strip():
            ozgargan += 1
        shubhali += natija.get("sodiqlik") == "shubhali"
        for ozg in natija.get("ozgarishlar", []):
            turlar[tur_nomi(ozg.get("tur", "")) or "turi ko'rsatilmagan"] += 1

    sarlavha = hujjat.add_paragraph()
    _run(sarlavha, nom or sozlamalar["kitob"], qalin=True, olcham=16)
    _run(sarlavha, " — Bitikchi solishtirmasi", olcham=16, rang=KUL)
    malumot = hujjat.add_paragraph()
    _run(malumot,
         f"Uslub: {USLUBLAR[sozlamalar['uslub']]['nomi']} · daraja: {sozlamalar['daraja']} · "
         f"{len(bandlar)} abzatsdan {ozgargan} tasiga taklif · tuzatishlar: {sum(turlar.values())} ta"
         + (f" · shubhali: {shubhali}" if shubhali else "")
         + f" · {date.today():%d.%m.%Y}", rang=KUL)
    if turlar:
        qator = hujjat.add_paragraph()
        _run(qator, "Tur bo'yicha: ", qalin=True)
        for tur, soni in turlar.most_common():
            _run(qator, f"{belgi(tur)} {soni}  ", rang=QIZIL if guruh(tur) == "majburiy" else KUL)
    olchovlar = []
    if mezon:
        olchovlar = [solishtir(band["tarjima"], (natijalar.get(band["id"]) or {}).get("taklif") or band["tarjima"], yak)
                     for band, yak in zip(bandlar, mezonlar)]
        muh, bit, umumiy = (sum(olc[kalit] for olc in olchovlar) for kalit in ("muharrir", "bitikchi", "umumiy"))
        yaqin = sum(olc["taklif_mezon"] > olc["oldin_mezon"] + 0.005 for olc in olchovlar)
        uzoq = sum(olc["taklif_mezon"] < olc["oldin_mezon"] - 0.005 for olc in olchovlar)
        qator = hujjat.add_paragraph()
        _run(qator, "Yakuniy tahrir bilan moslik: ", qalin=True)
        _run(qator, f"muharrir {muh} ta so'z o'rnini o'zgartirgan, Bitikchi — {bit} ta, ikkalasi ham — {umumiy} ta. ")
        if muh:
            _run(qator, f"Muharrir tuzatgan joylarning {umumiy / muh:.0%} ini Bitikchi ham topgan", qalin=True)
        if bit:
            _run(qator, f"; Bitikchi tekkan joylarning {umumiy / bit:.0%} i muharrir tuzatgan joyga to'g'ri keladi", qalin=True)
        _run(qator, f". Taklif yakuniy tahrirga yaqinlashgan abzats: {yaqin}, uzoqlashgan: {uzoq}.")
        izohcha = hujjat.add_paragraph()
        _run(izohcha, "Moslik joyni o'lchaydi, so'z tanlovini emas: bitta kamchilikni ikki muharrir turli so'z bilan "
                      "tuzatishi mumkin. Har qatordagi raqamlar shu abzats uchun.", kursiv=True, rang=KUL, olcham=9)
    # O'qiluvchanlik ko'rsatkichlari: oldin → Bitikchi (→ muharrir)
    from .oqiluvchanlik import KORPUS_KORSATKICHLARI, KORSATKICHLAR, MEYORLI, meyorlar, olchov
    ishorachi = dalilchi.ishorachi if dalilchi else None
    korsatkichlar = KORSATKICHLAR + (KORPUS_KORSATKICHLARI if ishorachi else [])
    meyor = meyorlar()
    ustun_matnlari = [("Tahrirdan oldin", [band["tarjima"] for band in bandlar]),
                      ("Bitikchi", [(natijalar.get(band["id"]) or {}).get("taklif") or band["tarjima"] for band in bandlar])]
    if mezon:
        ustun_matnlari.append(("Muharrir (yakuniy)", mezonlar))
    olchamlar = [olchov(matnlar, ishorachi) for _, matnlar in ustun_matnlari]
    sarlavha_q = hujjat.add_paragraph()
    _run(sarlavha_q, "O'qiluvchanlik ko'rsatkichlari", qalin=True)
    _run(sarlavha_q, " — yo'nalish ko'rsatkichi, sifat bahosi emas", rang=KUL, olcham=9)
    jadvalcha = hujjat.add_table(rows=1, cols=1 + len(ustun_matnlari) + bool(meyor))
    jadvalcha.style = "Table Grid"
    sarlavhalar = ["Ko'rsatkich"] + [nomi for nomi, _ in ustun_matnlari] + (["Oʻzbek nasri (meʼyor)"] if meyor else [])
    for katak, nomi in zip(jadvalcha.rows[0].cells, sarlavhalar):
        _run(katak.paragraphs[0], nomi, qalin=True)
        _katak_rangi(katak, "EEF0F3")
    for kalit, nomi, shakl in korsatkichlar:
        kataklar = jadvalcha.add_row().cells
        _run(kataklar[0].paragraphs[0], nomi)
        for katak, olcham in zip(kataklar[1:], olchamlar):
            _run(katak.paragraphs[0], shakl.format(olcham[kalit]))
        if meyor:
            qiymat = meyor.get(kalit) if kalit in MEYORLI else None
            _run(kataklar[-1].paragraphs[0], "—" if qiymat is None else shakl.format(qiymat), rang=KUL)
    for katak_qatori in jadvalcha.rows:
        katak_qatori.cells[0].width = Mm(70)
        for katak in katak_qatori.cells[1:]:
            katak.width = Mm(38)

    izoh = hujjat.add_paragraph()
    _run(izoh, "Belgilar: ", qalin=True)
    _run(izoh, "o'chirilgan", rang=QIZIL, chiz=True, fon="FDE8E6")
    _run(izoh, " · ")
    _run(izoh, "qo'shilgan", rang=YASHIL, fon="E3F4EA")
    _run(izoh, " · tur: ")
    _run(izoh, "majburiy", rang=QIZIL, qalin=True)
    _run(izoh, " (xato — har qanday darajada tuzatiladi), ")
    _run(izoh, "uslub", rang=KUL, qalin=True)
    _run(izoh, " (did — daraja bo'yicha). " + ("Ikkala taklif ustunida ham farq tahrirdan oldingi matnga nisbatan."
                                                if mezon else "«Qaror» ustunini qo'lda belgilang."))

    # --- jadval ---
    jadval = hujjat.add_table(rows=1, cols=len(ustunlar))
    jadval.style = "Table Grid"
    jadval.alignment = WD_TABLE_ALIGNMENT.CENTER
    jadval.autofit = False
    for katak, (nomi, kenglik) in zip(jadval.rows[0].cells, ustunlar):
        katak.width = Mm(kenglik)
        _run(katak.paragraphs[0], nomi, qalin=True)
        _katak_rangi(katak, "EEF0F3")
    _sarlavha_qatori(jadval.rows[0])

    for tartib, band in enumerate(bandlar):
        natija = natijalar.get(band["id"]) or {}
        tarjima, taklif = belgi(band["tarjima"]), belgi(natija.get("taklif") or band["tarjima"])
        ozgarmagan = tarjima.strip() == taklif.strip()
        kataklar = jadval.add_row().cells
        for katak, (_, kenglik) in zip(kataklar, ustunlar):
            katak.width = Mm(kenglik)

        _run(kataklar[0].paragraphs[0], str(band["id"]), qalin=True)
        _run(kataklar[1].paragraphs[0], band["asl"], rang=KUL, olcham=9)

        if mezon:
            yakuniy = belgi(mezonlar[tartib])
            _run(kataklar[2].paragraphs[0], tarjima)
            if ozgarmagan:
                _run(kataklar[3].paragraphs[0], "O'zgarishsiz", rang=KUL, kursiv=True)
            else:
                _qatorli_diff(kataklar[3].paragraphs[0], tarjima, taklif)
            if tarjima.strip() == yakuniy.strip():
                _run(kataklar[4].paragraphs[0], "O'zgarishsiz", rang=KUL, kursiv=True)
            else:
                _qatorli_diff(kataklar[4].paragraphs[0], tarjima, yakuniy)
            olc = olchovlar[tartib]
            paragraf = _paragraf(kataklar[5], True)
            _run(paragraf, f"Moslik: muharrir {olc['muharrir']} · Bitikchi {olc['bitikchi']} · ikkalasi {olc['umumiy']}",
                 qalin=True, rang=YASHIL if olc["umumiy"] else KUL)
            katak, birinchi = kataklar[5], False
        elif ozgarmagan:
            _run(kataklar[2].paragraphs[0], tarjima)
            _run(kataklar[3].paragraphs[0], "O'zgarishsiz", rang=KUL, kursiv=True)
        else:
            chap, ong = _diff(tarjima, taklif)
            for matn, ochirilgan in chap:
                _run(kataklar[2].paragraphs[0], matn, rang=QIZIL if ochirilgan else None, chiz=ochirilgan,
                     fon="FDE8E6" if ochirilgan else None)
            for matn, qoshilgan in ong:
                _run(kataklar[3].paragraphs[0], matn, rang=YASHIL if qoshilgan else None,
                     fon="E3F4EA" if qoshilgan else None)

        # Tuzatishlar ustuni
        if not mezon:
            katak, birinchi = kataklar[4], True
        sodiqlik = natija.get("sodiqlik", "")
        ogoh = tekshir(band, natija, glossariy, sozlamalar["daraja"]) if natija else []
        if natija:
            ogoh += xarita_moduli.tekshir(band["tarjima"], natija.get("taklif", ""), xarita)
            if darvoza:
                hukm = darvoza.tekshir(band["tarjima"], natija.get("taklif", ""))
                if not hukm["otdi"]:
                    ogoh.append(hukm["izoh"])
        if dalilchi and natija:
            ogoh += dalilchi.tekshir(band["tarjima"], natija.get("taklif", ""), natija.get("ozgarishlar", []))[1]
        if sodiqlik and sodiqlik != "toliq":
            paragraf = _paragraf(katak, birinchi); birinchi = False
            _run(paragraf, f"Asliyatga {SODIQLIK.get(sodiqlik, sodiqlik)}", qalin=True, rang=QIZIL)
        for ozg in natija.get("ozgarishlar", []):
            paragraf = _paragraf(katak, birinchi); birinchi = False
            tur = tur_nomi(ozg.get("tur", "")) or ozg.get("tur", "")
            if tur:
                _run(paragraf, f"{belgi(tur)}: ", qalin=True, rang=QIZIL if guruh(tur) == "majburiy" else KUL)
            _run(paragraf, belgi(ozg.get("oldin", "")), rang=QIZIL, chiz=True)
            _run(paragraf, " → ")
            _run(paragraf, belgi(ozg.get("keyin", "")), rang=YASHIL)
            if ozg.get("sabab"):
                _run(paragraf, f" — {belgi(ozg['sabab'])}", rang=SIYOH)
        if natija.get("izoh"):
            paragraf = _paragraf(katak, birinchi); birinchi = False
            _run(paragraf, "Izoh: ", qalin=True, kursiv=True)
            _run(paragraf, belgi(natija["izoh"]), kursiv=True)
        for matn in ogoh:
            paragraf = _paragraf(katak, birinchi); birinchi = False
            _run(paragraf, f"⚠ {belgi(matn)}", rang=RGBColor(0x8A, 0x5A, 0x00))

        if mezon:
            pass
        elif ozgarmagan:
            _run(kataklar[5].paragraphs[0], "—", rang=KUL)
        else:
            for raqam, variant in enumerate(("☐ Qabul", "☐ Tahrir", "☐ Rad")):
                _run(_paragraf(kataklar[5], raqam == 0), variant)
        if not ozgarmagan:
            _katak_rangi(kataklar[0], "FFF4D6")

    chiqish.parent.mkdir(parents=True, exist_ok=True)
    hujjat.save(chiqish)
    print(f"Word: {chiqish}")
    print(f"  {len(bandlar)} abzats, {ozgargan} tasiga taklif, {sum(turlar.values())} ta tuzatish")
    return chiqish
