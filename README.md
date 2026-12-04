# Bitikchi — nashriyotning yakuniy tahrirchisi

> Open-source final-pass editor for Uzbek literary translations: Claude rewrites each paragraph,
> Uzbek prose corpora gate every suggestion, and the editor accepts or rejects changes in an HTML/Word report.

**O'rni:** tahrir zanjiridan keyin, vyorstkaga ketishdan oldin. **Vazifasi:** zanjirdan chiqqan oxirgi o'zbekcha matnni o'zbek kitobxoni uchun ravon, tushunarli va xatosiz qilish (standart daraja — `sayqal`). **Rakurs (2026-11-26):** sayqal **o'zbek tilida, asliyatsiz** qilinadi — asliyat bilan solishtirish — tahrir zanjirining ishi, u bajarib bo'lingan; Bitikchi matnga o'zbek adibi o'z kitobini oxirgi marta o'qib chiqayotgandek qaraydi. Mezon — **o'zbek yozuvchilarining asl asarlari korpusi** (tarjimalar emas): o'zbek adibi shu fikrni qanday yozgan bo'lardi.

Har abzatsga uch tayanch beriladi: korpusdan haqiqiy birikmalar va gaplar (o'zbek nasri lug'ati), nashriyot muharririning tahrir namunalari (bank) va ko'r o'quvchi qoqilgan joylar. Har taklif korpus darvozasidan o'tadi: o'zbek nasriga yaqinlashmagan taklif bekor qilinadi. Qolganini muharrir hisobotda ko'rib chiqib, qabul qiladi, tahrirlaydi yoki rad etadi; qarorlar bankka qaytadi.

Yengil / o'rta / kuchli darajalar (xom tarjima uchun) avvalgidek asliyat bilan ishlaydi.

## Ish tartibi

```
1. tayyorla        asliyat.txt + tarjima.txt (+ glossariy.txt, kitob-qoidalari.md) → ish/<kitob>/
2. kitob xaritasi  Claude Code'da: "xaritachi agenti bilan manba/<kitob> ni o'qib ish/<kitob> ga xarita yoz"
                   → ish/<kitob>/xarita.md (ovoz, leytmotivlar, tiklar, tuzilma) + xarita.json
3. ko'r o'quvchi   python bitikchi.py oquvchi-tayyorla ish/<kitob>
                   Claude Code'da (har bo'lak): "oquvchi agenti bilan ish/<kitob> NNN bo'lagini o'qi"
                   python bitikchi.py oquvchi-qolla ish/<kitob>      → bolaklarga "oquvchi" belgilari
4. qayta yozish    A) python bitikchi.py api ish/<kitob>             (Claude API, kalit kerak)
                   B) Claude Code'da (har bo'lak): "bitikchi agenti bilan ish/<kitob> NNN bo'lagini qayta yoz"
5. hisobot         python bitikchi.py hisobot ish/<kitob>  → hisobot.html   (yoki word)
6. muharrir        hisobot.html da Qabul / Tahrir / Rad → «Qarorlarni saqlash» → qarorlar.json
7. birlashtir      python bitikchi.py birlashtir ish/<kitob> qarorlar.json
                   → yakuniy-tarjima.txt, jurnal/<kitob>.jsonl; qarorlar namunalar bankiga qaytadi
8. vyorstkaga      python bitikchi.py vyorstkaga ish/<kitob> <Kitob_toliq.txt> [--qarorlar qarorlar.json]
                   → <Kitob_toliq>_sayqal.txt: takliflar tegli vyorstka matniga qaytariladi (teglar, {{izohlar}},
                   ‘ ’ belgilari, qator oxiri saqlanadi; asl fayl o'zgarmaydi). --qarorlar bilan faqat qabul/tahrir.
```

2–3-bosqichlar sayqal uchun (ixtiyoriy, lekin tavsiya etiladi); yengil darajada 1 → 4 → 5 yetarli.

### Nega koʻr oʻquvchi va kitob xaritasi

Sinovlar ko'rsatdi: asliyatni har gap yonida ko'rib turgan muharrir uning qurilishini saqlab qoladi va mayda tuzatish bilan cheklanadi (267 abzatsdan 150 tasi o'zgargan, shundan 91 tasida ≤3 so'z). Shuning uchun:

