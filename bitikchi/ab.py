"""Ko'r A/B baho: ikki sayqal variantini qaysi biri qaysi ekanini bilmay solishtirish.

Hamma avtomatik ko'rsatkichlarimiz nuqsonning yo'qligini o'lchaydi; «ravon va jonli»ni esa faqat
o'quvchi aytadi. Shuning uchun ikki ish papkasidan (A va B) ikkala taklif farq qiladigan abzatslar
tasodifiy tanlanadi, tomonlari aralashtiriladi va hakamga (muharrir yoki alohida agent) beriladi:
«1-variant / 2-variant / teng».

Fayllar (chiqish papkasi):
    juftlar.json        hakam uchun (asl, 1, 2) — qaysi biri A ekani yozilmagan
    kalit.json          raqam → birinchi variant qaysi ishdan (A yoki B)
    juftlar.docx        muharrir uchun jadval, oxirgi ustunga 1 / 2 / = yoziladi
    hakam-korsatma.md   agent-hakam uchun ko'rsatma; javobi — hakam.json [{"raqam", "tanlov", "sabab"}]

`ab_hisobla` javobni (hakam.json yoki to'ldirilgan .docx) kalit bilan solishtirib A va B g'alabalarini sanaydi.
"""

from __future__ import annotations

import random
from pathlib import Path

from .kirish import hammasini_yukla, oqi_json, yoz_json

HAKAM_KORSATMA = """Siz o'zbek nasrining talabchan o'quvchisi va hakamisiz. juftlar.json da tarjima kitobdan abzatslar
bor: asliyat (ingliz) va ikki o'zbekcha variant («1» va «2»). Qaysi variant qaysi muharrirniki — noma'lum,
tartibi tasodifiy.

Har juftlik uchun hal qiling: qaysi variant o'zbek yozuvchisi yozgandek RAVON va JONLI o'qiladi — va
ayni paytda asliyat ma'nosi, obrazi va ohangiga sodiq. Tartib:
1. Avval ikkala variantni asliyatsiz, o'quvchidek o'qing — qaysi birida qoqilmadingiz?
2. Keyin asliyat bilan solishtiring — ma'no, obraz, ohang yo'qolmaganmi, qo'shilmaganmi? Sodiqlikdagi
   jiddiy xato ravonlikdan ustun: ma'noni buzgan variant yutmaydi.
3. Farq arzimas bo'lsa (bitta sinonim, did farqi) — «=».

Javob: hakam.json — JSON massiv, har juftlik uchun {"raqam": 1, "tanlov": "1" yoki "2" yoki "=", "sabab": "bir jumla"}.
Faqat shu faylga yozing. Oxirida bir qatorda: nechta 1, nechta 2, nechta teng.
"""


QOIDALAR_FAYLI = Path(__file__).resolve().parent.parent / "qoidalar" / "nashriyot-qoidalari.md"


def muharrir_didi(qoidalar: Path = QOIDALAR_FAYLI) -> str:
    """nashriyot-qoidalari.md dagi «Muharrir didi» bo'limi (bo'lsa) — hakam va muharrir uchun."""
    if not qoidalar.exists():
        return ""
    matn = qoidalar.read_text(encoding="utf-8-sig")
    bosh = matn.find("## Muharrir didi")
    if bosh < 0:
        return ""
    keyingi = matn.find(chr(10) + "## ", bosh + 3)
    return matn[bosh:keyingi if keyingi > 0 else None].strip()


def hakam_korsatmasi() -> str:
    didi = muharrir_didi()
    if not didi:
        return HAKAM_KORSATMA
    return HAKAM_KORSATMA + f"""
Bosh muharrirning oldingi ko'r baholaridan chiqqan afzalliklar — ularni o'z didingizdan ustun qo'ying
(ikki variant sodiqlikda teng bo'lsa, shu qoidalar hal qiladi; «=» faqat ular ham farq bermasa):

{didi}
"""


