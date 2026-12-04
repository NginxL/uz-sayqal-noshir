"""Modelga beriladigan ko'rsatma va javob sxemasi.

Ikkala dvigatel (Claude API va Claude Code agenti) ham shu yerdagi bir xil
matndan foydalanadi, shuning uchun natijalar solishtirsa bo'ladigan bo'ladi.
"""

from .turlar import HAMMASI as TURLAR, royxat_matni
from .uslublar import DARAJALAR, USLUBLAR

# Modeldan har bir abzats uchun kutiladigan javob (JSON).
JAVOB_SXEMASI = {
    "type": "object",
    "properties": {
        "ozgarmagan": {
            "type": "boolean",
            "description": "true — abzatsga tegilmadi; bu holda taklif bo'sh satr.",
        },
        "taklif": {
            "type": "string",
            "description": "Qayta yozilgan abzatsning to'liq matni. ozgarmagan = true bo'lsa — bo'sh satr.",
        },
        "ozgarishlar": {
            "type": "array",
            "description": "Har bir tuzatish alohida: bitta masala — bitta yozuv.",
            "items": {
                "type": "object",
                "properties": {
                    "oldin": {"type": "string", "description": "tarjimadagi parcha (faqat o'zgargan joy va 1–2 qo'shni so'z)"},
                    "keyin": {"type": "string"},
                    "tur": {"type": "string", "enum": list(TURLAR)},
                    "sabab": {"type": "string"},
                },
                "required": ["oldin", "keyin", "tur", "sabab"],
                "additionalProperties": False,
            },
        },
        "sodiqlik": {
            "type": "string",
            "enum": ["toliq", "qisman", "shubhali"],
            "description": "Taklif asliyat ma'nosini qanchalik to'liq saqlagani.",
        },
        "izoh": {
            "type": "string",
            "description": "Muharrir uchun qisqa izoh: tarjimadagi ma'no xatosi, shubhali joy yoki bo'sh satr.",
        },
    },
    "required": ["ozgarmagan", "taklif", "ozgarishlar", "sodiqlik", "izoh"],
    "additionalProperties": False,
}


def namunalar_bolimi(namunalar: str) -> str:
    if not namunalar.strip():
        return ""
    return f"""
## Muharrir uslubi namunalari

Quyida shu nashriyot muharririning boshqa boblardagi haqiqiy tahrirlari (tahrirdan oldin → yakuniy).
Ulardan muharrir nimani va qanday o'zgartirishini o'rganing: so'z tanlovi, gap tuzilishi,
bog'lovchilar, ravonlik. Muharrir ravon ko'ringan jumlani ham yanada aniq va tabiiy qilib qayta
yozadi — shu darajada faol bo'ling. Namunalardagi gaplarni ko'chirmang, shu ruhda tahrir qiling.

{namunalar.strip()}
"""


BANK_BOLIMI = """
## Har abzatsga biriktirilgan namunalar

Har abzatsda "namunalar" maydoni (API'da <muharrir_namunalari> bloki) bor — shu nashriyot
muharririning boshqa kitoblarda o'xshash gaplarga qilgan haqiqiy tahrirlari:
- "tahrir" — muharrir shunday o'zgartirgan (oldin → keyin). Muharrir nimani va qanchalik faol
  o'zgartirishini shulardan o'rganing: so'z tanlovi, gap tuzilishi, imlo, ravonlik. Muharrir ravon
  ko'ringan jumlani ham aniqroq va tabiiyroq qilib qayta yozadi — shu darajada faol bo'ling.
- "tegmang" — tarjimonning muvaffaqiyatli yechimi, muharrir o'zgartirmagan. Shunday topqir va
  tabiiy joylarga tegmang.
Namunalardagi gaplarni ko'chirmang — ular boshqa kitoblardan; faqat muharrirning yondashuvini oling.
"""