- **Ko'r o'quvchi** (`oquvchi` agenti, [bitikchi/oquvchi.py](bitikchi/oquvchi.py)) matnni asliyatsiz, kitobxon sifatida o'qib, qoqilgan joylarni belgilaydi («parcha» — «muammo», baho ravon / qoqildim / ogʻir). Muharrir shu joylarni asliyatga qarab qayta yozadi; «ogʻir» abzats yaxlit qayta yoziladi.
- **Kitob xaritasi** (`xaritachi` agenti, [bitikchi/xarita.py](bitikchi/xarita.py)) butun matnni bir marta o'qib chiqib, abzats-abzats ishlaydigan muharrir ko'rmaydigan narsalarni yozadi: leytmotivlar va ularning tanlangan shakli («creep» → «emakla», «oʻrmala» emas), takroriy tiklar («Uning aytishicha» ×10), hikoyachi ovozining burilishlari, yozuvlar tuzilmasi, xavfli abzatslar. Xarita korsatma.md ga kiradi; kod sayqaldan keyin leytmotiv shakllarini sanab, chetga chiqqan joyni hisobotda ko'rsatadi.

### Koʻr solishtirish (A/B)

Avtomatik ko'rsatkichlar nuqsonning yo'qligini o'lchaydi; matn «ravon va jonli» ekanini faqat o'quvchi ayta oladi.

```powershell
.venv\Scripts\python bitikchi.py ab-tayyorla ish\kitob-a ish\kitob-b   # 30 juftlik, tomonlari aralash
.venv\Scripts\python bitikchi.py ab-hisobla ish\ab\kitob-a-vs-kitob-b   # hakam.json yoki to'ldirilgan docx
```

Hakam — muharrir (`juftlar.docx`, oxirgi ustunga 1 / 2 / =) yoki alohida agent (`hakam-korsatma.md` → `hakam.json`); qaysi variant qaysi ishdan — faqat `kalit.json` da. Kod: [bitikchi/ab.py](bitikchi/ab.py).

### Oʻrganish halqasi

`birlashtir` muharrir qarorlarini bankka qaytaradi: qabul → Bitikchi yechimi «tahrir» namunasi, tahrir → muharrirning o'z yechimi, rad → tarjimon gapi «tegmang». Keyingi kitobda shu kitob yozuvlari ustun turadi (`Bank.tanla(kitob=…)`). Qo'lda: `bank-qur --qarorlar ish/<kitob>`.

Muharrirga Word jadvali kerak bo'lsa (asliyat | tarjima | taklif | tuzatishlar | qaror):

```powershell
.venv\Scripts\python bitikchi.py word ish\kitob --nom "«Kitob nomi» — 1-bob" --kitob-belgilari --chiqish "solishtirma.docx"
```

`--kitob-belgilari` — kitob `o‘` va `’` belgilari bilan terilgan bo'lsa, jadvalda ham shular ishlatiladi.

Natija formati: dvigatel abzatsga tegmasa `"ozgarmagan": true`, tuzatsa faqat `ozgarishlar` (oldin → keyin parchalari) yozadi; kod parchalarni tarjimaga qo'llab, taklif matnini yig'adi. Topilmagan parcha hisobotda ogohlantirish bo'lib chiqadi.

## Kirish fayllari

Bitta papkada (masalan, `manba/kitob/`):

- `asliyat.txt` va `tarjima.txt`: abzatslar bo'sh qator bilan ajratiladi. Ikkala faylda abzatslar soni va tartibi bir xil bo'lishi shart.
- `glossariy.txt` (ixtiyoriy): har qatorda `asl = tarjima`. Bu so'zlar «muzlatiladi» — model ularni o'zgartirmaydi.