def ab_tayyorla(birinchi_ish: Path, ikkinchi_ish: Path, chiqish: Path, soni: int = 30, urug: int = 7) -> dict:
    """birinchi_ish — A, ikkinchi_ish — B."""
    _, bandlar_a, nat_a = hammasini_yukla(birinchi_ish)
    _, bandlar_b, nat_b = hammasini_yukla(ikkinchi_ish)
    if [band["id"] for band in bandlar_a] != [band["id"] for band in bandlar_b]:
        raise SystemExit("Ikki ish papkasida abzatslar bir xil bo'lishi kerak (bitta manba, bitta bo'lak hajmi).")
    nomzodlar = []
    for band_a, band_b in zip(bandlar_a, bandlar_b):
        taklif_a = (nat_a.get(band_a["id"]) or {}).get("taklif") or band_a["tarjima"]
        taklif_b = (nat_b.get(band_b["id"]) or {}).get("taklif") or band_b["tarjima"]
        if taklif_a.strip() != taklif_b.strip():
            nomzodlar.append((band_a, taklif_a, taklif_b))
    tasodif = random.Random(urug)
    tanlangan = tasodif.sample(nomzodlar, min(soni, len(nomzodlar)))
    tanlangan.sort(key=lambda uchlik: uchlik[0]["id"])
    juftlar, birinchi_qaysi = [], {}
    for raqam, (band, taklif_a, taklif_b) in enumerate(tanlangan, start=1):
        a_chapda = tasodif.random() < 0.5
        birinchi, ikkinchi = (taklif_a, taklif_b) if a_chapda else (taklif_b, taklif_a)
        juftlar.append({"raqam": raqam, "abzats": band["id"], "asl": band["asl"], "tarjima": band["tarjima"],
                        "1": birinchi, "2": ikkinchi})
        birinchi_qaysi[str(raqam)] = "A" if a_chapda else "B"
    chiqish.mkdir(parents=True, exist_ok=True)
    yoz_json(chiqish / "juftlar.json", juftlar)
    yoz_json(chiqish / "kalit.json", {"ish_a": str(birinchi_ish), "ish_b": str(ikkinchi_ish), "birinchi": birinchi_qaysi})
    (chiqish / "hakam-korsatma.md").write_text(hakam_korsatmasi(), encoding="utf-8")
    _word(juftlar, chiqish / "juftlar.docx")
    return {"nomzodlar": len(nomzodlar), "tanlangan": len(juftlar), "papka": str(chiqish)}


def _word(juftlar: list[dict], yol: Path) -> None:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Mm, Pt

    hujjat = Document()
    bolim = hujjat.sections[0]
    bolim.orientation = WD_ORIENT.LANDSCAPE
    bolim.page_width, bolim.page_height = Mm(297), Mm(210)
    for chet in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(bolim, chet, Mm(12))
    hujjat.styles["Normal"].font.size = Pt(10)
    hujjat.add_paragraph("Ko'r solishtirish: qaysi variant o'zbek yozuvchisi yozgandek ravon va jonli o'qiladi, "
                         "ayni paytda asliyatga sodiq? Oxirgi ustunga 1, 2 yoki = yozing.")
    jadval = hujjat.add_table(rows=1, cols=5)
    jadval.style = "Table Grid"
    sarlavhalar = [("№", 10), ("Asliyat", 70), ("1-variant", 85), ("2-variant", 85), ("Qaysi?", 20)]
    for katak, (nomi, kenglik) in zip(jadval.rows[0].cells, sarlavhalar):
        katak.width = Mm(kenglik)
        katak.paragraphs[0].add_run(nomi).bold = True
    for juft in juftlar:
        kataklar = jadval.add_row().cells
        for katak, matn in zip(kataklar, [str(juft["raqam"]), juft["asl"], juft["1"], juft["2"], ""]):
            katak.paragraphs[0].add_run(matn)
    hujjat.save(str(yol))


