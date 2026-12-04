"""Tuzatish turlari — nashriyot tahrir zanjiri bilan bir xil ro'yxat.

Manba: 4. Qoidalar/TAHRIR_ZANJIRI/02_OQUVCHI.md («tur» ro'yxati) va sayqal bosqichi jurnallaridagi
turlar (o'qiluvchanlik, uslub, takror, edi). Bir xil ro'yxat bo'lgani uchun Bitikchi qarorlari
zanjir jurnallari (*.qolla.json) bilan birga hisoblanadi.

Ikki guruh:
  MAJBURIY — xato: har qanday darajada tuzatiladi.
  USLUB    — did va ravonlik: qanchalik tuzatilishini daraja (yengil / o'rta / kuchli) belgilaydi.
"""

import re

MAJBURIY = {
    "maʼno xatosi": "asliyat noto'g'ri tushunilgan yoki ma'no siljigan",
    "tushib qolgan": "asliyatdagi so'z, ibora, obraz yoki gap tarjimada yo'q",
    "qoʻshilgan": "asliyatda yo'q narsa qo'shilgan: baho, izoh, tushuntirish",
    "olmosh": "«u», «uni», «ular» kimga tegishli ekani noaniq",
    "gap mantiqi": "ega va kesim mos emas, gap oxirida kim (nima) ekani aniq emas",
    "mantiq": "ichki ziddiyat, asossiz «shuning uchun», uzilgan sabab-natija",
    "leksika": "noto'g'ri so'z: paronim, noto'g'ri kollokatsiya, ma'nosi boshqa so'z",
    "grammatika": "kelishik, egalik, shaxs-son, zamon xatosi",
    "nomuvofiqlik": "ism, atama yoki murojaat («siz»/«sen») bir xil emas",
    "AI slop": "asliyatda yo'q bo'sh kuchaytiruvchi yoki shablon ibora (chindan ham, mutlaqo…)",
    "imlo": "imlo qoidasi buzilgan (oʻ/gʻ belgisi, tutuq, chiziqcha, qo'shib yozish)",
    "tinish": "tinish belgisi qoidasi buzilgan (dialog tiresi, qo'shtirnoq, vergul)",
    "edi": "abzatsda «edi» ikkitadan ko'p (GB 2.6.1)",
}

USLUB = {
    "kalka": "asliyat sintaksisi yoki iborasi ko'chirilgan va o'zbekchada g'aliz",
    "uzun gap": "uzun, chalkash gap — bo'linadi (abzats emas)",
    "takror": "yaqin turgan so'z yoki qo'shimcha takrori",
    "oʻqiluvchanlik": "o'qilishi og'ir: so'z tartibi, uzuq-yuluq gaplar",
    "uslub": "ohang, so'z tanlovi — did masalasi",
}

HAMMASI = {**MAJBURIY, **USLUB}

# Asliyatsiz sayqal (faqat o'zbekcha matn ko'riladi): asliyatga bog'liq turlar ro'yxatdan chiqadi.
ASLIYATGA_BOGLIQ = ("maʼno xatosi", "tushib qolgan", "qoʻshilgan")
ASLIYATSIZ_TARIFLAR = {
    "AI slop": "bo'sh kuchaytiruvchi yoki shablon ibora (chindan ham, mutlaqo, naqadar…)",
    "kalka": "chet til qurilmasi yoki iborasi ko'chirilgan — o'zbek yozuvchisi bunday demaydi",
}


def _kalit(matn: str) -> str:
    matn = re.sub(r"([oOgG])['`‘’ʼ]", "\\1ʻ", matn.strip())
    matn = re.sub(r"(?<=\w)['`’](?=\w)", "ʼ", matn)
    return matn.lower()


_NORMAL = {_kalit(nom): nom for nom in HAMMASI}
# Zanjir jurnallaridagi qisqa yozuvlar.
_NORMAL.update({"mano": "maʼno xatosi", "tushgan": "tushib qolgan", "ortiqcha": "qoʻshilgan",
                "oqiluvchanlik": "oʻqiluvchanlik", "ai slop": "AI slop"})


def tur_nomi(tur: str) -> str:
    """Model yoki jurnal yozgan turni ro'yxatdagi nomga keltiradi; noma'lum bo'lsa ''."""
    return _NORMAL.get(_kalit(tur or ""), "")


def guruh(tur: str) -> str:
    """'majburiy', 'uslub' yoki '' (noma'lum)."""
    nom = tur_nomi(tur)
    if nom in MAJBURIY:
        return "majburiy"
    if nom in USLUB:
        return "uslub"
    return ""


def _majburiy(asliyatsiz: bool) -> dict:
    if not asliyatsiz:
        return MAJBURIY
    return {nom: ASLIYATSIZ_TARIFLAR.get(nom, tarif) for nom, tarif in MAJBURIY.items() if nom not in ASLIYATGA_BOGLIQ}


def _uslub(asliyatsiz: bool) -> dict:
    if not asliyatsiz:
        return USLUB
    return {nom: ASLIYATSIZ_TARIFLAR.get(nom, tarif) for nom, tarif in USLUB.items()}


def royxat_matni(asliyatsiz: bool = False) -> str:
    """Ko'rsatma uchun turlar ro'yxati."""
    qatorlar = ["Majburiy (xato — har qanday darajada tuzatiladi):"]
    qatorlar += [f"- {nom} — {tavsif}" for nom, tavsif in _majburiy(asliyatsiz).items()]
    qatorlar += ["", "Uslub (qanchalik tuzatilishini daraja belgilaydi):"]
    qatorlar += [f"- {nom} — {tavsif}" for nom, tavsif in _uslub(asliyatsiz).items()]
    return "\n".join(qatorlar)
