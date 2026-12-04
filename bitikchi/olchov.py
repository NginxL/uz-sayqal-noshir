"""Bitikchi taklifini muharrirning haqiqiy tahriri (mezon) bilan solishtirish.

Uchala matn so'zlarga bo'linadi. Tahrirdan oldingi matnning qaysi so'z o'rinlarini muharrir
o'zgartirgan va qaysilarini Bitikchi o'zgartirgan — shu ikki to'plam solishtiriladi:
  topdi  = ikkalasi ham o'zgartirgan / muharrir o'zgartirgan   (muharrir tuzatgan joylarning qanchasi topildi)
  aniqlik = ikkalasi ham o'zgartirgan / Bitikchi o'zgartirgan  (Bitikchi tekkan joylarning qanchasi o'rinli)
Bu joyni topganini o'lchaydi, so'z tanlovi bir xilligini emas: bitta xatoni ikki muharrir
turli so'z bilan tuzatishi mumkin.
"""

from __future__ import annotations

import difflib
import re

SOZ = re.compile(r"[\wʻʼ‘’'-]+")


def sozlar(matn: str) -> list[str]:
    return SOZ.findall(matn.lower().replace("‘", "ʻ").replace("’", "ʼ"))


def ozgargan_orinlar(oldin: str, keyin: str) -> set[int]:
    """Oldingi matndagi o'zgargan yoki o'chirilgan so'z o'rinlari (qo'shilish — chap qo'shni o'rinda)."""
    natija: set[int] = set()
    for amal, i1, i2, _j1, _j2 in difflib.SequenceMatcher(None, sozlar(oldin), sozlar(keyin), autojunk=False).get_opcodes():
        if amal != "equal":
            natija.update(range(i1, i2) if i2 > i1 else [i1])
    return natija


def oxshashlik(birinchi: str, ikkinchi: str) -> float:
    return difflib.SequenceMatcher(None, sozlar(birinchi), sozlar(ikkinchi), autojunk=False).ratio()


def solishtir(oldin: str, taklif: str, mezon: str) -> dict:
    muh, bit = ozgargan_orinlar(oldin, mezon), ozgargan_orinlar(oldin, taklif)
    return {
        "sozlar": len(sozlar(oldin)),
        "muharrir": len(muh),
        "bitikchi": len(bit),
        "umumiy": len(muh & bit),
        "oldin_mezon": oxshashlik(oldin, mezon),
        "taklif_mezon": oxshashlik(taklif, mezon),
    }