Nashriyot standarti bo'yicha tarjimadagi oddiy apostrof avtomatik tekislanadi: `o'` → `oʻ` (U+02BB), tutuq belgisi esa `ʼ` (U+02BC) ga o'tadi.

## Sozlamalar

| Parametr | Qiymatlar | Standart |
|---|---|---|
| `--uslub` | badiiy, tabiiy, jonli, sodda, oddiy, standart, ilmiy, rasmiy | tabiiy |
| `--daraja` | sayqal, kuchli, orta, yengil | sayqal |
| `--bank` | namunalar banki (`bank/namunalar.jsonl`) | — (tavsiya: har doim) |

**Daraja tanlash** (sinovlar natijasi):
- `sayqal` — yakuniy tahrir: ravonlik va jonlilik uchun faol qayta yozish, zanjirning sayqal qoidalari (03_SAYQAL, GREAT_BOOKS_USLUB 12.6–12.8) bo'yicha 8 bandli ro'yxat, abzats uzunligi ±20 %.
- `kuchli` — xom yoki o'rtacha tarjima uchun erkin qayta yozish.
- `yengil` — deyarli tayyor matnda faqat xatolarni ushlash (bosmadan oldingi oxirgi tekshiruv).

Word hisobotida **o'qiluvchanlik ko'rsatkichlari** chiqadi (gap uzunligi, uzun gaplar, «-ning» zanjiri, olmosh zichligi, kalka belgilari, «edi»): tahrirdan oldin → Bitikchi → (mezon berilsa) muharrir.
| `--bolak` | bir boʻlakdagi abzatslar (agent uchun) | 25 |
| `api --effort` | low … max | high |
| `api --parallel` | bir vaqtdagi soʻrovlar | 4 |
| `api --quruq` | soʻrovni yubormasdan koʻrsatish | — |

- Uslub ta'riflari: [bitikchi/uslublar.py](bitikchi/uslublar.py).
- Nashriyot qoidalari (imlo, tinish belgilari): [qoidalar/nashriyot-qoidalari.md](qoidalar/nashriyot-qoidalari.md).
- Ikkala dvigatel ham `tayyorla` yaratgan bitta `korsatma.md` dan foydalanadi.

## Tuzatish turlari va daraja

Har bir tuzatishga tur belgilanadi. Turlar nashriyot tahrir zanjiridagi bilan bir xil (`TAHRIR_ZANJIRI/02_OQUVCHI.md` va sayqal jurnallari), ro'yxat: [bitikchi/turlar.py](bitikchi/turlar.py).

| Guruh | Turlar | Daraja taʼsiri |
|---|---|---|
| Majburiy | maʼno xatosi, tushib qolgan, qoʻshilgan, olmosh, gap mantiqi, mantiq, leksika, grammatika, nomuvofiqlik, AI slop, imlo, tinish, edi | har qanday darajada tuzatiladi |
| Uslub | kalka, uzun gap, takror, oʻqiluvchanlik, uslub | yengil / oʻrta / kuchli belgilaydi |

Shuning uchun «yengil» daraja xom tarjimada ham ma'no xatolarini tuzatadi, tahrirlangan matnga esa did tahriri bilan tegmaydi. Hisobotda majburiy turlar qizil, uslub turlari kulrang belgilanadi.

## Tekshiruvlar (kod bilan, modelga ishonmasdan)

Har bir taklif hisobotda quyidagilar bo'yicha tekshiriladi:

- muzlatilgan so'z yo'qolmaganmi;
- raqamlar o'zgarmaganmi;
- matn keskin qisqarmagan yoki uzaymaganmi;
- oʻ/gʻ belgilari to'g'rimi;
- o'zgarish hajmi tanlangan darajaga mosmi;
- qo'shtirnoqlar juftmi.

Bundan tashqari, model asliyatga sodiqlikni o'zi baholaydi: to'liq, qisman yoki shubhali. Korpus indeksi qurilgan bo'lsa, uslub tuzatishlari «Jahon adabiyoti» bilan ham tekshiriladi (quyida).

## Namunalar banki (muharrirning haqiqiy tahrirlari)

Bitikchi har abzatsni yozishdan oldin bankdan o'xshash gaplarga qilingan haqiqiy tahrirlarni («oldin → keyin») va «tegmang» namunalarini (tarjimonning muvaffaqiyatli yechimlari) ko'radi.

```powershell
.venv\Scripts\python bitikchi.py bank-qur --qarorlar ish\<kitob>    # muharrir qarorlaridan
.venv\Scripts\python bitikchi.py tayyorla <manba> --daraja kuchli --bank bank\namunalar.jsonl
```

- Manbalar: muharrir qarorlari, ikki versiya farqi (`--docx-papka` yoki `--tarjimon-pdf` + `--bosma-pdf`, gaplar juftlanadi) va tahririy ekspertiza (`--ekspertiza`: tavsiya bosma kitobda qo'llangan bo'lsa — qabul, aks holda — rad; «YUTUQ» — tegmang). Kod: [bitikchi/bank.py](bitikchi/bank.py).
- Sinov boblari bankka kirmaydi: `--sinov-boblari 001,002`.
- Bank fayli (`bank/`) kitob matnlaridan iborat — ichki foydalanish uchun, git'ga kirmaydi.

## «Jahon adabiyoti» korpusi

Professional tarjimonlar ishlatgan iboralarni tekshirish uchun: «Jahon adabiyoti» jurnalining 1997–2018-yillardagi 241 soni. Korpus ichki tadqiqot uchun, tarqatilmaydi.

```powershell
.venv\Scripts\python bitikchi.py korpus-qur                      # bir marta: $env:BITIKCHI_JAHON_MANBA papkasi → korpus\
.venv\Scripts\python bitikchi.py korpus "chidab bo'lmas darajada" "toqatni toq*"
```

- So'rov lotin yoki kirill yozuvida bo'lishi mumkin. Korpus lotinga o'giriladi (oʻ gʻ — U+02BB, tutuq — U+02BC).
- So'z oxiridagi `*` shu o'zakning qo'shimchali shakllarini ham qamraydi: `daraja*` → darajada, darajasi.
- `--ocrsiz`: OCR bilan o'qilgan 69 sonni hisobga olmaslik (ularda ў/қ/ғ/ҳ xatolari bor).
- `--muallifsiz "Muallif"`: shu muallif asarlarini chiqarib tashlash. Biz tarjima qilayotgan asar jurnalda ham chiqqan bo'lsa, bu o'sha tarjimadan ko'chirmaslik uchun kerak.
- Har sahifaga katalogdan taxminiy asar biriktiriladi. Katalogda faqat tarjimalar bor, shuning uchun o'zbek mualliflarining sahifalari oldingi tarjimaga tegishlidek ko'rinishi mumkin.
- Korpus faqat dalil beradi, hukm chiqarmaydi: GB qoidalari undan ustun turadi.

### Korpusni qurish

Korpus repoga kirmaydi: jurnaldagi tarjimalar o'z mualliflari va tarjimonlariga tegishli. Uni har kim o'zi quradi, buning uchun jurnal sonlarining PDF fayllari kerak (1997–2018-yillardagi sonlar ziyouz.com kutubxonasida ochiq).

```
<korpus papkasi>/
  pdf/JA_YYYY-MM.pdf      jurnal sonlari, masalan JA_2005-03.pdf
  matn/JA_YYYY-MM.txt     korpus-matn yozadi: har sahifa «=====[sahifa N]=====» bilan
  katalog.csv             (ixtiyoriy) son, pdf_sahifa, muallif, asar_uz, asar_asl, asl_til, manba_til, holat
  skan_ro_yxat.txt        (ixtiyoriy) OCR bilan o'qilgan sonlar, har qatorda bittadan: JA_1997-01
