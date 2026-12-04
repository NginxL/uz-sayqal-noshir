"""1-dvigatel: Claude API orqali qayta yozish.

Kalit: ANTHROPIC_API_KEY muhit o'zgaruvchisi (yoki `ant auth login` profili).
Ish to'xtab qolsa, qayta ishga tushiring — tayyor abzatslar o'tkazib yuboriladi.
"""

import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .kirish import oqi_json, yoz_json
from .prompt import JAVOB_SXEMASI, abzats_xabari

MODEL = "claude-opus-5-5"


def sorov_parametrlari(korsatma: str, band: dict, effort: str) -> dict:
    return {
        "model": MODEL,
        "max_tokens": 16000,
        # Ko'rsatma butun kitob uchun bir xil — keshlanadi va arzonroq tushadi.
        "system": [{"type": "text", "text": korsatma, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": abzats_xabari(band)}],
        "output_config": {
            "effort": effort,
            "format": {"type": "json_schema", "schema": JAVOB_SXEMASI},
        },
        # Model xavfsizlik sababli rad etsa, so'rov avtomatik boshqa modelda qayta bajariladi.
        "betas": ["server-side-fallback-2026-07-01"],
        "fallbacks": "default",
    }


def _bitta_abzats(client, korsatma: str, band: dict, effort: str) -> dict:
    javob = client.beta.messages.create(**sorov_parametrlari(korsatma, band, effort))
    if javob.stop_reason == "refusal":
        return {
            "id": band["id"], "taklif": band["tarjima"], "ozgarishlar": [],
            "sodiqlik": "shubhali", "izoh": "Model bu abzatsni qayta yozishni rad etdi — qo'lda ko'ring.",
        }
    if javob.stop_reason == "max_tokens":
        raise RuntimeError("javob max_tokens chegarasida uzilib qoldi")
    matn = next(b.text for b in javob.content if b.type == "text")
    natija = json.loads(matn)
    natija["id"] = band["id"]
    return natija


def _id_boyicha(natija: dict) -> int:
    return natija["id"]


def ishga_tushir(ish: Path, effort: str = "high", parallel: int = 4, quruq: bool = False) -> None:
    sozlamalar = oqi_json(ish / "sozlamalar.json")
    korsatma = (ish / "korsatma.md").read_text(encoding="utf-8")

    if quruq:
        birinchi = oqi_json(ish / "bolaklar" / sozlamalar["bolaklar"][0])[0]
        print(json.dumps(sorov_parametrlari(korsatma, birinchi, effort), ensure_ascii=False, indent=2))
        print("\n(quruq rejim: so'rov yuborilmadi)")
        return

    import anthropic  # quruq rejimda kutubxona shart emas

    client = anthropic.Anthropic(max_retries=5)
    jami_xato = 0
    for nom in sozlamalar["bolaklar"]:
        bandlar = oqi_json(ish / "bolaklar" / nom)
        natija_yoli = ish / "natijalar" / nom
        tayyor = {int(n["id"]): n for n in oqi_json(natija_yoli, [])}
        qolgan = [b for b in bandlar if b["id"] not in tayyor]
        if not qolgan:
            print(f"{nom}: tayyor")
            continue

        qulf = threading.Lock()
        with ThreadPoolExecutor(max_workers=parallel) as havza:
            ishlar = {havza.submit(_bitta_abzats, client, korsatma, b, effort): b for b in qolgan}
            for kelajak in as_completed(ishlar):
                band = ishlar[kelajak]
                try:
                    n = kelajak.result()
                except anthropic.AuthenticationError:
                    raise SystemExit("API kaliti noto'g'ri yoki berilmagan (ANTHROPIC_API_KEY).")
                except (anthropic.APIError, RuntimeError, json.JSONDecodeError, StopIteration) as xato:
                    jami_xato += 1
                    print(f"  ✗ {band['id']}-abzats: {xato}")
                    continue
                with qulf:
                    tayyor[n["id"]] = n
                    yoz_json(natija_yoli, sorted(tayyor.values(), key=_id_boyicha))
                print(f"  ✓ {band['id']}-abzats ({n['sodiqlik']})")
        print(f"{nom}: {len(tayyor)}/{len(bandlar)}")

    if jami_xato:
        print(f"\n{jami_xato} ta abzatsda xato. Buyruqni qayta bering — faqat qolganlari bajariladi.")
