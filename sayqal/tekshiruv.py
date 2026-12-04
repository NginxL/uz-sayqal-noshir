"""Model javobini kod bilan tekshirish (modelga ishonmasdan).

Har bir tekshiruv muharrir uchun ogohlantirish matnini qaytaradi.
"""

import difflib
import re

from .kirish import BOSH_HARF
from .turlar import tur_nomi

RAQAM = re.compile(r"\d+(?:[.,]\d+)?")
SOZ = re.compile(r"[\w‘’ʻʼ'-]+")
# To'liq «edi» shakllari (GB 2.6.1); -ardi, -gandi kabi qisqarganlari sanalmaydi.
EDI = re.compile(r"(?<![\wʻʼ])edi(?:m|ng|k|ngiz|lar)?(?![\wʻʼ])", re.I)

# Daraja bo'yicha o'zgargan so'zlar ulushining yuqori chegarasi.
DARAJA_CHEGARASI = {"yengil": 0.30, "orta": 0.60, "kuchli": 1.01, "sayqal": 1.01}


def ozgarish_ulushi(eski: str, yangi: str) -> float:
    """Tarjimadagi so'zlarning qancha qismi taklifda o'zgargan yoki o'chirilgan."""
    a_soz, b_soz = SOZ.findall(eski.lower()), SOZ.findall(yangi.lower())
    if not a_soz:
        return 0.0
    mos = sum(blok.size for blok in difflib.SequenceMatcher(None, a_soz, b_soz, autojunk=False).get_matching_blocks())
    return 1 - mos / len(a_soz)


def tekshir(band: dict, natija: dict, glossariy: list[dict], daraja: str = "") -> list[str]:
    ogoh = []
    tarjima, taklif = band["tarjima"], (natija.get("taklif") or "").strip()

    if not taklif:
        return ["Taklif bo'sh — model javob bermagan."]
    if natija.get("qollanmagan"):
        ogoh.append("Tarjimada topilmagan (qo'llanmagan) tuzatish: "
                    + "; ".join(f"«{parcha}»" for parcha in natija["qollanmagan"]))

    # 1. Muzlatilgan so'zlar saqlanganmi (qo'shimcha qo'shilishi mumkin, shuning uchun o'zak bo'yicha).
    for g in glossariy:
        soz = g["tarjima"]
        if soz.lower() in tarjima.lower() and soz.lower() not in taklif.lower():
            ogoh.append(f"Muzlatilgan so'z yo'qolgan: «{soz}»")

    # 2. Raqamlar.
    if sorted(RAQAM.findall(tarjima)) != sorted(RAQAM.findall(taklif)):
        ogoh.append("Raqamlar tarjimadagidan farq qiladi")

    # 3. Uzunlik keskin o'zgargan.
    nisbat = len(taklif) / max(len(tarjima), 1)
    if daraja == "sayqal" and len(tarjima) > 200 and not 0.80 <= nisbat <= 1.20:
        ogoh.append(f"Abzats uzunligi {nisbat:.0%} — sayqalda ±20 % dan oshmasligi kerak")
    elif nisbat < 0.7:
        ogoh.append(f"Taklif ancha qisqargan ({nisbat:.0%}) — tushib qolgan joy bormi?")
    elif nisbat > 1.35:
        ogoh.append(f"Taklif ancha uzaygan ({nisbat:.0%}) — qo'shilgan narsa bormi?")

    # 4. O'zgarish hajmi tanlangan darajaga mosmi.
    ulush = ozgarish_ulushi(tarjima, taklif)
    if ulush > DARAJA_CHEGARASI.get(daraja, 1.01):
        ogoh.append(f"«{daraja}» daraja uchun juda ko'p o'zgarish: so'zlarning {ulush:.0%} qismi o'zgargan")

    # 5. Imlo belgilari.
    # Bosh harf oldidagi tutuq (OʼBauer) xato emas — kirish.OG_APOSTROF bilan bir xil istisno.
    if re.search(rf"[oOgG](?:['`‘’]|ʼ(?![{BOSH_HARF}]))", taklif):
        ogoh.append("oʻ/gʻ harfida noto'g'ri belgi (kerak: ʻ U+02BB)")
    # Nutq ikki abzatsga cho'zilgan bo'lsa, tarjimaning o'zida ham juft emas — faqat farq bo'lsa ogohlantirish.
    if taklif.count("«") - taklif.count("»") != tarjima.count("«") - tarjima.count("»"):
        ogoh.append("Qo'shtirnoqlar juft emas")
    # Ko'chirma gap oldidagi ikki nuqta (GB 2.4.1: «Kapitan dedi: «…»») olib tashlanmasin.
    kochirma = re.compile(r":\s*[«„“\"]")
    if len(kochirma.findall(tarjima)) > len(kochirma.findall(taklif)):
        ogoh.append("Ko'chirma gap oldidagi ikki nuqta olib tashlangan (GB 2.4.1: «… dedi: «…»» shakli)")
    if re.search(r":\s*—", taklif) and not re.search(r":\s*—", tarjima):
        ogoh.append("«…: — …» shakli paydo bo'lgan (GB 2.4.1: bir xatboshida nutq qo'shtirnoqda bo'ladi)")
    edi_soni = len(EDI.findall(taklif))
    if edi_soni > 2 and edi_soni > len(EDI.findall(tarjima)):
        ogoh.append(f"«edi» abzatsda {edi_soni} ta (GB 2.6.1: ko'pi bilan 2)")
    if tarjima.count("«") > taklif.count("«"):
        ogoh.append("Qo'shtirnoqli nutq tirega o'tkazilgan — muallif hikoyasi ichidagi nutqmi? (GB 2.5)")

    # 6. Tuzatish turi ro'yxatdan bo'lishi kerak (eski natijalarda tur yo'q — tekshirilmaydi).
    nomalum = [o.get("tur") for o in natija.get("ozgarishlar", []) if "tur" in o and not tur_nomi(o.get("tur", ""))]
    if nomalum:
        ogoh.append(f"Noma'lum tuzatish turi: {', '.join(map(str, nomalum))}")

    # 7. Modelning o'z bahosi.
    if natija.get("sodiqlik") == "shubhali":
        ogoh.append("Model o'zi asliyatga sodiqlikni «shubhali» deb belgilagan")

    return ogoh