```

```powershell
$env:BITIKCHI_JAHON_MANBA = "D:\korpus\jahon_adabiyoti"
.venv\Scripts\python bitikchi.py korpus-matn D:\korpus\jahon_adabiyoti\pdf   # PDF → matn/
.venv\Scripts\python bitikchi.py korpus-qur                                  # matn/ → korpus\jahon_adabiyoti.sqlite
.venv\Scripts\python bitikchi.py ozbek-korpus-qur                            # n-grammlarning «jahon» ustuni shu indeksdan olinadi
.venv\Scripts\python bitikchi.py korpus "chidab bo'lmas darajada"            # tekshiruv
```

1. `korpus-matn` har sonni PDF'dan matnga o'giradi. Eski sonlarda cp1251 asosidagi o'zbek kirill shriftlari bilan terilgan harflar (Ў, Қ, Ғ, Ҳ) avtomatik tiklanadi. Tayyor matn fayllari qayta yozilmaydi.
2. Ba'zi sonlar skanerlangan, matni yo'q: `korpus-matn` ularning nomini chiqaradi. Bunday sonni OCR bilan (masalan, rus tili modelida) o'qib, natijani o'sha `matn/JA_YYYY-MM.txt` shaklida yozing va nomini `skan_ro_yxat.txt` ga qo'shing. Shunda `korpus --ocrsiz` bu sonni chetlab o'tadi.
3. `katalog.csv` — har sondagi tarjima asarlar ro'yxati: asarning boshlanish sahifasi (`pdf_sahifa`), muallifi, asl tili. Uni jurnal mundarijasi va tarjima qaydlaridan qo'lda yoki model yordamida tuzish mumkin. Katalogsiz ham `korpus` qidiruvi ishlaydi, lekin `--muallifsiz` ishlamaydi. Bundan tashqari, n-gramm sanog'iga faqat katalogda asar biriktirilgan sahifalar kiradi, shuning uchun katalogsiz «jahon» ustuni bo'sh qoladi.
4. Jahon indeksi `ozbek-korpus-qur` dan oldin qurilishi kerak: tarjima izi ishoralari n-grammlardagi «jahon» sanog'iga tayanadi.

### Hisobotda

Indeks bo'lsa, `hisobot` har bir kichik o'zgarishni (1–3 so'z) korpusda sanaydi va kartada «Jahon adabiyotida» jadvalini ko'rsatadi: tarjimadagi va taklifdagi ibora necha martadan uchragani. Uslub tuzatishida eski ibora korpusda kamida 10 marta va yangisidan kamida 3 barobar ko'p uchrasa, ogohlantirish chiqadi, masalan: «chidab boʻlmas darajada» Jahon adabiyotida 54 marta uchraydi («toqatni toq qiladigan» — 0): uslub tuzatishi shartmi?

- Sodiqlik tuzatishlari (tushib qolgan, ortiqcha, ma'no, imlo, grammatika) va sababi yozilmagan o'zgarishlarga ogohlantirish chiqmaydi, faqat sanoq ko'rinadi.
- Tuzatish turi hozircha model yozgan sababning so'zlaridan taxmin qilinadi ([bitikchi/korpus_dalil.py](bitikchi/korpus_dalil.py)). Model har tuzatishga tur belgilaydigan bo'lgach, shu belgi ishlatiladi.
- `hisobot --korpussiz`: dalillarsiz, tezroq.

## Kanon: zamonaviy oʻzbek nasri ustalari

Lug'at (birikmalar, misol gaplar), me'yorlar va `soz` javobining asosiy ustuni **kanon**dan olinadi — [qoidalar/kanon-mualliflar.md](qoidalar/kanon-mualliflar.md) ro'yxatidagi adiblarning asl asarlari (2026-11-26: 34 muallif → 420 asar, 18 mln so'z; muallif haqidagi 232 kitob va 451 qayta nashr chiqarib tashlangan). Ro'yxat — nashriyotning tahririy qarori: qator qo'shing yoki o'chiring, keyin:

```powershell
.venv\Scripts\python bitikchi.py kanon-qur            # ajratish + kanon sanog'i + lug'at + me'yorlar (~15 daqiqa)
```

Keng korpus (518 mln so'z asl nasr) faqat darvozada qoladi — «bu birikma o'zbek tilida umuman bormi» — chunki 18 mln so'zda 3 so'zli birikmalarning ko'pi tasodifan uchramaydi. Kod: [bitikchi/kanon.py](bitikchi/kanon.py).

## Oʻzbek nasri lugʻati va korpus darvozasi

Korpus yozishdan OLDIN ishlaydi ([bitikchi/lugat.py](bitikchi/lugat.py)):

```powershell
.venv\Scripts\python bitikchi.py lugat-qur                    # bir marta, ~3 daqiqa (ngramm.duckdb kerak)
.venv\Scripts\python bitikchi.py soz "bosh egib chidab" "jarohat"   # ibora o'zbek nasrida bormi, birikmalari, misol gaplar
.venv\Scripts\python bitikchi.py darvoza ish\<kitob> --qolla  # o'zbek nasriga yaqinlashmagan takliflarni bekor qilish
```

- **Lug'at.** `tayyorla` har abzatsning asosiy so'zlari uchun asl o'zbek nasridan birikmalar («jarohat» → ogʻir jarohat 350, jarohat olgan 300, jarohat izi 152…) va misol gaplar (5 mln gap, 2 500 tasodifiy asar; sovet matbuoti belgilari bor gaplar chiqarib tashlangan) biriktiradi — `ozbek_nasri` maydoni.
- **Agent so'rovi.** `bitikchi` agenti yozishdan oldin `soz` bilan shubhali birikmani tekshiradi; 0 marta uchragan birikma yozilmaydi.
- **Darvoza.** Taklifdagi 3-grammlarning o'zbek nasrida (≥3) tasdiqlanish ulushi asl matnnikidan 5 punktdan ko'p tushsa yoki yangi kiritilgan birikmalarning 15 % dan ko'pi (kamida 3 tasi) hech qayerda uchramasa — taklif o'tmaydi: hisobotda ogohlantirish chiqadi, abzats `darvoza --qolla` bilan asl matnga qaytariladi.

Nega: korpus faqat tekshiruvda ishlaganda sayqal matnni o'zbekchaga yaqinlashtirmagan edi — sinov bobida tasdiqlangan 3-grammlar 17,4 % → 17,0 %, hech qayerda uchramaydigan yangi birikmalar — 217 ta («bosh egib chidab», «jarohatni bitkazishiga», «seva oladigan inson»).

## Ikki korpus: oʻzbek nasri va tarjimalar (tarjima izi)

«Jahon adabiyoti» faqat tarjimalardan iborat va professional tarjimonlar qanday yozishini ko'rsatadi. Sayqalning maqsadi esa — o'zbek yozuvchisi yozgandek matn. Shuning uchun o'zbek adabiy korpusi ham ulangan: Digitaluz korpusining adabiy qismi (Milliy kutubxona, Tahrirchi, Ziyonet/Ziyouz; kirill matn lotinga o'giriladi) — 24 885 asar, 820 mln so'z, shundan ~533 mln so'z asl o'zbek asarlari.

```powershell
.venv\Scripts\python bitikchi.py ozbek-korpus-qur       # bir marta, ~1 soat, $env:BITIKCHI_OZBEK_MANBA → korpus/adabiy, korpus/ngramm.duckdb, korpus/meyorlar.json
```

- **Asl / tarjima ajratish** (taxminiy): kitob boshida tarjima belgisi («tarjima», «ruschadan»…) yoki xorijiy ism va unvonlar zich bo'lsa — tarjima. «Asl» qismida baribir bir oz tarjima qoladi, shuning uchun quyidagi nisbatlar haqiqiydan kichikroq chiqadi.
- **Birikmalar sanog'i**: 1–3 so'zli birikmalar (tinish belgisidan o'tmaydi) uch ustunda sanaladi: asl o'zbek nasri, o'zbek korpusidagi tarjimalar, «Jahon adabiyoti». Kod: [bitikchi/ozbek_korpus.py](bitikchi/ozbek_korpus.py).
- Korpusdan faqat sanoqlar olinadi; matn ko'chirilmaydi. Korpus ichki foydalanish uchun, git'ga kirmaydi.

`korpus/ngramm.duckdb` bo'lsa, quyidagilar avtomatik ishlaydi:

| Qayerda | Nima |
|---|---|
| `tayyorla` | Har abzatsga **korpus ishoralari**: «tarjima izi» (birikma tarjimalarda oʻzbek nasriga nisbatan 2,5+ barobar koʻp, uning soʻzlari esa alohida olinganda bunday emas — mavzu soʻzi emas) va «gʻaliz» (ikki keng tarqalgan soʻz oʻzbek nasrida deyarli yonma-yon kelmaydi). Model ularni hukm emas, eʼtibor joyi sifatida oladi. Oʻchirish: `--ishorasiz`. Kod: [bitikchi/korpus_ishora.py](bitikchi/korpus_ishora.py). |
| `hisobot`, `word` | **Ikki tomonlama tekshiruv**: (1) uslub tuzatishida eski ibora oʻzbek nasrida koʻp (30+), yangisidan 3+ barobar koʻp va tarjima izi emas — «uslub tuzatishi shartmi?»; eski ibora tarjima izi boʻlsa — ogohlantirish yoʻq; (2) taklifda paydo boʻlgan, oʻzbek nasrida deyarli uchramaydigan soʻz juftlari — «gʻalizmi?». |
| `word` | Oʻqiluvchanlik jadvalida «tarjima izi» va «gʻaliz juftlar» zichligi hamda **oʻzbek nasri meʼyori** ustuni (tasodifiy 300 asl asar boʻyicha). |

Tarjima izi qoidalari ([bitikchi/korpus_ishora.py](bitikchi/korpus_ishora.py)) shunday birikmalardan tuziladi: «Jahon adabiyoti»da asl o'zbek nasriga nisbatan 2,5–30 barobar ko'p uchraydi, jurnalning kamida 8 sonida bor, o'zbek korpusidagi tarjima kitoblarda ham ko'p (ikkinchi guvoh — jurnal shtamplari va rukn nomlarini chiqarib tashlaydi), tarkibida yordamchi so'z bor (mavzu birikmalari — «birinchi jahon urushi» — chiqarib tashlanadi). Natija: «javob berdi u», «shivirladi u», «u yoki bu», «na faqat», «nima deb oʻylaysiz», «qaysidir darajada», «jilmaydi va» kabi ~200 birikma.

**Sinov — badiiy hikoya, tahrir zanjiri natijasi, 267 abzats** (1000 so'zga). To'liq = ko'r o'quvchi + kitob xaritasi + korpus ishoralari:

| | Zanjir (kirish) | Sayqal, ishorasiz | Korpus bilan | Toʻliq | Oʻzbek nasri |
|---|---|---|---|---|---|
| Tarjima izi | 3,8 | 1,9 | 0,65 | **0,22** | 0,9 |
| Gʻaliz juftlar | 4,65 | 6,4 | **2,6** | 3,9 | 1,4 |
| Olmosh | 39,7 | 35,4 | 34,3 | **30,9** | 19,3 |
| Sayqal kiritgan gʻaliz juft (dona) | — | 11 | **4** | 8 | — |
| «creep» leytmotivi (oʻrmala / emakla) | 11 / 12 | 9 / 12 | 9 / 12 | **24 / 0** | — |
| «aytishicha» tiki (dona) | 10 | 10 | 10 | **3** | — |
| Oʻzgargan soʻzlar | — | 15,9 % | 11,1 % | 15,5 % | — |

Ko'r solishtirish (30 juftlik, tomonlari aralash), to'liq — korpus bilan: **muharrir 16 : 14** (tengsiz), agent-hakam 12 : 9 (9 teng); agent va muharrir 13/30 da bir xil tanladi. To'liq — ishorasiz, agent-hakam: 9 : 10 (11 teng). Ya'ni, abzats darajasida o'quvchi farqni kam sezadi, to'liq rejimning yutug'i kitob darajasida (leytmotiv, tiklar, ovoz) va tarjima izida. Qayta yozish qancha ko'p bo'lsa, yangi g'aliz birikma ham shuncha ko'p kiradi; hisobotdagi ogohlantirishlar shu sababli chiqadi. Muharrir tanlovlari `ab-hisobla --bankga` bilan bankka qaytadi.

Muharrir ikkala to'plamni to'ldirgach (60 juftlik): to'liq **33 : 27**. Agent-hakamning muharrir bilan mosligi 26/60; `nashriyot-qoidalari.md` dagi «Muharrir didi» bo'limi (ko'r baholardan chiqqan 5 qoida) hakam ko'rsatmasiga qo'shilgach — **32/60** (hakam o'zi tanlagan joylarda 65 % → 71 %, «teng» 20 → 15). Agent-hakam saralash uchun yaraydi, yakuniy baho muharrirniki.

## Oʻrnatish (faqat API dvigateli uchun)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
$env:ANTHROPIC_API_KEY = "..."
.venv\Scripts\python bitikchi.py api ish\kitob
```

