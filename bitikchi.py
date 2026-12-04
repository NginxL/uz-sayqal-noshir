"""Bitikchi — buyruqlar.

    python bitikchi.py tayyorla manba/kitob --uslub badiiy --daraja yengil
    python bitikchi.py api ish/kitob                  # 1-dvigatel: Claude API
    (yoki Claude Code'da: "bitikchi agenti bilan ish/kitob ni qayta yoz")   # 2-dvigatel
    python bitikchi.py hisobot ish/kitob
    python bitikchi.py birlashtir ish/kitob qarorlar.json
    python bitikchi.py korpus-qur                     # «Jahon adabiyoti» indeksi (bir marta)
    python bitikchi.py korpus "chidab bo'lmas darajada"
    python bitikchi.py ozbek-korpus-qur              # o'zbek adabiy korpusi + n-grammlar (bir marta, ~1 soat)

Sayqal (to'liq tartib, Claude Code'da):
    tayyorla → «xaritachi agenti» (ish/xarita.md) → oquvchi-tayyorla → «oquvchi agentlari» → oquvchi-qolla
    → «bitikchi agentlari» → hisobot / word → muharrir qarorlari → birlashtir (qarorlar bankga qaytadi)
    ab-tayyorla ish/A ish/B → hakam → ab-hisobla   # ikki variantni ko'r solishtirish
"""

import argparse
import sys
from pathlib import Path

from bitikchi.uslublar import DARAJALAR, STANDART_DARAJA, STANDART_USLUB, USLUBLAR

