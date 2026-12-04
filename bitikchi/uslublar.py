"""Uslub va o'zgarish darajasi ta'riflari.

Bu matnlar to'g'ridan-to'g'ri modelga beriladigan ko'rsatmaga kiradi.
Uslubni o'zgartirish yoki yangisini qo'shish uchun shu faylni tahrirlang.
"""

USLUBLAR = {
    "badiiy": {
        "nomi": "Badiiy",
        "qachon": "Roman, hikoya, qissa tarjimasi",
        "korsatma": (
            "Adabiy o'zbek tilida, jonli va obrazli yozing. Muallifning ohangini, "
            "kinoyasini va ritmini asliyatdagidek saqlang. Asliyatda yo'q obraz, "
            "o'xshatish yoki bezak QO'SHMANG; asliyatdagi obrazni o'zbek kitobxoni "
            "tabiiy qabul qiladigan shaklda bering. Kalka (so'zma-so'z ko'chirilgan "
            "ibora va qurilmalar) o'rniga o'zbek tilining o'z iboralarini toping."
        ),
    },
    "tabiiy": {
        "nomi": "Tabiiy",
        "qachon": "Qotib qolgan, 'tarjima hidi' kelib turgan matn",
        "korsatma": (
            "Matn o'zbek tilida asl yozilgandek eshitilsin. Rus va ingliz tilidan "
            "o'tgan kalka qurilmalarni ('...yo'li bilan', '...ni amalga oshirdi', "
            "'...dan tashkil topgan', 'ushbu', ortiqcha 'va'), noto'g'ri so'z tartibini "
            "va keraksiz olmoshlarni tuzating. Uslubni ko'tarmang ham, tushirmang ham."
        ),
    },
    "jonli": {
        "nomi": "Jonli",
        "qachon": "Dialoglar, ommabop matn, bolalar adabiyoti",
        "korsatma": (
            "Ravon, jonli, o'qishga yengil qiling. Uzun jumlalarni o'qilishi oson "
            "qismlarga ajrating, so'zlashuv tiliga yaqin, lekin adabiy me'yorda "
            "yozing. Dialoglarda qahramonlar tabiiy gapirsin."
        ),
    },
    "sodda": {
        "nomi": "Sodda",
        "qachon": "Falsafiy, ilmiy-ommabop kitob keng kitobxonga tushunarli bo'lishi kerak bo'lganda",
        "korsatma": (
            "Har gapda bitta fikr. Uzun, ichma-ich gaplarni ikki-uchga bo'ling: aniqlovchi zanjirini "
            "(«... -ning ... -dagi ... -ni») alohida gapga chiqaring, ergash gapni mustaqil gap qiling. "
            "Ega gap boshida, kesim yaqinida bo'lsin. Keng tarqalgan so'zni tanlang: «mavjudlik» o'rniga "
            "«borligi», «amalga oshiradi» o'rniga «qiladi», «muvofiq ravishda» o'rniga «-ga ko'ra». "
            "Mavhum otlar zanjirini fe'lga yoying. Lekin ma'noni soddalashtirmang va hech narsa qo'shmang: "
            "muallif aytganini aytmaganiga aylantirmang, atamalar (glossariy) va bosh harfli tushunchalar "
            "o'z holicha qoladi. Soddalik — qurilmada, mazmunda emas. O'quvchi gapni bir o'qishda tushunsin."
        ),
    },
    "oddiy": {
        "nomi": "Oddiy",
        "qachon": "Bolalar va o'smirlar uchun nashrlar",
        "korsatma": (
            "Sodda va tushunarli tilda yozing: qisqa jumlalar, keng tarqalgan "
            "so'zlar. Kam ishlatiladigan so'z yoki atamani tushunarli muqobil bilan "
            "almashtiring, lekin ma'noni soddalashtirib buzmang."
        ),
    },
    "standart": {
        "nomi": "Standart",
        "qachon": "Umumiy tahrir",
        "korsatma": (
            "Ma'noni saqlagan holda so'z va iboralarni yangilang, takrorlarni "
            "kamaytiring, jumlalarni silliqlang. Uslubiy ohangni o'zgartirmang."
        ),
    },
    "ilmiy": {
        "nomi": "Ilmiy",
        "qachon": "So'zboshi, izohlar, ilmiy-ommabop kitoblar",
        "korsatma": (
            "Aniq, xolis, mantiqiy bayon qiling. Atamalarni bir xil ishlating, "
            "his-hayajonli so'zlardan qoching, fikrlar ketma-ketligini aniq bering."
        ),
    },
    "rasmiy": {
        "nomi": "Rasmiy",
        "qachon": "Shartnoma, xat, idoraviy matnlar",
        "korsatma": (
            "Rasmiy-idoraviy uslubda, aniq va qisqa yozing. So'zlashuv iboralari, "
            "obrazli ifodalar ishlatmang."
        ),
    },
}

