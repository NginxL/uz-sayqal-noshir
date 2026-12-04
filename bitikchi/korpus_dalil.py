"""Uslub tuzatishini «Jahon adabiyoti» korpusi bilan tekshirish.

Model biror iborani «kalka», «g'aliz» yoki «tabiiy emas» deb almashtirsa, bu da'voni tekshiradigan
narsa yo'q edi. Endi tarjima va taklif orasidagi har bir kichik o'zgarish (1–3 so'z, ikki chetidan
bittadan qo'shni so'z bilan) korpusda sanaladi:

    eski ibora professional tarjimalarda ko'p uchraydi, yangisi kam  →  muharrirga ogohlantirish.

N-gramm bazasi (korpus/ngramm.duckdb, bitikchi/ozbek_korpus.py) bo'lsa, hakam — o'zbek yozuvchilarining
asl asarlari: eski ibora o'zbek nasrida ko'p, yangisi kam bo'lsa — ogohlantirish; eski ibora tarjima
izi bo'lsa (tarjimalarda o'zbek nasriga nisbatan ko'p) — ogohlantirish yo'q. Bundan tashqari taklifda
paydo bo'lgan, o'zbek nasrida deyarli uchramaydigan so'z juftlari ham ko'rsatiladi.

Asliyatga sodiqlik tuzatishlari (tushib qolgan, ortiqcha, ma'no xatosi, imlo, grammatika) va
sababi yozilmagan o'zgarishlar ogohlantirish bermaydi: ularda chastota hech narsani isbotlamaydi.
Sanoq baribir hisobotda ko'rinadi. Korpus faqat dalil beradi — hukmni muharrir chiqaradi.
"""

from __future__ import annotations

import difflib
import re

from .korpus import Korpus, apostroflarni_tekisla
from .turlar import guruh, tur_nomi

SOZ = re.compile(r"[\wʻʼ]+(?:-[\wʻʼ]+)*")
ENG_KOP_SOZ = 3          # o'zgargan qism shundan uzun bo'lsa — bu qayta qurish, ibora emas
KONTEKST = 1             # ikki chetidan qo'shiladigan so'zlar
BIR_ABZATSDA = 8         # bir abzatsda ko'pi bilan nechta joy tekshiriladi
KOP_UCHRAYDI = 10        # eski ibora shundan ko'p uchrasa…
NISBAT = 3               # …va yangisidan shuncha marta ko'p bo'lsa — ogohlantirish
ASL_KOP = 30             # o'zbek nasri (n-gramm bazasi) bo'yicha: eski ibora kamida shuncha uchrasa…
ASL_NISBAT = 5           # …va yangisidan shuncha barobar ko'p bo'lsa (korpus katta — chegara balandroq)

# Sababda shular bo'lsa — sodiqlik/imlo tuzatishi, uslub emas.
SODIQLIK_BELGILARI = (
    "asliyat", "tushib", "tiklan", "maʼno", "yoʻq", "qoʻshil", "olib tashla", "ortiqcha",
    "imlo", "grammat", "kelishik", "qoida", " gb ", "glossariy", "xato", "olmosh", "sodiq",
)


def _sozlar(matn: str) -> list[str]:
    return SOZ.findall(apostroflarni_tekisla(matn).lower())


# Sababda shular bo'lsa — uslub tuzatishi (sodiqlik belgilaridan ustun).
USLUB_BELGILARI = (
    "kalka", "ravon", "tabiiy", "gʻaliz", "jonli", "ixcham", "badiiy", "ohang", "ritm",
    "takror", "oʻzbekcha", "oʻqiluvchan", "silliq",
)
# Asliyatdan iqtibos keltirilgan bo'lsa — odatda ma'no tuzatishi.
INGLIZCHA = re.compile(r"«[^»]*\b(the|of|my|our|was|were|is|a|an|to|and|in|his|her|i)\b[^»]*»", re.I)


def tuzatish_turi(sabab: str, ibora: str = "") -> str:
    """'uslub', 'sodiqlik' yoki '' (sabab yo'q — noma'lum).

    Vaqtinchalik evristika: model har tuzatishga tur belgilamaguncha sababning so'zlaridan aniqlanadi.
    Bitta sabab bir nechta tuzatishni tushuntirsa, aynan shu ibora asliyat bilan bog'lab tilga
    olingan bo'lsa — sodiqlik.
    """
    if not sabab.strip():
        return ""
    toza = " " + re.sub(r"[^\wʻʼ]+", " ", apostroflarni_tekisla(sabab).lower()) + " "
    sodiqlik_belgisi = any(belgi in toza for belgi in SODIQLIK_BELGILARI)
    tilga_olingan = any(f" {soz} " in toza for soz in ibora.split() if len(soz) >= 4)
    if tilga_olingan and sodiqlik_belgisi:
        return "sodiqlik"
    if any(belgi in toza for belgi in USLUB_BELGILARI):
        return "uslub"
    if sodiqlik_belgisi or INGLIZCHA.search(sabab):
        return "sodiqlik"
    return "uslub"