Model: `claude-opus-5-5`. Ko'rsatma keshlanadi. Model xavfsizlik sababli rad etsa, so'rov avtomatik ravishda zaxira modelda qayta bajariladi (`fallbacks: "default"`). Ish uzilib qolsa, buyruqni qayta bering: tayyor abzatslar o'tkazib yuboriladi.

## Repoga nima kirmaydi

Repoda faqat kod, nashriyot qoidalari (`qoidalar/`) va Claude Code agentlari (`.claude/agents/`) bor. Kitob matnlari va tarjimalar, namunalar banki (`bank/`), ish papkalari (`ish/`), jurnallar (`jurnal/`) va korpuslar (`korpus/`) mualliflik huquqi va litsenziya sababli kirmaydi, ularni o'zingiz tayyorlaysiz:

- **Matn:** `asliyat.txt` + `tarjima.txt` (yuqoridagi «Kirish fayllari»).
- **O'zbek korpusi:** Digitaluz Uzbek Language Corpus (ODC-BY) parquet fayllari → `$env:BITIKCHI_OZBEK_MANBA` yoki `ozbek-korpus-qur --manba`.
- **«Jahon adabiyoti» korpusi** (ixtiyoriy): jurnal sonlarining PDF fayllaridan quriladi. Yuqoridagi «Korpusni qurish» bo'limiga qarang.
- **Bank:** muharrir qarorlaridan to'planadi (`birlashtir`, `bank-qur --qarorlar`).

Korpus bo'lmasa ham Bitikchi ishlaydi, faqat lug'at, darvoza va korpus ishoralari o'chadi.

## Litsenziya

[Apache License 2.0](LICENSE).
