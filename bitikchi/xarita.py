"""Kitob xaritasi: sayqaldan oldin butun matnni bir o'qish.

Abzats-abzats ishlaydigan muharrir kitobni butun ko'rmaydi: leytmotiv so'zlar har joyda boshqacha
berilgani, «Uning aytishicha» kabi takroriy tiklar, hikoyachi ovozining asar davomida o'zgarishi,
yozuvlar (kundalik, boblar) tuzilmasi — bularni faqat butun matnni o'qigan ko'radi.

«xaritachi» agenti manba papkasidagi asliyat.txt va tarjima.txt ni o'qib, ish papkasiga yozadi:
    xarita.md    muharrir uchun matn (korsatma.md ga «Kitob xaritasi» bo'limi bo'lib kiradi)
    xarita.json  kod uchun: {"leytmotivlar": [{"asl": "creep", "tanlangan": ["emakla"],
                 "boshqa": ["oʻrmala", "tirmash"], "izoh": "..."}], "tiklar": ["aytishicha"]}

Kod sayqaldan keyin leytmotiv shakllarini sanaydi: taklif «boshqa» shaklni kiritsa yoki
«tanlangan»dan chetga chiqsa — hisobotda ogohlantirish.
"""

from __future__ import annotations

import re
from pathlib import Path

from .kirish import oqi_json

XARITACHI_KORSATMA = """Siz nashriyotning bosh muharririsiz. Sayqaldan oldin kitobni (yoki bobni) butun o'qib, abzats-abzats
ishlaydigan muharrirga «kitob xaritasi» tuzasiz. Sizga manba papkasi beriladi: asliyat.txt va
tarjima.txt (abzatslar bo'sh qator bilan ajratilgan, tartibi bir xil), bo'lsa — kitob-qoidalari.md.

Ikkala faylni to'liq o'qing (uzun bo'lsa — qism-qism, lekin oxirigacha). Keyin ikkita fayl yozing.

1. <ish>/xarita.md — muharrir uchun, 400–700 so'z, bo'limlari:
   - **Ovoz.** Kim gapiradi, qanday registrda (kitobiy / og'zaki / rasmiy), kinoya bormi, asar davomida
     ovoz o'zgaradimi (masalan, hikoyachi parchalanib boradi: gaplar qisqaradi, mantiq uziladi) —
     qayerdan boshlab, qanday. Muharrir buni tekislab yubormasligi kerak.
   - **Leytmotivlar.** Asliyatda qaytarilib keladigan kalit so'z va obrazlar (5–12 ta), tarjimada
     ular qanday berilgan (barcha shakllar, necha marta), qaysi shaklni tanlash kerak va nega.
   - **Takroriy tiklar.** Tarjimada ko'zga tashlanadigan, abzatsdan abzatsga qaytarilib charchatadigan
     qurilmalar («Uning aytishicha», «Shunday qilib», gap boshidagi «U», «Bu») — soni va tavsiya.
   - **Tuzilma.** Boblar, kundalik yozuvlari, xatlar — chegaralari qayerda, muharrir nimani saqlashi kerak.
   - **Xavfli joylar.** Tarjimada ma'no yoki ohang jihatidan shubhali 5–10 abzats (raqami bilan) —
     muharrir ularga alohida qarasin.
   - **Qoldiring.** Tarjimonning yaxshi topilmalari — muharrir tegmasin.
   Abzats raqamlari: tarjima.txt dagi tartib (1 dan). Matn o'zbek tilida, lotin, ʻ ʼ belgilari bilan.

2. <ish>/xarita.json — kod uchun, aynan shu shakl:
   {"leytmotivlar": [
      {"asl": "creep", "tanlangan": ["emakla"], "boshqa": ["oʻrmala", "tirmash"],
       "izoh": "asosiy obraz; bir xil berilsin"}
    ],
    "tiklar": [{"shakl": "aytishicha", "soni": 10, "tavsiya": "..."}],
    "ovoz_burilishlari": [{"abzats": 150, "izoh": "shu yerdan gaplar qisqaradi"}]}
   "tanlangan" va "boshqa" — o'zak shakllar (kichik harf, qo'shimchasiz: «emakla», «xayol»), kod
   ular bilan boshlanadigan so'zlarni sanaydi. Faqat haqiqatan bir xil berilishi kerak bo'lgan
   leytmotivlarni yozing: ma'nosi kontekstga qarab o'zgaradigan so'z («fancy» = xayol / tuyulmoq)
   leytmotiv bo'lsa ham, «tanlangan»ga bir nechta shakl kiritish mumkin.

Fayllarni yozishda xavfsizlik filtri bitta lotin harfidan keyin ikki nuqta kelgan matnni («yoʻq:»)
to'sib qo'yishi mumkin — shunday joyni boshqacha ifodalang (ikki nuqtani olib tashlang yoki tire qo'ying).
Faqat <ish>/xarita.md va <ish>/xarita.json ga yozing.
"""