def _ozgarish_top(eski_qism: list[str], yangi_qism: list[str], ozgarishlar: list[dict]) -> dict:
    """Model yozgan o'zgarishlar ichidan shu joyga tegishlisi (bo'lmasa — bo'sh)."""
    eski_matn, yangi_matn = " ".join(eski_qism), " ".join(yangi_qism)
    for ozg in ozgarishlar:
        oldin, keyin = " ".join(_sozlar(ozg.get("oldin", ""))), " ".join(_sozlar(ozg.get("keyin", "")))
        if (eski_matn and eski_matn in oldin) or (yangi_matn and yangi_matn in keyin):
            return ozg
    return {}


def joylar(tarjima: str, taklif: str, ozgarishlar: list[dict]) -> list[dict]:
    """Tarjimadan taklifga o'tishdagi kichik o'zgarishlar: eski va yangi ibora (qo'shni so'zlar bilan)."""
    eski, yangi = _sozlar(tarjima), _sozlar(taklif)
    natija = []
    for amal, i1, i2, j1, j2 in difflib.SequenceMatcher(None, eski, yangi, autojunk=False).get_opcodes():
        if amal == "equal" or max(i2 - i1, j2 - j1) > ENG_KOP_SOZ:
            continue
        chap = eski[max(0, i1 - KONTEKST):i1]
        ong = eski[i2:i2 + KONTEKST]
        # Ikki va undan ko'p so'zli qism o'zi sanaladi; bitta so'z juda umumiy — qo'shni so'zlar bilan.
        # (Qo'shni so'z qo'shilsa, ibora haddan tashqari aniq bo'lib, korpusda topilmay qoladi.)
        eski_qism, yangi_qism = eski[i1:i2], yangi[j1:j2]
        eski_ibora = eski_qism if len(eski_qism) >= 2 else chap + eski_qism + ong
        yangi_ibora = yangi_qism if len(yangi_qism) >= 2 else chap + yangi_qism + ong
        if len(eski_ibora) < 2 or eski_ibora == yangi_ibora:
            continue
        ozg = _ozgarish_top(eski[i1:i2], yangi[j1:j2], ozgarishlar)
        natija.append({
            # Faqat almashtirishda iboralar chastotasini solishtirish ma'noli;
            # o'chirish (takror, ortiqcha so'z) yoki qo'shishda — yo'q.
            "almashtirish": bool(eski_qism) and bool(yangi_qism),
            "eski": " ".join(eski_ibora),
            "yangi": " ".join(yangi_ibora),
            "sabab": ozg.get("sabab", ""),
            "tur": tur_nomi(ozg.get("tur", "")),
        })
    return natija[:BIR_ABZATSDA]