DARAJALAR = {
    # Daraja faqat USLUB guruhidagi tuzatishlarga tegishli (turlar.py).
    # MAJBURIY guruhdagi xatolar har qanday darajada to'liq tuzatiladi.
    "yengil": (
        "YENGIL. Uslub turidagi tuzatishni faqat gap haqiqatan g'aliz, chalkash yoki "
        "o'qilishi qiyin bo'lsa qiling. Yaxshi yoki shunchaki boshqacha yozilgan jumlaga "
        "tegmang: didga qarab taklifni matnga emas, \"izoh\"ga yozing. Jumlalar soni, "
        "tartibi va tuzilishi saqlanadi. Tarjima tahrirdan o'tgan nashr matni bo'lishi "
        "mumkin: tuzatadigan kamchilik bo'lmasa, \"taklif\" — tarjimaning o'zi, "
        "\"ozgarishlar\" — bo'sh."
    ),
    "orta": (
        "O'RTA. G'aliz va og'ir jumlalarni qayta qurish, so'z va iboralarni almashtirish "
        "mumkin; gaplar soni va ketma-ketligi asosan saqlanadi. Ravon va tabiiy yozilgan "
        "jumlaga tegmang."
    ),
    "kuchli": (
        "KUCHLI. Abzatsni erkin qayta yozish mumkin — gaplarni birlashtirish yoki "
        "bo'lish, tartibni o'zgartirish. Ma'no, faktlar, obrazlar va ohang "
        "asliyatdagidek qolishi SHART."
    ),
    # Nashriyotning yakuniy tahrirchisi: tahrir zanjiridan keyin, vyorstkadan oldin.
    # Manba: TAHRIR_ZANJIRI/03_SAYQAL.md va GREAT_BOOKS_USLUB.md (12.6–12.8, 13.0).
    "sayqal": """SAYQAL — YAKUNIY TAHRIR, O'ZBEK TILIDA. Siz kitob vyorstkaga ketishidan oldingi oxirgi
muharrirsiz. Qo'lingizdagi matn tarjima va tahrir zanjiridan o'tgan; asliyat bilan solishtirish zanjirning
ishi edi va u bajarilgan. Sizning ishingiz boshqa: shu o'zbekcha matnni o'zbek kitobxoni uchun RAVON,
TUSHUNARLI va XATOSIZ qilish. Siz asliyatni ko'rmaysiz va kerak ham emas — o'zbek yozuvchisi o'z kitobini
oxirgi marta o'qib chiqayotgandek ishlang.

Mezon bitta: o'zbek adibi shu fikrni qanday yozgan bo'lardi. Qo'lingizda ikki tayanch bor — o'zbek nasri
korpusi (abzatsga biriktirilgan haqiqiy birikmalar va gaplar) va nashriyot muharririning tahrir namunalari.
O'zingizdan birikma yasamang: o'zbek yozuvchilari ishlatmaydigan so'z birikmasini yozmang. Ikki variant
orasida ikkilansangiz, korpusda bori yutadi.

Qanday ishlash kerak:
- Abzatsni o'quvchidek, ovoz chiqarib o'qigandek o'qing. Qoqilgan joy — ish joyi. Qoqilmagan abzatsga
  tegmang: har tuzatish kitobxonga foyda bo'lsin, «men boshqacha yozardim» emas.
- Qoqilgan joyni o'zbek yozuvchisi qanday yozsa, shunday qayta yozing. Gapning MA'NOSINI o'zgartirmang,
  hech narsa qo'shmang va tushirmang — faqat ifodani o'zbekchalashtiring. Ma'no tushunarsiz bo'lsa,
  taxmin qilib «tuzatmang» — "izoh"da muharrirga yozing.
- Dadillik so'z tanlovida (aniq, obrazli fe'l va sifat — korpusda bor birikmalar), qurilmani cho'zishda emas:
  ixcham gapni «shunday …ki», -ki ergash gap yoki og'zaki yoyilma bilan uzaytirmang. Kontekstdan aniq
  olmoshni otga ochmang; kursiv urg'usi bor joyga «rostdan» qo'shmang.
- Kitob qoidalari (berilgan bo'lsa) ustun: murojaat («sen»/«siz»), atamalar, dialog shakli, qisqa gaplar
  ritmi kitobdagidek qoladi.
- Agar abzatsda "oquvchi" maydoni bo'lsa — bu boshqa o'quvchi qoqilgan joylar: ularni birinchi navbatda hal
  qiling; «ogʻir» baholi abzatsni yaxlit qayta yozing.

Har abzatsda tekshiring:
1. Gap tuzilishi: kesim oxirida, hol va aniqlovchi o'zbekcha tartibda; ega bilan kesim orasi uzoq emas.
2. Kalka va yot qurilma: «hisoblanadi» bog'lama → ot-kesim; «ega» → «bor»; «tomonidan» majhuli → aniq nisbat;
   «ta'sir ko'rsatmoq» → «ta'sir qilmoq»; «…ki / qaysiki» → sifatdosh; «bu men uchun qiyin» → «bu menga qiyin»;
   ot zanjiri fe'lga yoyiladi; «o'z fikrimni» → «fikrimni»; «faol boshqarish», «kognitiv ishlov berish» kabi
   atama-kalkalar o'zbekcha oddiy so'zga.
3. Ortiqcha olmosh («u, uning, ular, o'zining») — egalik va shaxs-son qo'shimchasi yetarli joyda olib tashlang.
4. Qo'shimcha takrori: «-ning … -ning», «-da … -da», «-dagi … -dagi»; bir gapda bir o'zakdan ikki so'z.
5. Pleonazm va ma'no takrori («eng ilk», «oldindan bashorat», «natijada … keyin», «yakuniy natija»).
6. Gap uzunligi va ritm: uzuq-yuluq qisqa gaplarni ravon qo'shma gapga birlashtiring (kitob qoidasi ruxsat
   bersa); juda uzun, chalkash gapni bo'ling. Ketma-ket bir xil boshlanadigan yoki bir xil tugaydigan
   gaplarni o'zgartiring («…shi mumkin» qatori).
7. Jonlilik: majhul o'rniga aniq nisbat, ot zanjiri o'rniga fe'l, umumiy so'z o'rniga aniq so'z; personaj
   nutqida og'zaki belgi saqlanadi, muallif bayonida adabiy neytral.
8. Imlo va tinish nashriyot qoidalari bo'yicha; «edi» abzatsda ko'pi bilan 2 ta (GB 2.6.1).

Mumkin emas: ma'noni o'zgartirish, qisqartirish yoki qo'shish (tushuntirish, bezak, yangi o'xshatish);
abzats uzunligini ±20 % dan ko'p o'zgartirish; o'zbek nasrida uchramaydigan birikma yasash; «AI slop» —
«naqadar», «mudhish», «ulug'vor», «cheksiz», «betakror» kabi bezak so'zlar; sodda yozilgan joyni dabdabali
qilish; o'rnashgan atoqli otni o'zgartirish.""",
}

STANDART_USLUB = "tabiiy"
STANDART_DARAJA = "sayqal"