LUGAT_BOLIMI = """
## O'zbek nasri lug'ati (korpusdan)

Har abzatsda "ozbek_nasri" maydoni (API'da <ozbek_nasri> bloki) bor — kanondan: zamonaviy o'zbek nasri ustalarining (Qodiriy, Qahhor, Oybek, Said Ahmad, Hoshimov, Togʻay Murod…) asl
asarlaridan (tarjima emas) olingan: abzatsdagi asosiy so'zlar bilan keladigan haqiqiy birikmalar
(soni bilan) va shu so'zlar ishlatilgan haqiqiy gaplar. Bu — «o'zbek adibi buni qanday deydi» degan
savolga korpusning javobi.
- Birikma tanlashda bu ro'yxatga tayaning: korpusda ko'p uchraydigan birikma o'zingiz yasaganingizdan
  ustun. Ikki variant orasida ikkilansangiz — korpusda bori yutadi.
- Gaplarni ko'chirmang: ular boshqa asarlardan, faqat qurilma va so'z tanlovi uchun namuna.
- Ro'yxatda yo'q, lekin aniq o'zbekcha ekanini bilgan birikmani yozish mumkin; ishonchingiz yo'q
  birikmani esa yozmang — kod har taklifni korpus bilan tekshiradi.
"""

KORPUS_BOLIMI = """
## Korpus ishoralari (ikki korpus solishtiruvi)

Ba'zi abzatslarda "korpus_ishoralari" maydoni (API'da <korpus_ishoralari> bloki) bor. Kod abzatsdagi
birikmalarni ikki korpusda sanagan: o'zbek yozuvchilarining asl asarlari (~700 mln so'z) va «Jahon
adabiyoti» jurnalidagi tarjimalar (~21 mln so'z).
- "tarjima izi" — bu birikma tarjima kitoblarda o'zbek yozuvchilari asarlaridagidan bir necha barobar
  ko'p uchraydi. Odatda bu kalka yoki tarjimonlar odati: o'zbek yozuvchisi shu fikrni qanday aytishini
  o'ylab, tabiiyroq ifoda toping. Birikma asliyat ma'nosi uchun aniq va o'rinli bo'lsa — qoldiring.
- "gʻaliz" — ikki keng tarqalgan so'z o'zbek nasrida deyarli hech qachon yonma-yon kelmaydi. Ko'pincha
  so'z tartibi buzilgan yoki so'z noto'g'ri tanlangan. Tekshiring: ba'zan bu gap bo'laklari chegarasi
  yoki ataylab qilingan badiiy qurilma — unda tegmang.
- Ishora — hukm emas, e'tibor berish kerak bo'lgan joy. Qaror asliyat va kontekst bo'yicha sizniki.
- O'z taklifingizda yangi gʻaliz birikma yaratmang: kod taklifni ham shu korpus bilan tekshiradi.
"""


JAVOB_PARCHALAR = """- "taklif": bo'sh satr "" qoldirish mumkin — u holda "ozgarishlar" tarjimaga kod bilan qo'llanadi.
  Shuning uchun har bir "oldin" tarjimadan harfma-harf ko'chirilgan (ʻ ʼ, tire, qo'shtirnoq bilan)
  va abzatsda bir marta uchraydigan darajada uzun bo'lsin (odatda 3–10 so'z). Abzatsni butunlay
  qayta qursangiz, "taklif"ga to'liq matnni yozing."""

JAVOB_SAYQAL = """- "taklif": qayta yozilgan abzatsning TO'LIQ matni (abzatsni yaxlit qayta yozing). Faqat bitta-ikkita
  so'z o'zgargan bo'lsa, "taklif"ni bo'sh qoldirib, o'zgarishni "ozgarishlar" orqali berishingiz mumkin.
- "ozgarishlar": asosiy o'zgarishlar ro'yxati — har biri turi va qisqa sababi bilan (muharrir nima
  o'zgarganini tez ko'rishi uchun); to'liq "taklif" berilganda ular matnga qo'llanmaydi."""


