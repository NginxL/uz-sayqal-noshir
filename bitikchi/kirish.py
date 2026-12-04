"""Kirish fayllarini o'qish va ish papkasini tayyorlash.

Ish papkasi tuzilishi:
    ish/<kitob>/
        sozlamalar.json      uslub, daraja, glossariy, abzatslar soni
        korsatma.md          modelga beriladigan ko'rsatma (ikkala dvigatel uchun bir xil)
        bolaklar/001.json    abzatslar (har bo'lakda N tadan)
        natijalar/001.json   dvigatel javoblari (shu bo'lak uchun)
"""

import json
import re
from datetime import datetime
from pathlib import Path

from .prompt import korsatma_yarat
from .uslublar import DARAJALAR, USLUBLAR

KONTEKST_UZUNLIGI = 600  # qo'shni abzatsdan olinadigan belgilar


def matn_oqi(yol: Path) -> str:
    return yol.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def abzatslarga_ajrat(matn: str) -> list[str]:
    """Bo'sh qator bilan ajratilgan abzatslar."""
    return [re.sub(r"[ \t]*\n[ \t]*", " ", a).strip() for a in re.split(r"\n\s*\n", matn) if a.strip()]


def glossariy_oqi(yol: Path) -> list[dict]:
    """Har qatorda: 'asl = tarjima' yoki faqat 'tarjima'. # bilan boshlangan qator — izoh."""
    if not yol.exists():
        return []
    natija = []
    for qator in matn_oqi(yol).split("\n"):
        qator = qator.strip()
        if not qator or qator.startswith("#"):
            continue
        if "=" in qator:
            asl, tarjima = (q.strip() for q in qator.split("=", 1))
        else:
            asl, tarjima = "", qator
        if tarjima:
            natija.append({"asl": asl, "tarjima": tarjima})
    return natija


# o/g dan keyingi apostrof — oʻ/gʻ harfi, LEKIN keyin bosh harf kelsa — tutuq (OʼBauer, OʼBrayen, DʼArtanyan):
# oʻ/gʻ dan keyin bosh harf kelmaydi. zanjir.py `_apostrof` dagi istisno bilan bir xil (2026-11-27).
BOSH_HARF = "A-ZА-ЯЁЎҚҒҲ"
OG_APOSTROF = re.compile(rf"([oOgG])['`‘’ʼ](?![{BOSH_HARF}])")


def imlo_belgilarini_tekisla(matn: str) -> str:
    """o' g' → oʻ gʻ (U+02BB), so'z ichidagi boshqa apostrof → ʼ (U+02BC, tutuq).

    Nashriyot standarti: GREAT_BOOKS_QOIDALAR.md, 2.2-band.
    Tarjimachilar ko'pincha oddiy apostrof yozadi. Buni oldindan tekislaymiz,
    aks holda hisobotda har bir oʻ/gʻ "o'zgarish" bo'lib ko'rinadi.
    Bosh harf oldidagi apostrof (OʼBauer) tutuq bo'lib qoladi — OG_APOSTROF.
    """
    matn = OG_APOSTROF.sub("\\1ʻ", matn)
    matn = re.sub(r"(?<=\w)['`’](?=\w)", "ʼ", matn)
    return matn


def _qisqart(matn: str, boshidan: bool) -> str:
    if len(matn) <= KONTEKST_UZUNLIGI:
        return matn
    return ("…" + matn[-KONTEKST_UZUNLIGI:]) if boshidan else (matn[:KONTEKST_UZUNLIGI] + "…")


