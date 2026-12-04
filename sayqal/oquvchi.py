"""Ko'r o'quvchi bosqichi: asliyatsiz o'qish.

Muharrir har gapni inglizchasi bilan yonma-yon ko'rsa, beixtiyor uning qurilishini saqlaydi.
Shuning uchun sayqaldan oldin alohida agent («oquvchi») matnni o'zbek kitobxoni sifatida,
asliyatni KO'RMASDAN o'qib, qoqilgan joylarini belgilaydi. Keyin muharrir shu joylarni asliyat
bilan qayta yozadi.

Fayllar (ish/<kitob>/oquvchi/):
    korsatma.md          o'quvchi uchun ko'rsatma
    bolaklar/NNN.json    faqat o'zbekcha abzatslar (asliyat yo'q)
    natijalar/NNN.json   o'quvchi javobi: har abzatsga baho va qoqilgan joylar

`oquvchi_qolla` natijalarni bolaklar/NNN.json dagi abzatslarga "oquvchi" maydoni qilib
biriktiradi va korsatma.md ni qayta yozadi.
"""

from __future__ import annotations

from pathlib import Path

from .kirish import korsatmani_yoz, oqi_json, yoz_json

OQUVCHI_KORSATMA = """Siz o'zbek kitobxonisiz — talabchan, ko'p o'qigan, lekin tarjimon ham, muharrir ham emassiz.
Sizga tarjima kitobdan ketma-ket abzatslar beriladi. Asliyat berilmaydi va kerak ham emas: siz
kitobni do'kondan olgan odamdek o'qiysiz.

Vazifa: o'qish davomida QOQILGAN joylarni belgilash. Qoqilish — bu:
- gapni ikki marta o'qishga majbur bo'ldingiz (so'z tartibi, uzun aniqlovchi zanjiri, noaniq olmosh);
- «bu tarjima» degan hid keldi (o'zbek yozuvchisi bunday demaydi: kalka, yot qurilma, ortiqcha
  olmosh, «…ni amalga oshirdi», «…ga ega», «qaysiki», «holda», ot zanjiri);
- so'z noto'g'ri yoki o'rinsiz tuyuldi (ma'nosi bu yerga tushmaydi, registri boshqa: kitobiy so'z
  og'zaki nutqda, jaydari so'z muallif bayonida);
- ritm buzildi (uzuq-yuluq gaplar, bir xil boshlanadigan gaplar ketma-ket, bir xil qo'shimcha takrori);
- ohang tushdi (hayajonli joy sovuq, kinoya yo'qolgan, dialog qog'ozdek);
- bir narsa tushunarsiz qoldi (kim gapirdi, kimga, nima nazarda tutilgan).

Belgilamang: imlo va tinish mayda xatolarini (ularni kod tekshiradi); «men boshqacha yozardim»
degan did farqini — faqat haqiqatan qoqilgan joyni.

Javob — JSON massiv, har abzatsga bitta element:
{"id": 12, "baho": "ravon" | "qoqildim" | "ogʻir",
 "joylar": [{"parcha": "abzatsdan aynan ko'chirilgan 2–8 so'z", "muammo": "nima halal berdi, bir jumla"}]}
- "ravon" — bir o'qishda tushundim, hech narsa halal bermadi: "joylar" bo'sh.
- "qoqildim" — 1–2 joyda to'xtadim.
- "ogʻir" — abzats umuman og'ir o'qiladi, qayta yozish kerak; eng muhim 2–4 joyni ko'rsating.
- "parcha" — matndan harfma-harf (ʻ ʼ belgilari bilan), muharrir uni topa olishi kerak.
- Bo'lak oxirida qo'shimcha element: {"id": 0, "bolak_izohi": "bo'lak bo'yicha umumiy kuzatuv:
  qaytalanadigan tiklar («Uning aytishicha» har ikki abzatsda), ovoz bir tekisligi, dialog sifati — 2–4 jumla"}.

Ovoz chiqarib o'qigandek o'qing: qoqilgan joyni his qilasiz. Abzatsni qayta yozmang — bu muharrir ishi.
"""