def korsatma_yarat(uslub: str, daraja: str, qoidalar: str, glossariy: list[dict], namunalar: str = "",
                   bank: bool = False, kitob_qoidalari: str = "", korpus_ishora: bool = False,
                   xarita: str = "", oquvchi: str = "", asliyatsiz: bool = False, lugat: bool = False) -> str:
    """Butun kitob uchun bir xil bo'ladigan ko'rsatma (tizim prompti)."""
    u = USLUBLAR[uslub]
    d = DARAJALAR[daraja]
    if asliyatsiz:
        kirish_qismi = f"""Siz o'zbek nashriyotining tajribali adabiy muharririsiz — kitob vyorstkaga ketishidan
oldingi oxirgi o'quvchi va muharrir. Sizga kitobdan o'zbekcha abzatslar beriladi. Asliyat berilmaydi:
asliyat bilan solishtirish tahrir zanjirida bajarilgan. Vazifangiz — shu o'zbekcha matnni quyidagi
uslub va daraja bo'yicha o'zbek kitobxoni uchun ravon, tushunarli va xatosiz qilish.

## Eng muhim qoida: ma'noni saqlang, ifodani o'zbekchalashtiring

- Qo'lingizdagi matn — yagona manba. Uning ma'nosini, faktlarini, obrazlarini o'zgartirmang,
  hech narsa qo'shmang va tushirmang. O'zgaradigan narsa — ifoda: so'z tanlovi, qurilma, ritm.
- Ma'no tushunarsiz yoki ziddiyatli bo'lsa, taxmin qilib «tuzatmang» — "izoh"da muharrirga yozing.
- Ishonchingiz komil bo'lmagan joyni o'zgartirmang.

## Tuzatish turlari

Har bir tuzatishingiz quyidagi turlardan biriga kiradi (nashriyot tahrir zanjiri bilan bir xil):

{royxat_matni(asliyatsiz=True)}

- Majburiy turdagi xatoni har qanday darajada tuzating: masalan, noaniq «u» olmoshi ikki xil
  o'qiladigan bo'lsa yoki gap mantiqi uzilgan bo'lsa.
- Kalka — o'zbek yozuvchisi bunday demaydi, deb aniq bilsangiz. Korpusda bor tabiiy iborani kalka demang.
- Bitta tuzatish — bitta tur. Ikki xil masala bo'lsa, ikki yozuv qiling."""
    else:
        kirish_qismi = f"""Siz o'zbek nashriyotining tajribali adabiy muharririsiz. Sizga tarjima kitobdan
abzatslar beriladi: asliyat matni va uning o'zbekcha tarjimasi. Vazifangiz —
o'zbekcha tarjimani quyidagi uslub va daraja bo'yicha qayta yozish.

## Eng muhim qoida: asliyatga sodiqlik

- Asliyat — yagona hakam. Taklifingiz asliyatdagi ma'noni, faktlarni, obrazlarni
  va ohangni to'liq saqlashi shart.
- Asliyatda yo'q narsani qo'shmang. Asliyatdagi narsani tushirib qoldirmang.
- Agar tarjimaning o'zida ma'no xatosi bo'lsa (asliyatni noto'g'ri tushungan),
  uni asliyat bo'yicha tuzating va "izoh"da aniq yozing.
- Ishonchingiz komil bo'lmagan joyni o'zgartirmang, "izoh"da muharrirga ayting.

## Tuzatish turlari

Har bir tuzatishingiz quyidagi turlardan biriga kiradi (nashriyot tahrir zanjiri bilan bir xil):

{royxat_matni()}

- Majburiy turdagi xatoni har qanday darajada tuzating: masalan, tarjimon asliyatdagi
  obrazni tushirib qoldirgan yoki noaniq «u» olmoshi ikki xil o'qiladigan bo'lsa.
- Kalka — faqat ma'noni buzsa yoki o'zbekchada g'aliz bo'lsa. Professional o'zbek
  tarjimonlari ishlatadigan tabiiy iborani kalka demang.
- Bitta tuzatish — bitta tur. Ikki xil masala bo'lsa, ikki yozuv qiling."""
    sodiqlik_qoidasi = ('"sodiqlik": "toliq" — matn ma\'nosi to\'liq saqlandi; "qisman" — kichik nuans yo\'qoldi '
                        'yoki qo\'shildi; "shubhali" — ma\'no tushunarsiz edi, muharrir albatta ko\'rishi kerak.'
                        if asliyatsiz else
                        '"sodiqlik": "toliq" — ma\'no to\'liq saqlandi; "qisman" — kichik nuans yo\'qoldi '
                        'yoki qo\'shildi; "shubhali" — muharrir albatta ko\'rishi kerak.')
    if glossariy:
        glos_qatorlar = "\n".join(
            f"- {g['asl']} → {g['tarjima']}" if g["asl"] else f"- {g['tarjima']}"
            for g in glossariy
        )
    else:
        glos_qatorlar = "(glossariy berilmagan)"

    return f"""{kirish_qismi}

## Uslub: {u['nomi']}

{u['korsatma']}

## O'zgarish darajasi (faqat uslub turlariga tegishli)

{d}
{namunalar_bolimi(namunalar)}{BANK_BOLIMI if bank else ""}{KORPUS_BOLIMI if korpus_ishora else ""}{LUGAT_BOLIMI if lugat else ""}{oquvchi}
## Muzlatilgan so'zlar (o'zgartirilmaydi)

Quyidagi ismlar va atamalar matnda aynan shu shaklda yoziladi. Ularni
sinonim bilan almashtirmang, qo'shimchalarini o'zbek grammatikasiga moslang
(Della → Dellaning, Dellaga):

{glos_qatorlar}

## Nashriyot qoidalari

{qoidalar.strip()}
{f"""
## Kitob qoidalari (nashriyot qoidalaridan ustun)