def ab_hisobla(papka: Path, javob: Path | None = None) -> dict:
    kalit = oqi_json(papka / "kalit.json")
    javob = javob or (papka / "hakam.json")
    tanlovlar: dict[str, str] = {}
    sabablar: dict[str, str] = {}
    if javob.suffix == ".docx":
        from docx import Document
        jadval = Document(str(javob)).tables[0]
        for qator in jadval.rows[1:]:
            raqam, belgi = qator.cells[0].text.strip(), qator.cells[-1].text.strip()
            if belgi in ("1", "2", "="):
                tanlovlar[raqam] = belgi
    else:
        for yozuv in oqi_json(javob, []):
            raqam = str(yozuv.get("raqam", yozuv.get("n", "")))
            tanlovlar[raqam] = str(yozuv.get("tanlov", "")).strip()
            sabablar[raqam] = yozuv.get("sabab", "")
    natija = {"a_yutdi": 0, "b_yutdi": 0, "teng": 0, "javobsiz": 0,
              "ish_a": kalit["ish_a"], "ish_b": kalit["ish_b"], "tafsilot": []}
    for raqam, birinchi in kalit["birinchi"].items():
        tanlov = tanlovlar.get(raqam, "")
        if tanlov == "=":
            yutgan = "teng"
        elif tanlov in ("1", "2"):
            ikkinchi = "B" if birinchi == "A" else "A"
            yutgan = "a_yutdi" if (birinchi if tanlov == "1" else ikkinchi) == "A" else "b_yutdi"
        else:
            yutgan = "javobsiz"
        natija[yutgan] += 1
        natija["tafsilot"].append({"raqam": int(raqam), "yutgan": yutgan, "sabab": sabablar.get(raqam, "")})
    return natija


def bankga(papka: Path, javob: Path | None = None) -> int:
    """Muharrirning ko'r tanlovlarini bankga qaytarish: yutqazgan variant gaplari → yutgan variant gaplari
    («tahrir»), muharrir docx'da o'zi o'zgartirgan joylar → variant → muharrir matni («tahrir»)."""
    from .bank import _tahrir_yozuvlari, bankga_qosh, gaplar, gaplarni_juftla

    kalit = oqi_json(papka / "kalit.json")
    juftlar = {juft["raqam"]: juft for juft in oqi_json(papka / "juftlar.json", [])}
    natija = ab_hisobla(papka, javob)
    kitob = Path(kalit["ish_a"]).name.split("-")[0]
    yozuvlar = []
    for tafsilot in natija["tafsilot"]:
        juft = juftlar.get(tafsilot["raqam"])
        if not juft or tafsilot["yutgan"] not in ("a_yutdi", "b_yutdi"):
            continue
        birinchi = kalit["birinchi"][str(tafsilot["raqam"])]
        yutgan_tomon = "1" if (birinchi == "A") == (tafsilot["yutgan"] == "a_yutdi") else "2"
        yutqazgan_tomon = "2" if yutgan_tomon == "1" else "1"
        yozuvlar += _tahrir_yozuvlari(gaplarni_juftla(gaplar(juft[yutqazgan_tomon]), gaplar(juft[yutgan_tomon])),
                                      "muharrir koʻr tanlovi", kitob, f"§{juft['abzats']}")
    javob = javob or (papka / "hakam.json")
    if javob.suffix == ".docx":
        from docx import Document
        jadval = Document(str(javob)).tables[0]
        for qator in jadval.rows[1:]:
            raqam = int(qator.cells[0].text.strip() or 0)
            juft = juftlar.get(raqam)
            if not juft:
                continue
            for tomon, katak in (("1", qator.cells[2]), ("2", qator.cells[3])):
                if " ".join(katak.text.split()) != " ".join(juft[tomon].split()):
                    yozuvlar += _tahrir_yozuvlari(gaplarni_juftla(gaplar(juft[tomon]), gaplar(katak.text)),
                                                  "muharrir qoʻl tahriri", kitob, f"§{juft['abzats']}")
    return bankga_qosh(yozuvlar)
