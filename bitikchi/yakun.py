"""Muharrir qarorlarini qo'llash: yakuniy tarjima va o'rganish jurnali."""

import json
from datetime import datetime
from pathlib import Path

from .kirish import hammasini_yukla, oqi_json

JURNAL_PAPKA = Path(__file__).resolve().parent.parent / "jurnal"


def birlashtir(ish: Path, qarorlar_yoli: Path) -> None:
    sozlamalar, bandlar, natijalar = hammasini_yukla(ish)
    qarorlar = {int(k): v for k, v in (oqi_json(qarorlar_yoli, {}) or {}).items()}
    if not qarorlar:
        raise SystemExit(f"Qarorlar topilmadi: {qarorlar_yoli}\nHisobotda «Qarorlarni saqlash» tugmasini bosing.")

    yakuniy, jurnal = [], []
    sanoq = {"qabul": 0, "tahrir": 0, "rad": 0, "qaror yo'q": 0}
    for band in bandlar:
        qaror = qarorlar.get(band["id"], {}).get("qaror")
        taklif = (natijalar.get(band["id"]) or {}).get("taklif", "")
        if qaror == "qabul" and taklif:
            matn = taklif
        elif qaror == "tahrir":
            matn = qarorlar[band["id"]]["matn"]
        else:
            matn = band["tarjima"]
        sanoq[qaror if qaror in sanoq else "qaror yo'q"] += 1
        yakuniy.append(matn)
        if qaror:
            jurnal.append({
                "kitob": sozlamalar["kitob"], "id": band["id"],
                "uslub": sozlamalar["uslub"], "daraja": sozlamalar["daraja"],
                "asl": band["asl"], "tarjima": band["tarjima"], "taklif": taklif,
                "qaror": qaror, "yakuniy": matn,
            })

    (ish / "yakuniy-tarjima.txt").write_text("\n\n".join(yakuniy) + "\n", encoding="utf-8")
    JURNAL_PAPKA.mkdir(exist_ok=True)
    jurnal_yoli = JURNAL_PAPKA / f"{sozlamalar['kitob']}.jsonl"
    vaqt = datetime.now().isoformat(timespec="seconds")
    with jurnal_yoli.open("w", encoding="utf-8") as f:
        for yozuv in jurnal:
            f.write(json.dumps({**yozuv, "vaqt": vaqt}, ensure_ascii=False) + "\n")

    # O'rganish halqasi: qarorlar namunalar bankiga (bank bo'lsa).
    from .bank import STANDART_BANK, bankga_qosh, qarorlardan
    if STANDART_BANK.exists():
        qoshildi = bankga_qosh(qarorlardan(ish, qarorlar, sozlamalar, bandlar, natijalar))
        print(f"Bank: {qoshildi} ta yangi namuna (muharrir qarorlaridan) → {STANDART_BANK}")

    print(f"Yakuniy tarjima: {ish / 'yakuniy-tarjima.txt'}")
    print(f"Jurnal: {jurnal_yoli} ({len(jurnal)} yozuv)")
    print("  " + ", ".join(f"{k}: {v}" for k, v in sanoq.items()))