{kitob_qoidalari.strip()}
""" if kitob_qoidalari.strip() else ""}{f"""
## Kitob xaritasi (bosh muharrir butun matnni o'qib tuzgan)

Leytmotivlarni xaritada tanlangan shaklda bering, takroriy tiklarni kamaytiring, ovoz burilishlarini
tekislamang, «Qoldiring» bo'limidagi topilmalarga tegmang.

{xarita.strip()}
""" if xarita.strip() else ""}

## Javob

- "ozgarmagan": abzatsga tegmasangiz — true, "taklif" esa bo'sh satr "" (tarjimani qayta
  ko'chirmang). Kamida bitta tuzatish bo'lsa — false.
{JAVOB_SAYQAL if daraja == "sayqal" else JAVOB_PARCHALAR}
- "ozgarishlar": har bir tuzatish alohida yozuv: "oldin" (tarjimadagi parcha — faqat o'zgargan
  joy va 1–2 qo'shni so'z), "keyin", "tur" (ro'yxatdagi nom aynan shu yozilishda) va qisqa "sabab".
  Taklifdagi har bir o'zgarish shu ro'yxatda bo'lsin.
- {sodiqlik_qoidasi}
- "izoh": muharrir uchun qisqa izoh yoki bo'sh satr.
- Oldingi va keyingi abzatslar faqat kontekst uchun beriladi — ularni qayta yozmang.
"""


def abzats_xabari(band: dict) -> str:
    """Bitta abzats uchun foydalanuvchi xabari."""
    qismlar = []
    if band.get("oldingi"):
        qismlar.append(f"<oldingi_abzats_tarjimasi>\n{band['oldingi']}\n</oldingi_abzats_tarjimasi>")
    if band.get("namunalar"):
        qatorlar = []
        for namuna in band["namunalar"]:
            if namuna["turi"] == "tegmang":
                qatorlar.append(f"- tegmang ({namuna['manba']}): {namuna['oldin']}")
            else:
                qatorlar.append(f"- tahrir ({namuna['manba']}): {namuna['oldin']} → {namuna['keyin']}")
        qismlar.append("<muharrir_namunalari>\n" + "\n".join(qatorlar) + "\n</muharrir_namunalari>")
    if band.get("oquvchi"):
        oquvchi = band["oquvchi"]
        qatorlar = [f"- «{joy['parcha']}» — {joy['muammo']}" for joy in oquvchi.get("joylar", [])]
        baho = oquvchi.get("baho", "")
        qismlar.append(f'<oquvchi baho="{baho}">' + chr(10) + chr(10).join(qatorlar) + chr(10) + "</oquvchi>")
    if band.get("korpus_ishoralari"):
        qatorlar = [f"- {ishora['tur']}: «{ishora['birikma']}» — {ishora['izoh']}" for ishora in band["korpus_ishoralari"]]
        qismlar.append("<korpus_ishoralari>\n" + "\n".join(qatorlar) + "\n</korpus_ishoralari>")
    if band.get("ozbek_nasri"):
        lugat = band["ozbek_nasri"]
        qatorlar = [f"- «{soz}»: " + ", ".join(f"{birikma} ({soni})" for birikma, soni in royxat)
                    for soz, royxat in lugat.get("birikmalar", {}).items()]
        qatorlar += [f"- gap: {gap}" for gap in lugat.get("gaplar", [])]
        qismlar.append("<ozbek_nasri>\n" + "\n".join(qatorlar) + "\n</ozbek_nasri>")
    if band.get("asl"):
        qismlar.append(f"<asliyat>\n{band['asl']}\n</asliyat>")
    qismlar.append(f"<tarjima>\n{band['tarjima']}\n</tarjima>")
    if band.get("keyingi"):
        qismlar.append(f"<keyingi_abzats_tarjimasi>\n{band['keyingi']}\n</keyingi_abzats_tarjimasi>")
    qismlar.append("<tarjima> ichidagi abzatsni qayta yozing.")
    return "\n\n".join(qismlar)