def tayyorla(manba: Path, ish: Path, uslub: str, daraja: str, bolak: int, qoidalar_yoli: Path,
             namunalar_yoli: Path | None = None, bank_yoli: Path | None = None,
             korpus_ishora: bool = False, asliyatsiz: bool | None = None) -> dict:
    """asliyatsiz — dvigatel asliyatni ko'rmaydi (sayqal uchun standart): sayqal o'zbek tilida qilinadi,
    asliyat bilan solishtirish tahrir zanjirining ishi. asliyat.txt bo'lsa, u faqat hisobot va Word
    uchun ish/asliyat.json ga saqlanadi."""
    if asliyatsiz is None:
        asliyatsiz = daraja == "sayqal"
    if uslub not in USLUBLAR:
        raise SystemExit(f"Noma'lum uslub: {uslub}. Mavjudlari: {', '.join(USLUBLAR)}")
    if daraja not in DARAJALAR:
        raise SystemExit(f"Noma'lum daraja: {daraja}. Mavjudlari: {', '.join(DARAJALAR)}")

    tarjima = [imlo_belgilarini_tekisla(a) for a in abzatslarga_ajrat(matn_oqi(manba / "tarjima.txt"))]
    asliyat_yoli = manba / "asliyat.txt"
    if asliyat_yoli.exists():
        asl = abzatslarga_ajrat(matn_oqi(asliyat_yoli))
    elif asliyatsiz:
        asl = [""] * len(tarjima)
    else:
        raise SystemExit(f"asliyat.txt topilmadi: {asliyat_yoli}. Asliyatsiz ishlash faqat sayqal darajasida.")
    if len(asl) != len(tarjima):
        raise SystemExit(
            f"Abzatslar soni mos emas: asliyatda {len(asl)}, tarjimada {len(tarjima)}.\n"
            "Ikkala faylda ham abzatslar bo'sh qator bilan ajratilgan va bir xil tartibda bo'lishi kerak."
        )
    # Kitob matnida bo'lmasligi kerak bo'lgan xizmat qatorlari (markdown sarlavha, [P12] belgisi).
    xizmat = [
        raqam for raqam, abzats in enumerate(tarjima, start=1)
        if re.search(r"(?:^|\s)#{1,6}\s|\[P\d+\]", abzats)
    ]
    if xizmat:
        raise SystemExit(
            f"Tarjimada xizmat qatorlari bor (## sarlavha yoki [P..] belgisi), abzatslar: {xizmat}.\n"
            "Tarjimon izohlari va qaydlarini tarjima.txt dan olib tashlang."
        )
    glossariy = glossariy_oqi(manba / "glossariy.txt")
    qoidalar = matn_oqi(qoidalar_yoli) if qoidalar_yoli.exists() else ""

    bandlar = []
    for i, (a, t) in enumerate(zip(asl, tarjima)):
        bandlar.append({
            "id": i + 1,
            **({} if asliyatsiz else {"asl": a}),
            "tarjima": t,
            "oldingi": _qisqart(tarjima[i - 1], True) if i > 0 else "",
            "keyingi": _qisqart(tarjima[i + 1], False) if i + 1 < len(tarjima) else "",
        })

    if bank_yoli:
        # Har abzatsga namunalar bankidan eng o'xshash tahrirlar va «tegmang» namunalari.
        from .bank import Bank
        bank = Bank(bank_yoli)
        for band in bandlar:
            band["namunalar"] = [
                {"turi": yozuv["turi"], "oldin": yozuv["oldin"], "keyin": yozuv["keyin"],
                 "sabab": yozuv.get("sabab", ""), "manba": f"{yozuv['kitob']}, {yozuv['bob']}"}
                for yozuv in bank.tanla(band["tarjima"], tahrir=10 if daraja == "sayqal" else 8,
                                        faol=daraja in ("kuchli", "sayqal"), kitob=ish.name)
            ]

    ishoralar_soni = 0
    if korpus_ishora:
        # Ikki korpus solishtiruvi: tarjima izi va o'zbek nasrida uchramaydigan birikmalar.
        from .korpus_ishora import Ishorachi
        ishorachi = Ishorachi()
        muzlatilgan = [g["tarjima"] for g in glossariy]
        ishorachi.oldindan_yukla(band["tarjima"] for band in bandlar)
        for band in bandlar:
            band["korpus_ishoralari"] = ishorachi.abzats(band["tarjima"], muzlatilgan)
            ishoralar_soni += len(band["korpus_ishoralari"])

    lugat_soni = 0
    if korpus_ishora:
        # O'zbek nasri lug'ati: asosiy so'zlar bilan keladigan haqiqiy birikmalar va misol gaplar.
        from .lugat import Lugat, kalit_sozlar
        try:
            lugat = Lugat(ishorachi.ngramm)
        except SystemExit as xato:
            print(f"  Lug'at ulanmadi: {xato}")
            lugat = None
        if lugat:
            kalitlar = {band["id"]: kalit_sozlar(band["tarjima"], ishorachi.ngramm) for band in bandlar}
            lugat.oldindan_yukla(soz for royxat in kalitlar.values() for soz in royxat)
            for band in bandlar:
                band["ozbek_nasri"] = {
                    "birikmalar": {soz: lugat.birikmalar(soz) for soz in kalitlar[band["id"]] if lugat.birikmalar(soz)},
                    "gaplar": lugat.gaplar(kalitlar[band["id"]]),
                }
                lugat_soni += len(band["ozbek_nasri"]["birikmalar"]) + len(band["ozbek_nasri"]["gaplar"])

    (ish / "bolaklar").mkdir(parents=True, exist_ok=True)
    (ish / "natijalar").mkdir(parents=True, exist_ok=True)
    for eski in (ish / "bolaklar").glob("*.json"):
        eski.unlink()
    # Asliyat dvigatelga berilmaydi, lekin hisobot va Word uchun saqlanadi.
    asliyat_fayli = ish / "asliyat.json"
    if asliyatsiz and any(asl):
        yoz_json(asliyat_fayli, {str(i + 1): a for i, a in enumerate(asl)})
    elif asliyat_fayli.exists():
        asliyat_fayli.unlink()

    bolak_fayllari = []
    for n, bosh in enumerate(range(0, len(bandlar), bolak), start=1):
        nom = f"{n:03d}.json"
        yoz_json(ish / "bolaklar" / nom, bandlar[bosh:bosh + bolak])
        bolak_fayllari.append(nom)

    sozlamalar = {
        "kitob": ish.name,
        "manba": str(manba.resolve()),
        "uslub": uslub,
        "daraja": daraja,
        "abzatslar": len(bandlar),
        "bolaklar": bolak_fayllari,
        "glossariy": glossariy,
        "korpus_ishoralari": ishoralar_soni if korpus_ishora else None,
        "lugat": lugat_soni if korpus_ishora else None,
        # korsatma.md ni qayta yozish uchun (oquvchi, xarita qo'shilganda):
        "asliyatsiz": asliyatsiz,
        "korsatma": {"qoidalar": str(qoidalar_yoli), "namunalar": str(namunalar_yoli) if namunalar_yoli else "",
                     "bank": bool(bank_yoli), "korpus_ishora": korpus_ishora},
        "yaratilgan": datetime.now().isoformat(timespec="seconds"),
    }
    korsatmani_yoz(ish, sozlamalar)
    yoz_json(ish / "sozlamalar.json", sozlamalar)
    # Bosh muharrir (xaritachi agenti) uchun ko'rsatma: u manba matnini butun o'qib ish/xarita.md yozadi.
    from .xarita import xaritachi_korsatmasi
    (ish / "xaritachi-korsatma.md").write_text(xaritachi_korsatmasi(asliyatsiz), encoding="utf-8")
    return sozlamalar