XARITACHI_ASLIYATSIZ = """Siz nashriyotning bosh muharririsiz. Sayqaldan oldin kitobni (yoki bobni) butun o'qib, abzats-abzats
ishlaydigan muharrirga «kitob xaritasi» tuzasiz. Sayqal o'zbek tilida, asliyatsiz qilinadi: asliyat bilan
solishtirish tahrir zanjirida bajarilgan. Shuning uchun siz ham faqat tarjima.txt ni o'qiysiz (manba
papkasida asliyat.txt bo'lsa ham — ochmang); bo'lsa, kitob-qoidalari.md ni ham o'qing.

tarjima.txt ni to'liq o'qing (uzun bo'lsa — qism-qism, lekin oxirigacha). Keyin ikkita fayl yozing.

1. <ish>/xarita.md — muharrir uchun, 400–700 so'z, bo'limlari:
   - **Ovoz.** Kim gapiradi, qanday registrda (kitobiy / og'zaki / rasmiy), kinoya bormi, asar davomida
     ovoz o'zgaradimi — qayerdan boshlab, qanday. Muharrir buni tekislab yubormasligi kerak.
   - **Leytmotivlar.** Matnda qaytarilib keladigan kalit so'z va obrazlar (5–12 ta): har biri qanday shakllarda
     berilgan (necha marta), qaysi shaklni tanlash kerak va nega. Bir tushuncha ikki-uch so'z bilan berilgan
     bo'lsa — bu birinchi ish.
   - **Takroriy tiklar.** Abzatsdan abzatsga qaytarilib charchatadigan qurilmalar («Uning aytishicha»,
     «Shuning uchun», gap boshidagi «U», «Bu», «…shi mumkin» qatori) — soni va tavsiya.
   - **Tuzilma.** Boblar, yozuvlar, xatlar, sarlavhalar — chegaralari, muharrir nimani saqlashi kerak.
   - **Xavfli joylar.** O'qilishi og'ir, ma'nosi chalkash yoki tarjima hidi kuchli 5–10 abzats (raqami bilan).
   - **Qoldiring.** Tarjimon va muharrirning yaxshi topilmalari — tegilmasin.
   Abzats raqamlari: tarjima.txt dagi tartib (1 dan). Matn o'zbek tilida, lotin, ʻ ʼ belgilari bilan.

2. <ish>/xarita.json — kod uchun, aynan shu shakl:
   {"leytmotivlar": [
      {"asl": "sudralish obrazi", "tanlangan": ["oʻrmala"], "boshqa": ["emakla", "sudral"],
       "izoh": "asosiy obraz; bir xil berilsin"}
    ],
    "tiklar": [{"shakl": "aytishicha", "soni": 10, "tavsiya": "..."}],
    "ovoz_burilishlari": [{"abzats": 150, "izoh": "shu yerdan gaplar qisqaradi"}]}
   "asl" — tushunchaning nomi (o'zbekcha); "tanlangan" va "boshqa" — o'zak shakllar (kichik harf,
   qo'shimchasiz), kod ular bilan boshlanadigan so'zlarni sanaydi.

Fayllarni yozishda bitta lotin harfidan keyin ikki nuqta («yoʻq:») ishlatmang — tire qo'ying.
Faqat <ish>/xarita.md va <ish>/xarita.json ga yozing.
"""


def xaritachi_korsatmasi(asliyatsiz: bool) -> str:
    return XARITACHI_ASLIYATSIZ if asliyatsiz else XARITACHI_KORSATMA


def yukla(ish: Path) -> dict | None:
    return oqi_json(ish / "xarita.json")


def xarita_matni(ish: Path) -> str:
    yol = ish / "xarita.md"
    return yol.read_text(encoding="utf-8-sig") if yol.exists() else ""


def _shakl_soni(matn: str, ozak: str) -> int:
    return len(re.findall(rf"(?<![\wʻʼ]){re.escape(ozak.lower())}", matn.lower()))


def tekshir(tarjima: str, taklif: str, xarita: dict | None) -> list[str]:
    """Taklif leytmotivni «boshqa» shaklga o'tkazsa yoki yangi «boshqa» shakl kiritsa — ogohlantirish."""
    if not xarita:
        return []
    ogoh = []
    for motiv in xarita.get("leytmotivlar", []):
        tanlangan = [shakl.lower() for shakl in motiv.get("tanlangan", [])]
        for shakl in motiv.get("boshqa", []):
            eski, yangi = _shakl_soni(tarjima, shakl), _shakl_soni(taklif, shakl)
            if yangi > eski:
                ogoh.append(f"Leytmotiv «{motiv.get('asl', '')}»: taklifda «{shakl}» shakli ({yangi}), "
                            f"xaritada tanlangani — {', '.join('«' + t + '»' for t in tanlangan) or '—'}")
            elif eski and yangi == eski and not any(_shakl_soni(taklif, t) for t in tanlangan):
                ogoh.append(f"Leytmotiv «{motiv.get('asl', '')}»: «{shakl}» qoldirilgan, xaritada tanlangani — "
                            f"{', '.join('«' + t + '»' for t in tanlangan) or '—'}")
    return ogoh


def hisob(matnlar: list[str], xarita: dict | None) -> list[tuple[str, dict[str, int]]]:
    """Har leytmotiv uchun shakllar sanog'i (butun matn bo'yicha): [(asl, {shakl: soni})]."""
    if not xarita:
        return []
    matn = " ".join(matnlar)
    natija = []
    for motiv in xarita.get("leytmotivlar", []):
        shakllar = {shakl: _shakl_soni(matn, shakl)
                    for shakl in list(motiv.get("tanlangan", [])) + list(motiv.get("boshqa", []))}
        natija.append((motiv.get("asl", ""), shakllar))
    return natija