class Dalilchi:
    """Korpus dalillari. Ikki manba:
      korpus     — «Jahon adabiyoti» FTS indeksi (eski usul, tarjimalar);
      ishorachi  — n-gramm bazasi (o'zbek asl nasri + Jahon adabiyoti), bo'lsa — asosiy hakam.
    """

    def __init__(self, korpus: Korpus | None = None, ishorachi=None, muzlatilgan: list[str] = ()):
        self.korpus = korpus
        self.ishorachi = ishorachi
        self.muzlatilgan = list(muzlatilgan)   # glossariy — ism birikmalari g'aliz deb sanalmaydi
        self._kesh: dict[str, int] = {}

    def oldindan_yukla(self, juftlar) -> None:
        """juftlar: (tarjima, taklif, ozgarishlar). Butun kitob uchun bitta so'rov (n-gramm bazasi)."""
        if not self.ishorachi:
            return
        from .korpus_ishora import birikmalar
        sorov = set()
        for tarjima, taklif, ozgarishlar in juftlar:
            for joy in joylar(tarjima, taklif, ozgarishlar):
                for ibora in (joy["eski"], joy["yangi"]):
                    sorov.add(ibora)
                    sorov.update(ibora.split())
            for sozlar in birikmalar(taklif):
                sorov.update(sozlar)
                sorov.update(" ".join(sozlar[k:k + 2]) for k in range(len(sozlar) - 1))
        self.ishorachi.ngramm.sana(sorov)

    def sana(self, ibora: str) -> int:
        """Jahon adabiyotida necha marta (FTS indeksi bo'yicha)."""
        if ibora not in self._kesh:
            self._kesh[ibora] = self.korpus.sana(ibora, misol=0).uchrash if self.korpus else 0
        return self._kesh[ibora]

    def tekshir(self, tarjima: str, taklif: str, ozgarishlar: list[dict]) -> tuple[list[dict], list[str]]:
        """(har bir joy uchun dalil, muharrirga ogohlantirishlar)."""
        dalillar, ogoh = [], []
        joy_royxati = joylar(tarjima, taklif, ozgarishlar)
        sanoq = {}
        if self.ishorachi:
            sorov = set()
            for joy in joy_royxati:
                for ibora in (joy["eski"], joy["yangi"]):
                    sorov.add(ibora)
                    sorov.update(ibora.split())
            sanoq = self.ishorachi.ngramm.sana(sorov)
        for joy in joy_royxati:
            if self.ishorachi:
                joy["eski_asl"], _, joy["eski_soni"], _, _ = sanoq.get(joy["eski"], (0, 0, 0, 0, 0))
                joy["yangi_asl"], _, joy["yangi_soni"], _, _ = sanoq.get(joy["yangi"], (0, 0, 0, 0, 0))
                joy["tarjima_izi"] = round(self.ishorachi.tarjima_izi(joy["eski"], sanoq), 1)
            else:
                joy["eski_soni"] = self.sana(joy["eski"])
                joy["yangi_soni"] = self.sana(joy["yangi"])
                joy["eski_asl"] = joy["yangi_asl"] = None
                joy["tarjima_izi"] = 0
            # Model tur belgilagan bo'lsa — o'sha; eski natijalarda — sababdan taxmin.
            turi = {"majburiy": "sodiqlik", "uslub": "uslub"}.get(guruh(joy["tur"]))                 or tuzatish_turi(joy["sabab"], joy["eski"])
            joy["sodiqlik"] = turi == "sodiqlik"
            if self.ishorachi:
                # Hakam — o'zbek yozuvchilari. Faqat bir xil uzunlikdagi to'g'ridan-to'g'ri almashtirish
                # solishtiriladi («sekin o'rnimdan» → «ohista o'rnimdan»): uzunroq ibora tabiiy ravishda kam
                # uchraydi, uni qisqasi bilan solishtirish ma'nosiz. Eski ibora o'zbek nasrida ko'p, yangisi
                # ASL_NISBAT barobar kam, eski esa tarjima izi emas — sinonimga almashtirish shartmi?
                joy["shubha"] = (
                    turi == "uslub" and joy["almashtirish"] and not joy["tarjima_izi"]
                    and len(joy["eski"].split()) == len(joy["yangi"].split())
                    and joy["eski_asl"] >= ASL_KOP
                    and joy["eski_asl"] >= ASL_NISBAT * max(joy["yangi_asl"], 1)
                )
            else:
                joy["shubha"] = (
                    turi == "uslub" and joy["almashtirish"]
                    and joy["eski_soni"] >= KOP_UCHRAYDI
                    and joy["eski_soni"] >= NISBAT * max(joy["yangi_soni"], 1)
                )
            if joy["eski_soni"] or joy["yangi_soni"] or joy["eski_asl"] or joy["yangi_asl"]:
                dalillar.append(joy)
            if joy["shubha"]:
                ogoh.append(
                    f"«{joy['eski']}» oʻzbek nasrida {joy['eski_asl']} marta uchraydi "
                    f"(«{joy['yangi']}» — {joy['yangi_asl']}): uslub tuzatishi shartmi?"
                    if self.ishorachi else
                    f"«{joy['eski']}» Jahon adabiyotida {joy['eski_soni']} marta uchraydi "
                    f"(«{joy['yangi']}» — {joy['yangi_soni']}): uslub tuzatishi shartmi?"
                )
        if self.ishorachi:
            ogoh += self.yangi_galiz(tarjima, taklif)
        return dalillar, ogoh

    def yangi_galiz(self, tarjima: str, taklif: str) -> list[str]:
        """Taklifda paydo bo'lgan, o'zbek nasrida deyarli uchramaydigan so'z juftlari."""
        from .korpus_ishora import birikmalar, ismlar, _ism_bormi

        def juftlar(matn: str) -> set[tuple[str, str]]:
            return {sozlar[k:k + 2] for sozlar in birikmalar(matn) for k in range(len(sozlar) - 1)}

        yangilar = juftlar(taklif) - juftlar(tarjima)
        ism_sozlar = ismlar(tarjima + " " + taklif, self.muzlatilgan)
        yangilar = {juft for juft in yangilar if not _ism_bormi(juft, ism_sozlar)}
        if not yangilar:
            return []
        sorov = {" ".join(juft) for juft in yangilar} | {soz for juft in yangilar for soz in juft}
        sanoq = self.ishorachi.ngramm.sana(sorov)
        topilgan = []
        for juft in yangilar:
            kutilgan = self.ishorachi.galiz(" ".join(juft), sanoq)
            if kutilgan:
                topilgan.append((kutilgan, " ".join(juft)))
        return [f"Taklifdagi yangi birikma «{birikma}» oʻzbek nasrida deyarli uchramaydi "
                f"(kutilgan ~{kutilgan:.0f} marta): gʻalizmi?" for kutilgan, birikma in sorted(topilgan, reverse=True)]