def korsatmani_yoz(ish: Path, sozlamalar: dict) -> None:
    """korsatma.md ni ish holatidan tuzadi: sozlamalar, manba papkasidagi kitob-qoidalari.md,
    ish/xarita.md (kitob xaritasi) va bolaklardagi "oquvchi" belgilari bor-yo'qligi."""
    from .oquvchi import OQUVCHI_BOLIMI
    from .xarita import xarita_matni

    manba = Path(sozlamalar["manba"])
    parametrlar = sozlamalar.get("korsatma", {})
    qoidalar_yoli = Path(parametrlar.get("qoidalar", ""))
    qoidalar = matn_oqi(qoidalar_yoli) if parametrlar.get("qoidalar") and qoidalar_yoli.exists() else ""
    namunalar = matn_oqi(Path(parametrlar["namunalar"])) if parametrlar.get("namunalar") else ""
    kitob_yoli = manba / "kitob-qoidalari.md"
    kitob_qoidalari = matn_oqi(kitob_yoli) if kitob_yoli.exists() else ""
    oquvchi_bor = any("oquvchi" in band for nom in sozlamalar["bolaklar"] for band in oqi_json(ish / "bolaklar" / nom, []))
    (ish / "korsatma.md").write_text(
        korsatma_yarat(sozlamalar["uslub"], sozlamalar["daraja"], qoidalar, sozlamalar["glossariy"], namunalar,
                       bank=parametrlar.get("bank", False), kitob_qoidalari=kitob_qoidalari,
                       korpus_ishora=parametrlar.get("korpus_ishora", False),
                       xarita=xarita_matni(ish), oquvchi=OQUVCHI_BOLIMI if oquvchi_bor else "",
                       asliyatsiz=sozlamalar.get("asliyatsiz", False),
                       lugat=any("ozbek_nasri" in band for nom in sozlamalar["bolaklar"]
                                 for band in oqi_json(ish / "bolaklar" / nom, []))),
        encoding="utf-8")