ILDIZ = Path(__file__).resolve().parent


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    p = argparse.ArgumentParser(prog="bitikchi", description="Tarjimani asliyat bilan solishtirib qayta yozish")
    sub = p.add_subparsers(dest="buyruq", required=True)

    t = sub.add_parser("tayyorla", help="asliyat.txt + tarjima.txt dan ish papkasini tayyorlash")
    t.add_argument("manba", type=Path, help="asliyat.txt, tarjima.txt, (ixtiyoriy) glossariy.txt joylashgan papka")
    t.add_argument("--ish", type=Path, help="ish papkasi (standart: ish/<manba nomi>)")
    t.add_argument("--uslub", default=STANDART_USLUB, choices=list(USLUBLAR))
    t.add_argument("--daraja", default=STANDART_DARAJA, choices=list(DARAJALAR))
    t.add_argument("--bolak", type=int, default=25, help="bir bo'lakdagi abzatslar soni (agent uchun)")
    t.add_argument("--qoidalar", type=Path, default=ILDIZ / "qoidalar" / "nashriyot-qoidalari.md")
    t.add_argument("--namunalar", type=Path, help="muharrirning haqiqiy tahrirlari (oldin → keyin), ko'rsatmaga qo'shiladi")
    t.add_argument("--bank", type=Path, help="namunalar banki (bank/namunalar.jsonl): har abzatsga o'xshash tahrirlar")
    t.add_argument("--asliyat-bilan", action="store_true",
                   help="sayqalda ham asliyatni dvigatelga ko'rsatish (standart: sayqal asliyatsiz, o'zbek tilida)")
    t.add_argument("--ishorasiz", action="store_true",
                   help="korpus ishoralarisiz (standart: korpus/ngramm.duckdb bo'lsa — har abzatsga ishoralar)")

    a = sub.add_parser("api", help="1-dvigatel: Claude API orqali qayta yozish")
    a.add_argument("ish", type=Path)
    a.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    a.add_argument("--parallel", type=int, default=4)
    a.add_argument("--quruq", action="store_true", help="so'rovni yubormasdan faqat ko'rsatish")

    h = sub.add_parser("hisobot", help="HTML hisobot (diff + qaror tugmalari)")
    h.add_argument("ish", type=Path)
    h.add_argument("--korpussiz", action="store_true", help="Jahon adabiyoti dalillarisiz")
    h.add_argument("--indeks", type=Path, help="korpus indeksi (standart: korpus/jahon_adabiyoti.sqlite)")

    w = sub.add_parser("word", help="Word (.docx) solishtirma jadval — muharrir ko'rib chiqishi uchun")
    w.add_argument("ish", type=Path)
    w.add_argument("--chiqish", type=Path, help="standart: <ish>/solishtirma.docx")
    w.add_argument("--nom", default="", help="hujjat sarlavhasi (masalan: «Kitob nomi» — 1-bob)")
    w.add_argument("--kitob-belgilari", action="store_true", help="ʻ ʼ o'rniga ‘ ’ (kitob shu belgilarda terilgan bo'lsa)")
    w.add_argument("--korpussiz", action="store_true")
    w.add_argument("--mezon", type=Path, help="muharrirning haqiqiy yakuniy tahriri (abzatslari ish bilan bir xil) — solishtirish uchun")

    v = sub.add_parser("vyorstkaga", help="takliflarni vyorstka matniga (tegli .txt) qaytarib alohida faylga yozish")
    v.add_argument("ish", type=Path)
    v.add_argument("toliq", type=Path, help="vyorstka matni (tayyorla shu fayldan tarjima.txt olgan)")
    v.add_argument("--chiqish", type=Path, help="standart: <toliq>_sayqal.txt (asl fayl o'zgarmaydi)")
    v.add_argument("--tartib", type=Path, help="standart: <manba>/tartib.json")
    v.add_argument("--qarorlar", type=Path, help="hisobotdan saqlangan qarorlar.json: faqat qabul/tahrir qarorlari qo'yiladi")

    b = sub.add_parser("birlashtir", help="qarorlarni qo'llab yakuniy tarjima chiqarish")
    b.add_argument("ish", type=Path)
    b.add_argument("qarorlar", type=Path, nargs="?", help="standart: <ish>/qarorlar.json")

    km = sub.add_parser("korpus-matn", help="«Jahon adabiyoti» PDF sonlarini matnga o'girish (korpus-qur dan oldin)")
    km.add_argument("pdf", type=Path, help="JA_YYYY-MM.pdf fayllari papkasi")
    km.add_argument("--korpus", type=Path, help="korpus papkasi, matn/ shu yerga yoziladi (standart: BITIKCHI_JAHON_MANBA)")

    kq = sub.add_parser("korpus-qur", help="«Jahon adabiyoti» korpusidan qidiruv indeksini qurish")
    kq.add_argument("--korpus", type=Path, help="korpus papkasi (standart: BITIKCHI_JAHON_MANBA yoki korpus/manba/jahon_adabiyoti)")
    kq.add_argument("--indeks", type=Path, help="indeks fayli (standart: korpus/jahon_adabiyoti.sqlite)")

    oq = sub.add_parser("ozbek-korpus-qur", help="o'zbek adabiy korpusi + Jahon adabiyoti: birikmalar sanog'i (bir marta)")
    oq.add_argument("--manba", type=Path, help="Digitaluz parquet papkasi (standart: BITIKCHI_OZBEK_MANBA yoki korpus/manba/digitaluz)")
    oq.add_argument("--faqat-ngramm", action="store_true", help="korpus/adabiy tayyor bo'lsa — faqat sanoqlarni qayta qurish")

    ot = sub.add_parser("oquvchi-tayyorla", help="ko'r o'quvchi bosqichi: faqat o'zbekcha bo'laklar (oquvchi/bolaklar)")
    ot.add_argument("ish", type=Path)

    oq = sub.add_parser("oquvchi-qolla", help="o'quvchi natijalarini bolaklarga biriktirish, korsatma.md ni yangilash")
    oq.add_argument("ish", type=Path)

    at = sub.add_parser("ab-tayyorla", help="ko'r solishtirish: ikki ish papkasidan juftliklar (docx + hakam uchun json)")
    at.add_argument("ish_a", type=Path)
    at.add_argument("ish_b", type=Path)
    at.add_argument("--chiqish", type=Path, help="standart: ish/ab/<A>-vs-<B>")
    at.add_argument("--soni", type=int, default=30)
    at.add_argument("--urug", type=int, default=7)

    ah = sub.add_parser("ab-hisobla", help="hakam javobini (hakam.json yoki to'ldirilgan docx) kalit bilan hisoblash")
    ah.add_argument("papka", type=Path)
    ah.add_argument("--javob", type=Path, help="standart: <papka>/hakam.json")
    ah.add_argument("--bankga", action="store_true", help="muharrir tanlovlarini (va docx'dagi qo'l tahririni) bankga qo'shish")

    kn = sub.add_parser("kanon-qur", help="kanon: qoidalar/kanon-mualliflar.md dagi adiblar asarlarini ajratish, kanon sanog'i, lug'at va me'yorlar")
    kn.add_argument("--faqat-sanoq", action="store_true", help="korpus/kanon tayyor bo'lsa — faqat sanoq, lug'at va me'yorlarni qayta qurish")

    lq = sub.add_parser("lugat-qur", help="o'zbek nasri lug'ati: birikmalar jadvali + misol gaplar indeksi (bir marta)")
    lq.add_argument("--hujjatlar", type=int, default=1500, help="gaplar indeksi uchun tasodifiy asarlar soni")

    sz = sub.add_parser("soz", help="ibora o'zbek nasrida bormi: sanoq, birikmalar, misol gaplar (agent va muharrir uchun)")
    sz.add_argument("ibora", nargs="+")

    dv = sub.add_parser("darvoza", help="korpus darvozasi: o'zbek nasriga yaqinlashmagan takliflarni bekor qilish")
    dv.add_argument("ish", type=Path)
    dv.add_argument("--qolla", action="store_true", help="o'tmagan takliflarni asl matnga qaytarish (natijalar yangilanadi)")
    dv.add_argument("--qaytar", action="store_true", help="avval --qolla bilan bekor qilingan takliflarni tiklash (rad_taklif → taklif)")

    bq = sub.add_parser("bank-qur", help="muharrir tahrirlaridan namunalar bankini qurish")
    bq.add_argument("--qarorlar", type=Path, help="ish papkasi: undagi qarorlar.json dan bankga namunalar qo'shish")
    bq.add_argument("--docx-papka", type=Path, help="kitob papkasi (Tahrir/1. Tahrirlangan boblar, 2. Yakuniy tahrir)")
    bq.add_argument("--tarjimon-pdf", type=Path, help="tarjimon varianti PDF")
    bq.add_argument("--bosma-pdf", type=Path, help="bosma kitob PDF")
    bq.add_argument("--kitob", default="", help="bank yozuvlaridagi kitob nomi (standart: papka yoki PDF nomi)")
    bq.add_argument("--sinov-boblari", default="", help="bankka kiritilmaydigan sinov boblari, vergul bilan: 001,002")
    bq.add_argument("--ekspertiza", type=Path, help="tahrir_YYYY.docx ekspertiza fayllari papkasi")
    bq.add_argument("--chiqish", type=Path)

    kp = sub.add_parser("korpus", help="ibora korpusda necha marta uchrashini ko'rish")
    kp.add_argument("ibora", nargs="+", help="bir yoki bir nechta ibora; so'z oxiridagi * — qo'shimchali shakllar")
    kp.add_argument("--misol", type=int, default=3)
    kp.add_argument("--ocrsiz", action="store_true", help="OCR bilan o'qilgan sonlarni hisobga olmaslik")
    kp.add_argument("--muallifsiz", default="", help="shu muallif asarlarini chiqarib tashlash (lotin yozuvida)")
    kp.add_argument("--indeks", type=Path)

    arg = p.parse_args()

    if arg.buyruq == "tayyorla":
        from bitikchi.kirish import tayyorla
        ish = arg.ish or (ILDIZ / "ish" / arg.manba.resolve().name)
        from bitikchi.ozbek_korpus import NGRAMM_BAZA
        ishora = not arg.ishorasiz and NGRAMM_BAZA.exists()
        s = tayyorla(arg.manba, ish, arg.uslub, arg.daraja, arg.bolak, arg.qoidalar, arg.namunalar, arg.bank,
                     korpus_ishora=ishora, asliyatsiz=False if arg.asliyat_bilan else None)
        print(f"Tayyor: {ish}")
        print(f"  {s['abzatslar']} abzats, {len(s['bolaklar'])} bo'lak, uslub: {s['uslub']}, daraja: {s['daraja']}, "
              f"glossariy: {len(s['glossariy'])} so'z" + (", asliyatsiz (o'zbek tilida sayqal)" if s.get("asliyatsiz") else ""))
        if ishora:
            print(f"  korpus ishoralari: {s['korpus_ishoralari']}")
    elif arg.buyruq == "api":
        from bitikchi.api_dvigatel import ishga_tushir
        ishga_tushir(arg.ish, arg.effort, arg.parallel, arg.quruq)
    elif arg.buyruq == "hisobot":
        from bitikchi.hisobot import hisobot_yarat
        hisobot_yarat(arg.ish, korpus=not arg.korpussiz, korpus_yoli=arg.indeks)
    elif arg.buyruq == "word":
        from bitikchi.word_hisobot import word_yarat
        word_yarat(arg.ish, arg.chiqish or arg.ish / "solishtirma.docx", arg.nom, arg.kitob_belgilari,
                   not arg.korpussiz, arg.mezon)
    elif arg.buyruq == "vyorstkaga":
        from bitikchi.vyorstka import vyorstkaga
        chiqish = arg.chiqish or arg.toliq.with_name(arg.toliq.stem + "_sayqal" + arg.toliq.suffix)
        natija = vyorstkaga(arg.ish, arg.toliq, chiqish, arg.tartib, arg.qarorlar)
        print(f"Vyorstka: {natija['chiqish']}")
        print(f"  {natija['qatorlar']} qator; {natija['ozgardi']} abzats o'zgardi, {natija['ozgarmadi']} o'zgarmadi, "
              f"{natija['mos_emas']} mos kelmadi (tegilmadi), qaror bilan qoldi: {natija['qaror_bilan_qoldi']}")
        if natija["mos_emas_royxati"]:
            print("  mos kelmagan abzatslar:", natija["mos_emas_royxati"])
    elif arg.buyruq == "birlashtir":
        from bitikchi.yakun import birlashtir
        birlashtir(arg.ish, arg.qarorlar or arg.ish / "qarorlar.json")
    elif arg.buyruq == "korpus-matn":
        from bitikchi import korpus
        natija = korpus.pdf_matnga(arg.pdf, arg.korpus or korpus.STANDART_KORPUS)
        print(f"Matnga o'girildi: {natija['yozildi']} son")
        if natija["skaner"]:
            print("Matni deyarli yo'q (skaner, OCR kerak): " + ", ".join(natija["skaner"]))
    elif arg.buyruq == "korpus-qur":
        from bitikchi import korpus
        malumot = korpus.indeks_qur(arg.korpus or korpus.STANDART_KORPUS, arg.indeks or korpus.STANDART_INDEKS)
        print(f"Indeks tayyor: {malumot['sonlar']} son, {malumot['sahifalar']} sahifa, "
              f"{int(malumot['belgilar']) / 1e6:.0f} mln belgi")
    elif arg.buyruq == "ozbek-korpus-qur":
        from bitikchi import ozbek_korpus
        if not arg.faqat_ngramm:
            print(ozbek_korpus.adabiy_qur(arg.manba or ozbek_korpus.STANDART_MANBA))
        print(ozbek_korpus.ngramm_qur())
        print(ozbek_korpus.meyor_qur())
    elif arg.buyruq == "kanon-qur":
        from bitikchi import kanon
        from bitikchi.lugat import gap_indeks_qur
        from bitikchi.ozbek_korpus import meyor_qur
        if not arg.faqat_sanoq:
            natija = kanon.kanon_qur()
            print(f"Kanon: {natija['hujjat']} asar, {natija['soz'] / 1e6:.1f} mln so'z; muallif haqidagi {natija['haqida_chiqarildi']} kitob chiqarildi")
        print(kanon.kanon_ngramm())
        kanon_sql = f"SELECT id, matn FROM '{kanon.KANON_PAPKA.as_posix()}/*.parquet' WHERE sozlar > 5000"
        print(gap_indeks_qur(hujjatlar=900, har_biridan=60000, manba_sql=kanon_sql))
        print(meyor_qur(manba_sql=kanon_sql))
    elif arg.buyruq == "lugat-qur":
        from bitikchi.lugat import birikma_lugat_qur, gap_indeks_qur
        print(f"birikma_lugat: {birikma_lugat_qur():,} qator")
        print(gap_indeks_qur(hujjatlar=arg.hujjatlar))
    elif arg.buyruq == "soz":
        from bitikchi.lugat import Lugat
        lugat = Lugat()
        for ibora in arg.ibora:
            natija = lugat.soz(ibora)
            if natija["asl"] is not None:
                print(f"«{natija['ibora']}» — kanonda (adiblar) {natija['kanon']} marta, keng oʻzbek nasrida {natija['asl']}, "
                      f"tarjima kitoblarda {natija['tarjima']}")
            else:
                print(f"«{natija['ibora']}» — 3 soʻzdan uzun ibora butun sanalmaydi; soʻzlari (kanon / keng korpus):")
            for soz, (kanon_soni, asl_soni) in natija["sozlar"].items():
                print(f"    {soz} — {kanon_soni} / {asl_soni}")
            for soz, royxat in natija["birikmalar"].items():
                if royxat:
                    print(f"  «{soz}» bilan keladi: " + ", ".join(f"{b} ({s})" for b, s in royxat))
            for gap in natija["gaplar"]:
                print(f"  misol — {gap}")
    elif arg.buyruq == "darvoza":
        from bitikchi.kirish import hammasini_yukla, oqi_json, yoz_json
        from bitikchi.korpus_ishora import Darvoza
        if arg.qaytar:
            sozlamalar = oqi_json(arg.ish / "sozlamalar.json")
            tiklandi = 0
            for nom in sozlamalar["bolaklar"]:
                yozuvlar = oqi_json(arg.ish / "natijalar" / nom, [])
                for yozuv in yozuvlar:
                    if yozuv.get("rad_taklif"):
                        yozuv["taklif"] = yozuv.pop("rad_taklif")
                        yozuv.pop("darvoza", None)
                        tiklandi += 1
                yoz_json(arg.ish / "natijalar" / nom, yozuvlar)
            print(f"  {tiklandi} ta taklif tiklandi.")
        sozlamalar, bandlar, natijalar = hammasini_yukla(arg.ish)
        darvoza = Darvoza(muzlatilgan=[g["tarjima"] for g in sozlamalar.get("glossariy", [])])
        darvoza.oldindan_yukla([b["tarjima"] for b in bandlar] + [n.get("taklif", "") for n in natijalar.values()])
        otmadi = {}
        for band in bandlar:
            natija = natijalar.get(band["id"])
            if not natija:
                continue
            hukm = darvoza.tekshir(band["tarjima"], natija.get("taklif", ""))
            if not hukm["otdi"]:
                otmadi[band["id"]] = hukm
                print(f"  §{band['id']}: {hukm['izoh']}")
        print(f"Darvoza: {len(otmadi)} ta taklif oʻtmadi, {len(natijalar) - len(otmadi)} ta oʻtdi.")
        if arg.qolla and otmadi:
            for nom in sozlamalar["bolaklar"]:
                yozuvlar = oqi_json(arg.ish / "natijalar" / nom, [])
                for yozuv in yozuvlar:
                    if int(yozuv["id"]) in otmadi:
                        band = next(b for b in bandlar if b["id"] == int(yozuv["id"]))
                        yozuv["darvoza"] = otmadi[int(yozuv["id"])]["izoh"]
                        yozuv["rad_taklif"] = natijalar[int(yozuv["id"])].get("taklif", "")
                        yozuv["taklif"] = band["tarjima"]
                        yozuv["ozgarishlar"] = []
                yoz_json(arg.ish / "natijalar" / nom, yozuvlar)
            print(f"  {len(otmadi)} ta taklif asl matnga qaytarildi (rad_taklif maydonida saqlandi).")
    elif arg.buyruq == "oquvchi-tayyorla":
        from bitikchi.oquvchi import oquvchi_tayyorla
        soni = oquvchi_tayyorla(arg.ish)
        print(f"O'quvchi uchun {soni} bo'lak: {arg.ish / 'oquvchi' / 'bolaklar'}")
        print("  Claude Code'da: har bo'lak uchun «oquvchi agenti bilan <ish> NNN bo'lagini o'qi», keyin: oquvchi-qolla")
    elif arg.buyruq == "oquvchi-qolla":
        from bitikchi.oquvchi import oquvchi_qolla
        sanoq = oquvchi_qolla(arg.ish)
        print("O'quvchi belgilari biriktirildi: " + ", ".join(f"{kalit} {qiymat}" for kalit, qiymat in sanoq.items()))
    elif arg.buyruq == "ab-tayyorla":
        from bitikchi.ab import ab_tayyorla
        chiqish = arg.chiqish or (ILDIZ / "ish" / "ab" / f"{arg.ish_a.name}-vs-{arg.ish_b.name}")
        natija = ab_tayyorla(arg.ish_a, arg.ish_b, chiqish, arg.soni, arg.urug)
        print(f"Ko'r solishtirish — {natija['tanlangan']} juftlik ({natija['nomzodlar']} nomzoddan) → {natija['papka']}")
        print("  Muharrir: juftlar.docx oxirgi ustunini to'ldiradi; agent-hakam: hakam-korsatma.md → hakam.json")
    elif arg.buyruq == "ab-hisobla":
        from bitikchi.ab import ab_hisobla
        natija = ab_hisobla(arg.papka, arg.javob)
        print(f"A = {natija['ish_a']}")
        print(f"B = {natija['ish_b']}")
        print(f"  A yutdi {natija['a_yutdi']}, B yutdi {natija['b_yutdi']}, teng {natija['teng']}, javobsiz {natija['javobsiz']}")
        if arg.bankga:
            from bitikchi.ab import bankga
            print(f"  Bankga {bankga(arg.papka, arg.javob)} ta namuna qo'shildi (muharrir tanlovlaridan).")
    elif arg.buyruq == "bank-qur" and arg.qarorlar:
        from bitikchi import bank
        from bitikchi.kirish import hammasini_yukla, oqi_json
        sozlamalar, bandlar, natijalar = hammasini_yukla(arg.qarorlar)
        qarorlar = {int(kalit): qiymat for kalit, qiymat in (oqi_json(arg.qarorlar / "qarorlar.json", {}) or {}).items()}
        qoshildi = bank.bankga_qosh(bank.qarorlardan(arg.qarorlar, qarorlar, sozlamalar, bandlar, natijalar),
                                    arg.chiqish or bank.STANDART_BANK)
        print(f"Bankga {qoshildi} ta yangi namuna qo'shildi (muharrir qarorlaridan).")
    elif arg.buyruq == "bank-qur":
        from bitikchi import bank
        natija = bank.bank_qur(arg.chiqish or bank.STANDART_BANK, docx_papka=arg.docx_papka,
                               tarjimon_pdf=arg.tarjimon_pdf, bosma_pdf=arg.bosma_pdf, kitob=arg.kitob,
                               sinov_boblari=tuple(b.strip() for b in arg.sinov_boblari.split(",") if b.strip()),
                               ekspertiza_papka=arg.ekspertiza)
        for (manba, turi, qabul), soni in sorted(natija.items()):
            print(f"  {manba} · {turi} · {'qabul' if qabul else 'rad'}: {soni}")
    elif arg.buyruq == "korpus":
        from bitikchi import korpus
        manba = korpus.Korpus(arg.indeks or korpus.STANDART_INDEKS)
        for ibora in arg.ibora:
            natija = manba.sana(ibora, arg.misol, arg.ocrsiz, arg.muallifsiz)
            print(f"«{natija.ibora}»: {natija.uchrash} marta, {natija.sahifalar} sahifada, {natija.sonlar} sonda")
            for misol in natija.misollar:
                belgi = " [OCR]" if misol["ocr"] else ""
                print(f"    {misol['son']}, {misol['sahifa']}-b.{belgi} ({misol['muallif'] or '—'}): …{misol['matn']}…")


if __name__ == "__main__":
    main()