OQUVCHI_BOLIMI = """
## Ko'r o'quvchi belgilari

Ba'zi abzatslarda "oquvchi" maydoni (API'da <oquvchi> bloki) bor: asliyatni ko'rmagan o'zbek
kitobxoni shu abzatsni o'qib qoqilgan joylar («parcha» — «muammo») va umumiy bahosi
(ravon / qoqildim / ogʻir). Bu — sizning asosiy ish ro'yxatingiz:
- har bir qoqilgan joyni hal qiling: ma'noni saqlab, o'quvchi qoqilmaydigan qilib qayta yozing;
  faqat o'quvchi adashgan bo'lsa (joy ataylab shunday: badiiy qurilma, personaj nutqi) — qoldiring va
  "izoh"da yozing;
- «ogʻir» baholi abzatsni yaxlit qayta yozing, bitta-ikkita so'z bilan cheklanmang;
- «ravon» baholi abzatsga sodiqlik xatosi bo'lmasa, deyarli tegmang — o'quvchi uni yaxshi qabul qilgan.
O'quvchi belgilamagan, lekin siz ko'rgan kamchilikni ham tuzating — o'quvchi hamma narsani ko'rmaydi.
"""


def oquvchi_tayyorla(ish: Path) -> int:
    """bolaklar/NNN.json → oquvchi/bolaklar/NNN.json (faqat o'zbekcha). Qaytaradi: bo'laklar soni."""
    sozlamalar = oqi_json(ish / "sozlamalar.json")
    if sozlamalar is None:
        raise SystemExit(f"{ish} ish papkasi emas. Avval 'tayyorla'.")
    papka = ish / "oquvchi"
    (papka / "bolaklar").mkdir(parents=True, exist_ok=True)
    (papka / "natijalar").mkdir(parents=True, exist_ok=True)
    (papka / "korsatma.md").write_text(OQUVCHI_KORSATMA, encoding="utf-8")
    for nom in sozlamalar["bolaklar"]:
        bandlar = oqi_json(ish / "bolaklar" / nom, [])
        yoz_json(papka / "bolaklar" / nom, [{"id": band["id"], "matn": band["tarjima"]} for band in bandlar])
    return len(sozlamalar["bolaklar"])


def oquvchi_qolla(ish: Path) -> dict:
    """oquvchi/natijalar → bolaklar/NNN.json ichiga "oquvchi" maydoni; korsatma.md qayta yoziladi."""
    sozlamalar = oqi_json(ish / "sozlamalar.json")
    sanoq = {"ravon": 0, "qoqildim": 0, "ogʻir": 0, "joylar": 0, "javobsiz": 0}
    izohlar = []
    for nom in sozlamalar["bolaklar"]:
        javoblar = {}
        for javob in oqi_json(ish / "oquvchi" / "natijalar" / nom, []):
            if int(javob.get("id", 0)) == 0:
                if javob.get("bolak_izohi"):
                    izohlar.append(f"{nom}: {javob['bolak_izohi']}")
                continue
            javoblar[int(javob["id"])] = javob
        bandlar = oqi_json(ish / "bolaklar" / nom, [])
        for band in bandlar:
            javob = javoblar.get(band["id"])
            if not javob:
                sanoq["javobsiz"] += 1
                band.pop("oquvchi", None)
                continue
            baho = javob.get("baho", "")
            sanoq[baho if baho in sanoq else "javobsiz"] += 1
            joylar = [{"parcha": joy.get("parcha", ""), "muammo": joy.get("muammo", "")}
                      for joy in javob.get("joylar", []) if joy.get("parcha") or joy.get("muammo")]
            sanoq["joylar"] += len(joylar)
            band["oquvchi"] = {"baho": baho, "joylar": joylar}
        yoz_json(ish / "bolaklar" / nom, bandlar)
    sozlamalar["oquvchi"] = {kalit: qiymat for kalit, qiymat in sanoq.items()}
    sozlamalar["oquvchi_izohlari"] = izohlar
    yoz_json(ish / "sozlamalar.json", sozlamalar)
    korsatmani_yoz(ish, sozlamalar)
    return sanoq