# --- umumiy yordamchilar -------------------------------------------------

def yoz_json(yol: Path, malumot) -> None:
    vaqtincha = yol.with_suffix(yol.suffix + ".tmp")
    vaqtincha.write_text(json.dumps(malumot, ensure_ascii=False, indent=2), encoding="utf-8")
    vaqtincha.replace(yol)


def oqi_json(yol: Path, standart=None):
    if not yol.exists():
        return standart
    return json.loads(yol.read_text(encoding="utf-8-sig"))


def hammasini_yukla(ish: Path) -> tuple[dict, list[dict], dict[int, dict]]:
    """sozlamalar, barcha abzatslar, id → natija."""
    sozlamalar = oqi_json(ish / "sozlamalar.json")
    if sozlamalar is None:
        raise SystemExit(f"{ish} ish papkasi emas (sozlamalar.json yo'q). Avval 'tayyorla' buyrug'ini bering.")
    bandlar, natijalar = [], {}
    for nom in sozlamalar["bolaklar"]:
        bandlar += oqi_json(ish / "bolaklar" / nom, [])
        for n in oqi_json(ish / "natijalar" / nom, []):
            natijalar[int(n["id"])] = n
    # Asliyatsiz ishda asliyat dvigatelga berilmagan; hisobot va Word uchun bu yerda qaytariladi.
    asliyat = oqi_json(ish / "asliyat.json", {}) or {}
    for band in bandlar:
        band.setdefault("asl", asliyat.get(str(band["id"]), ""))
    # Dvigatel abzatsni qayta ko'chirmagan bo'lishi mumkin (taklif bo'sh):
    #   "ozgarmagan": true      → taklif = tarjimaning o'zi;
    #   faqat "ozgarishlar" bor → taklif = tarjimaga oldin → keyin almashtirishlari qo'llangan matn
    #                             (tahrir zanjirining qolla.json formati kabi).
    for band in bandlar:
        natija = natijalar.get(band["id"])
        if not natija or (natija.get("taklif") or "").strip():
            continue
        natija.setdefault("ozgarishlar", [])
        if natija.get("ozgarmagan") or not natija["ozgarishlar"]:
            natija["taklif"] = band["tarjima"]
        else:
            natija["taklif"], natija["qollanmagan"] = ozgarishlarni_qolla(band["tarjima"], natija["ozgarishlar"])
    return sozlamalar, bandlar, natijalar


def ozgarishlarni_qolla(tarjima: str, ozgarishlar: list[dict]) -> tuple[str, list[str]]:
    """Har bir «oldin» parchasini «keyin» bilan almashtiradi. Parcha matnda aynan bir marta
    uchrashi kerak; topilmagan yoki bir necha marta uchraganlari qaytariladi (qo'llanmaydi)."""
    matn, qollanmagan = tarjima, []
    for ozg in ozgarishlar:
        oldin = imlo_belgilarini_tekisla(ozg.get("oldin", ""))
        keyin = imlo_belgilarini_tekisla(ozg.get("keyin", ""))
        if oldin and matn.count(oldin) == 1:
            matn = matn.replace(oldin, keyin)
        else:
            qollanmagan.append(ozg.get("oldin", ""))
    return matn, qollanmagan
