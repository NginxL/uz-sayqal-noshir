# Bitikchi — nashriyotning yakuniy tahrirchisi

> Open-source final-pass editor for Uzbek literary translations: Claude rewrites each paragraph,
> Uzbek prose corpora gate every suggestion, and the editor accepts or rejects changes in an HTML/Word report.

**Oʻrni:** tahrir zanjiridan keyin, vyorstkaga ketishdan oldin. **Vazifasi:** zanjirdan chiqqan oxirgi oʻzbekcha matnni oʻzbek kitobxoni uchun ravon, tushunarli va xatosiz qilish (standart daraja — `sayqal`). **Rakurs (2026-11-26):** sayqal **oʻzbek tilida, asliyatsiz** qilinadi (asliyat bilan solishtirish — tahrir zanjirining ishi, u bajarib boʻlingan); Bitikchi matnga oʻzbek adibi oʻz kitobini oxirgi marta oʻqib chiqayotgandek qaraydi. Mezon — **oʻzbek yozuvchilarining asl asarlari korpusi** (tarjimalar emas): oʻzbek adibi shu fikrni qanday yozgan boʻlardi.

Har abzatsga uch tayanch beriladi: korpusdan haqiqiy birikmalar va gaplar (oʻzbek nasri lugʻati), nashriyot muharririning tahrir namunalari (bank) va koʻr oʻquvchi qoqilgan joylar. Har taklif korpus darvozasidan oʻtadi: oʻzbek nasriga yaqinlashmagan taklif bekor qilinadi. Qolganini muharrir hisobotda koʻrib chiqib, qabul qiladi, tahrirlaydi yoki rad etadi; qarorlar bankka qaytadi.

Yengil / oʻrta / kuchli darajalar (xom tarjima uchun) avvalgidek asliyat bilan ishlaydi.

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

Sinovlar koʻrsatdi: asliyatni har gap yonida koʻrib turgan muharrir uning qurilishini saqlab qoladi va mayda tuzatish bilan cheklanadi (267 abzatsdan 150 tasi oʻzgargan, shundan 91 tasida ≤3 soʻz). Shuning uchun:

- **Koʻr oʻquvchi** (`oquvchi` agenti, [bitikchi/oquvchi.py](bitikchi/oquvchi.py)) matnni asliyatsiz, kitobxon sifatida oʻqib, qoqilgan joylarni belgilaydi («parcha» — «muammo», baho ravon / qoqildim / ogʻir). Muharrir shu joylarni asliyatga qarab qayta yozadi; «ogʻir» abzats yaxlit qayta yoziladi.
- **Kitob xaritasi** (`xaritachi` agenti, [bitikchi/xarita.py](bitikchi/xarita.py)) butun matnni bir marta oʻqib chiqib, abzats-abzats ishlaydigan muharrir koʻrmaydigan narsalarni yozadi: leytmotivlar va ularning tanlangan shakli («creep» → «emakla», «oʻrmala» emas), takroriy tiklar («Uning aytishicha» ×10), hikoyachi ovozining burilishlari, yozuvlar tuzilmasi, xavfli abzatslar. Xarita korsatma.md ga kiradi; kod sayqaldan keyin leytmotiv shakllarini sanab, chetga chiqqan joyni hisobotda koʻrsatadi.

### Koʻr solishtirish (A/B)

Avtomatik koʻrsatkichlar nuqsonning yoʻqligini oʻlchaydi; matn «ravon va jonli» ekanini faqat oʻquvchi ayta oladi.

```powershell
.venv\Scripts\python bitikchi.py ab-tayyorla ish\kitob-a ish\kitob-b   # 30 juftlik, tomonlari aralash
.venv\Scripts\python bitikchi.py ab-hisobla ish\ab\kitob-a-vs-kitob-b   # hakam.json yoki to'ldirilgan docx
```

Hakam — muharrir (`juftlar.docx`, oxirgi ustunga 1 / 2 / =) yoki alohida agent (`hakam-korsatma.md` → `hakam.json`); qaysi variant qaysi ishdan — faqat `kalit.json` da. Kod: [bitikchi/ab.py](bitikchi/ab.py).

### Oʻrganish halqasi

`birlashtir` muharrir qarorlarini bankka qaytaradi: qabul → Bitikchi yechimi «tahrir» namunasi, tahrir → muharrirning oʻz yechimi, rad → tarjimon gapi «tegmang». Keyingi kitobda shu kitob yozuvlari ustun turadi (`Bank.tanla(kitob=…)`). Qoʻlda: `bank-qur --qarorlar ish/<kitob>`.

Muharrirga Word jadvali kerak boʻlsa (asliyat | tarjima | taklif | tuzatishlar | qaror):

```powershell
.venv\Scripts\python bitikchi.py word ish\kitob --nom "«Kitob nomi» — 1-bob" --kitob-belgilari --chiqish "solishtirma.docx"
```

`--kitob-belgilari` — kitob `o‘` va `’` belgilari bilan terilgan boʻlsa, jadvalda ham shular ishlatiladi.

Natija formati: dvigatel abzatsga tegmasa `"ozgarmagan": true`, tuzatsa faqat `ozgarishlar` (oldin → keyin parchalari) yozadi; kod parchalarni tarjimaga qoʻllab, taklif matnini yigʻadi. Topilmagan parcha hisobotda ogohlantirish boʻlib chiqadi.

## Kirish fayllari

Bitta papkada (masalan, `manba/kitob/`):

- `asliyat.txt` va `tarjima.txt`: abzatslar boʻsh qator bilan ajratiladi. Ikkala faylda abzatslar soni va tartibi bir xil boʻlishi shart.
- `glossariy.txt` (ixtiyoriy): har qatorda `asl = tarjima`. Bu soʻzlar «muzlatiladi» — model ularni oʻzgartirmaydi.

Nashriyot standarti boʻyicha tarjimadagi oddiy apostrof avtomatik almashtiriladi: `o'` → `oʻ` (U+02BB), tutuq belgisi esa `ʼ` (U+02BC) ga oʻtadi.

## Sozlamalar

| Parametr | Qiymatlar | Standart |
|---|---|---|
| `--uslub` | badiiy, tabiiy, jonli, sodda, oddiy, standart, ilmiy, rasmiy | tabiiy |
| `--daraja` | sayqal, kuchli, orta, yengil | sayqal |
| `--bank` | namunalar banki (`bank/namunalar.jsonl`) | — (tavsiya: har doim) |

**Daraja tanlash** (sinovlar natijasi):
- `sayqal` — yakuniy tahrir: ravonlik va jonlilik uchun faol qayta yozish, zanjirning sayqal qoidalari (03_SAYQAL, GREAT_BOOKS_USLUB 12.6–12.8) boʻyicha 8 bandli roʻyxat, abzats uzunligi ±20 %.
- `kuchli` — xom yoki oʻrtacha tarjima uchun erkin qayta yozish.
- `yengil` — deyarli tayyor matnda faqat xatolarni ushlash (bosmadan oldingi oxirgi tekshiruv).

Word hisobotida **oʻqiluvchanlik koʻrsatkichlari** chiqadi (gap uzunligi, uzun gaplar, «-ning» zanjiri, olmosh zichligi, kalka belgilari, «edi»): tahrirdan oldin → Bitikchi → (mezon berilsa) muharrir.
| `--bolak` | bir boʻlakdagi abzatslar (agent uchun) | 25 |
| `api --effort` | low … max | high |
| `api --parallel` | bir vaqtdagi soʻrovlar | 4 |
| `api --quruq` | soʻrovni yubormasdan koʻrsatish | — |

- Uslub taʼriflari: [bitikchi/uslublar.py](bitikchi/uslublar.py).
- Nashriyot qoidalari (imlo, tinish belgilari): [qoidalar/nashriyot-qoidalari.md](qoidalar/nashriyot-qoidalari.md).
- Ikkala dvigatel ham `tayyorla` yaratgan bitta `korsatma.md` dan foydalanadi.

## Tuzatish turlari va daraja

Har bir tuzatishga tur belgilanadi. Turlar nashriyot tahrir zanjiridagi bilan bir xil (`TAHRIR_ZANJIRI/02_OQUVCHI.md` va sayqal jurnallari), roʻyxat: [bitikchi/turlar.py](bitikchi/turlar.py).

| Guruh | Turlar | Daraja taʼsiri |
|---|---|---|
| Majburiy | maʼno xatosi, tushib qolgan, qoʻshilgan, olmosh, gap mantiqi, mantiq, leksika, grammatika, nomuvofiqlik, AI slop, imlo, tinish, edi | har qanday darajada tuzatiladi |
| Uslub | kalka, uzun gap, takror, oʻqiluvchanlik, uslub | yengil / oʻrta / kuchli belgilaydi |

Shuning uchun «yengil» daraja xom tarjimada ham maʼno xatolarini tuzatadi, tahrirlangan matnga esa did jihatidan tegmaydi. Hisobotda majburiy turlar qizil, uslub turlari kulrang belgilanadi.

## Tekshiruvlar (kod bilan, modelga ishonmasdan)

Har bir taklif hisobotda quyidagilar boʻyicha tekshiriladi:

- muzlatilgan soʻz yoʻqolmaganmi;
- raqamlar oʻzgarmaganmi;
- matn keskin qisqarmagan yoki uzaymaganmi;
- oʻ/gʻ belgilari toʻgʻrimi;
- oʻzgarish hajmi tanlangan darajaga mosmi;
- qoʻshtirnoqlar juftmi.

Bundan tashqari, model asliyatga sodiqlikni oʻzi baholaydi: toʻliq, qisman yoki shubhali. Korpus indeksi qurilgan boʻlsa, uslub tuzatishlari «Jahon adabiyoti» korpusi boʻyicha ham tekshiriladi (quyida).

## Namunalar banki (muharrirning haqiqiy tahrirlari)

Bitikchi har abzatsni yozishdan oldin bankdan oʻxshash gaplarga qilingan haqiqiy tahrirlarni («oldin → keyin») va «tegmang» namunalarini (tarjimonning muvaffaqiyatli yechimlari) koʻradi.

```powershell
.venv\Scripts\python bitikchi.py bank-qur --qarorlar ish\<kitob>    # muharrir qarorlaridan
.venv\Scripts\python bitikchi.py tayyorla <manba> --daraja kuchli --bank bank\namunalar.jsonl
```

- Manbalar: muharrir qarorlari, ikki versiya farqi (`--docx-papka` yoki `--tarjimon-pdf` + `--bosma-pdf`, gaplar juftlanadi) va tahririy ekspertiza (`--ekspertiza`: tavsiya bosma kitobda qoʻllangan boʻlsa — qabul, aks holda — rad; «YUTUQ» — tegmang). Kod: [bitikchi/bank.py](bitikchi/bank.py).
- Sinov boblari bankka kirmaydi: `--sinov-boblari 001,002`.
- Bank fayli (`bank/`) kitob matnlaridan iborat — ichki foydalanish uchun, gitga kirmaydi.

## «Jahon adabiyoti» korpusi

Professional tarjimonlar ishlatgan iboralarni tekshirish uchun: «Jahon adabiyoti» jurnalining 1997–2018-yillardagi 241 soni. Korpus ichki tadqiqot uchun, tarqatilmaydi.

```powershell
.venv\Scripts\python bitikchi.py korpus-qur                      # bir marta: $env:BITIKCHI_JAHON_MANBA papkasi → korpus\
.venv\Scripts\python bitikchi.py korpus "chidab bo'lmas darajada" "toqatni toq*"
```

- Soʻrov lotin yoki kirill yozuvida boʻlishi mumkin. Korpus lotin yozuviga oʻgiriladi (oʻ gʻ — U+02BB, tutuq — U+02BC).
- Soʻz oxiridagi `*` shu oʻzakning qoʻshimchali shakllarini ham qamraydi: `daraja*` → darajada, darajasi.
- `--ocrsiz`: OCR bilan oʻqilgan 69 sonni hisobga olmaslik (ularda ў/қ/ғ/ҳ xatolari bor).
- `--muallifsiz "Muallif"`: shu muallif asarlarini chiqarib tashlash. Biz tarjima qilayotgan asar jurnalda ham chiqqan boʻlsa, bu oʻsha tarjimadan koʻchirmaslik uchun kerak.
- Har sahifaga katalogdan taxminiy asar biriktiriladi. Katalogda faqat tarjimalar bor, shuning uchun oʻzbek mualliflarining sahifalari oldingi tarjimaga tegishlidek koʻrinishi mumkin.
- Korpus faqat dalil beradi, hukm chiqarmaydi: GB qoidalari undan ustun turadi.

### Korpusni qurish

Korpus repoga kirmaydi: jurnaldagi tarjimalar oʻz mualliflari va tarjimonlariga tegishli. Uni har kim oʻzi quradi, buning uchun jurnal sonlarining PDF fayllari kerak (1997–2018-yillardagi sonlar ziyouz.com kutubxonasida ochiq).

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

1. `korpus-matn` har sonni PDFdan matnga oʻgiradi. Eski sonlarda cp1251 asosidagi oʻzbek kirill shriftlari bilan terilgan harflar (Ў, Қ, Ғ, Ҳ) avtomatik tiklanadi. Tayyor matn fayllari qayta yozilmaydi.
2. Baʼzi sonlar skanerlangan, matni yoʻq: `korpus-matn` ularning nomini chiqaradi. Bunday sonni OCR bilan (masalan, rus tili modelida) oʻqib, natijani oʻsha `matn/JA_YYYY-MM.txt` shaklida yozing va nomini `skan_ro_yxat.txt` ga qoʻshing. Shunda `korpus --ocrsiz` bu sonni chetlab oʻtadi.
3. `katalog.csv` — har sondagi tarjima asarlar roʻyxati: asarning boshlanish sahifasi (`pdf_sahifa`), muallifi, asl tili. Uni jurnal mundarijasi va tarjima qaydlaridan qoʻlda yoki model yordamida tuzish mumkin. Katalogsiz ham `korpus` qidiruvi ishlaydi, lekin `--muallifsiz` ishlamaydi. Bundan tashqari, n-gramm sanogʻiga faqat katalogda asar biriktirilgan sahifalar kiradi, shuning uchun katalogsiz «jahon» ustuni boʻsh qoladi.
4. Jahon indeksi `ozbek-korpus-qur` dan oldin qurilishi kerak: tarjima izi ishoralari n-grammlardagi «jahon» sanogʻiga tayanadi.

### Hisobotda

Indeks boʻlsa, `hisobot` har bir kichik oʻzgarishni (1–3 soʻz) korpusda sanaydi va kartada «Jahon adabiyotida» jadvalini koʻrsatadi: tarjimadagi va taklifdagi ibora necha martadan uchragani. Uslub tuzatishida eski ibora korpusda kamida 10 marta va yangisidan kamida 3 barobar koʻp uchrasa, ogohlantirish chiqadi, masalan: «chidab boʻlmas darajada» Jahon adabiyotida 54 marta uchraydi («toqatni toq qiladigan» — 0): uslub tuzatishi shartmi?

- Sodiqlik tuzatishlari (tushib qolgan, ortiqcha, maʼno, imlo, grammatika) va sababi yozilmagan oʻzgarishlarga ogohlantirish chiqmaydi, faqat sanoq koʻrinadi.
- Tuzatish turi hozircha model yozgan sababning soʻzlaridan taxmin qilinadi ([bitikchi/korpus_dalil.py](bitikchi/korpus_dalil.py)). Model har tuzatishga tur belgilaydigan boʻlgach, shu belgi ishlatiladi.
- `hisobot --korpussiz`: dalillarsiz, tezroq.

## Kanon: zamonaviy oʻzbek nasri ustalari

Lugʻat (birikmalar, misol gaplar), meʼyorlar va `soz` javobining asosiy ustuni **kanon**dan olinadi — [qoidalar/kanon-mualliflar.md](qoidalar/kanon-mualliflar.md) roʻyxatidagi adiblarning asl asarlari (2026-11-26: 34 muallif → 420 asar, 18 mln soʻz; muallif haqidagi 232 kitob va 451 qayta nashr chiqarib tashlangan). Roʻyxat — nashriyotning tahririy qarori: qator qoʻshing yoki oʻchiring, keyin:

```powershell
.venv\Scripts\python bitikchi.py kanon-qur            # ajratish + kanon sanog'i + lug'at + me'yorlar (~15 daqiqa)
```

Keng korpus (518 mln soʻz asl nasr) faqat darvozada ishlatiladi — «bu birikma oʻzbek tilida umuman bormi» — chunki 18 mln soʻzda 3 soʻzli birikmalarning koʻpi tasodifan uchramaydi. Kod: [bitikchi/kanon.py](bitikchi/kanon.py).

## Oʻzbek nasri lugʻati va korpus darvozasi

Korpus yozishdan OLDIN ishlaydi ([bitikchi/lugat.py](bitikchi/lugat.py)):

```powershell
.venv\Scripts\python bitikchi.py lugat-qur                    # bir marta, ~3 daqiqa (ngramm.duckdb kerak)
.venv\Scripts\python bitikchi.py soz "bosh egib chidab" "jarohat"   # ibora o'zbek nasrida bormi, birikmalari, misol gaplar
.venv\Scripts\python bitikchi.py darvoza ish\<kitob> --qolla  # o'zbek nasriga yaqinlashmagan takliflarni bekor qilish
```

- **Lugʻat.** `tayyorla` har abzatsning asosiy soʻzlari uchun asl oʻzbek nasridan birikmalar («jarohat» → ogʻir jarohat 350, jarohat olgan 300, jarohat izi 152…) va misol gaplar (5 mln gap, 2 500 tasodifiy asar; sovet matbuoti belgilari bor gaplar chiqarib tashlangan) biriktiradi — `ozbek_nasri` maydoni.
- **Agent soʻrovi.** `bitikchi` agenti yozishdan oldin `soz` bilan shubhali birikmani tekshiradi; 0 marta uchragan birikma yozilmaydi.
- **Darvoza.** Taklifdagi 3-grammlarning oʻzbek nasrida (≥3) tasdiqlanish ulushi asl matnnikidan 5 punktdan koʻp tushsa yoki yangi kiritilgan birikmalarning 15 % dan koʻpi (kamida 3 tasi) hech qayerda uchramasa — taklif oʻtmaydi: hisobotda ogohlantirish chiqadi, abzats `darvoza --qolla` bilan asl matnga qaytariladi.

Sababi: korpus faqat tekshiruvda ishlaganda sayqal matnni oʻzbekchaga yaqinlashtirmagan edi — sinov bobida tasdiqlangan 3-grammlar 17,4 % → 17,0 %, hech qayerda uchramaydigan yangi birikmalar — 217 ta («bosh egib chidab», «jarohatni bitkazishiga», «seva oladigan inson»).

## Ikki korpus: oʻzbek nasri va tarjimalar (tarjima izi)

«Jahon adabiyoti» faqat tarjimalardan iborat — u professional tarjimonlar qanday yozishini koʻrsatadi. Sayqalning maqsadi esa — oʻzbek yozuvchisi yozgandek matn. Shuning uchun oʻzbek adabiy korpusi ham ulangan: Digitaluz korpusining adabiy qismi (Milliy kutubxona, Tahrirchi, Ziyonet/Ziyouz; kirill matn lotinga oʻgiriladi) — 24 885 asar, 798 mln soʻz, shundan 518 mln soʻz asl oʻzbek asarlari (17 784 asar). Raqamlar Bitikchi sanogʻiga koʻra berilgan: soʻz deb faqat lotin harfli soʻzlar olinadi, raqamlar sanalmaydi. Digitaluz oʻz hisobida 820 va 533 mln soʻz deb koʻrsatadi.

```powershell
.venv\Scripts\python bitikchi.py ozbek-korpus-qur       # bir marta, ~1 soat, $env:BITIKCHI_OZBEK_MANBA → korpus/adabiy, korpus/ngramm.duckdb, korpus/meyorlar.json
```

- **Asl / tarjima ajratish** (taxminiy): kitob boshida tarjima belgisi («tarjima», «ruschadan»…) yoki xorijiy ism va unvonlar zich boʻlsa — tarjima. «Asl» qismiga baribir bir oz tarjima aralashib qoladi, shuning uchun quyidagi nisbatlar haqiqiydan kichikroq chiqadi.
- **Birikmalar sanogʻi**: 1–3 soʻzli birikmalar (tinish belgisidan oʻtmaydi) uch ustunda sanaladi: asl oʻzbek nasri, oʻzbek korpusidagi tarjimalar, «Jahon adabiyoti». Kod: [bitikchi/ozbek_korpus.py](bitikchi/ozbek_korpus.py).
- Korpusdan faqat sanoqlar olinadi; matn koʻchirilmaydi. Korpus ichki foydalanish uchun, gitga kirmaydi.

`korpus/ngramm.duckdb` boʻlsa, quyidagilar avtomatik ishlaydi:

| Qayerda | Nima |
|---|---|
| `tayyorla` | Har abzatsga **korpus ishoralari**: «tarjima izi» (birikma tarjimalarda oʻzbek nasriga nisbatan 2,5+ barobar koʻp, uning soʻzlari esa alohida olinganda bunday emas — mavzu soʻzi emas) va «gʻaliz» (ikki keng tarqalgan soʻz oʻzbek nasrida deyarli yonma-yon kelmaydi). Model ularni hukm emas, eʼtibor joyi sifatida oladi. Oʻchirish: `--ishorasiz`. Kod: [bitikchi/korpus_ishora.py](bitikchi/korpus_ishora.py). |
| `hisobot`, `word` | **Ikki tomonlama tekshiruv**: (1) uslub tuzatishida eski ibora oʻzbek nasrida koʻp (30+), yangisidan 3+ barobar koʻp va tarjima izi emas — «uslub tuzatishi shartmi?»; eski ibora tarjima izi boʻlsa — ogohlantirish yoʻq; (2) taklifda paydo boʻlgan, oʻzbek nasrida deyarli uchramaydigan soʻz juftlari — «gʻalizmi?». |
| `word` | Oʻqiluvchanlik jadvalida «tarjima izi» va «gʻaliz juftlar» zichligi hamda **oʻzbek nasri meʼyori** ustuni (tasodifiy 300 asl asar boʻyicha). |

Tarjima izi qoidalari ([bitikchi/korpus_ishora.py](bitikchi/korpus_ishora.py)) shunday birikmalardan tuziladi: «Jahon adabiyoti»da asl oʻzbek nasriga nisbatan 2,5–30 barobar koʻp uchraydi, jurnalning kamida 8 sonida bor, oʻzbek korpusidagi tarjima kitoblarda ham koʻp (ikkinchi guvoh — jurnal shtamplari va rukn nomlarini chiqarib tashlaydi), tarkibida yordamchi soʻz bor (mavzu birikmalari — «birinchi jahon urushi» — chiqarib tashlanadi). Natija: «javob berdi u», «shivirladi u», «u yoki bu», «na faqat», «nima deb oʻylaysiz», «qaysidir darajada», «jilmaydi va» kabi ~200 birikma.

**Sinov — badiiy hikoya, tahrir zanjiri natijasi, 267 abzats** (1000 soʻzga). Toʻliq = koʻr oʻquvchi + kitob xaritasi + korpus ishoralari:

| | Zanjir (kirish) | Sayqal, ishorasiz | Korpus bilan | Toʻliq | Oʻzbek nasri |
|---|---|---|---|---|---|
| Tarjima izi | 3,8 | 1,9 | 0,65 | **0,22** | 0,9 |
| Gʻaliz juftlar | 4,65 | 6,4 | **2,6** | 3,9 | 1,4 |
| Olmosh | 39,7 | 35,4 | 34,3 | **30,9** | 19,3 |
| Sayqal kiritgan gʻaliz juft (dona) | — | 11 | **4** | 8 | — |
| «creep» leytmotivi (oʻrmala / emakla) | 11 / 12 | 9 / 12 | 9 / 12 | **24 / 0** | — |
| «aytishicha» tiki (dona) | 10 | 10 | 10 | **3** | — |
| Oʻzgargan soʻzlar | — | 15,9 % | 11,1 % | 15,5 % | — |

Koʻr solishtirish (30 juftlik, tomonlari aralash), toʻliq — korpus bilan: **muharrir 16 : 14** (tengsiz), agent-hakam 12 : 9 (9 teng); agent va muharrir 13/30 da bir xil tanladi. Toʻliq — ishorasiz, agent-hakam: 9 : 10 (11 teng). Yaʼni, abzats darajasida oʻquvchi farqni kam sezadi, toʻliq rejimning yutugʻi kitob darajasida (leytmotiv, tiklar, ovoz) va tarjima izida. Qayta yozish qancha koʻp boʻlsa, yangi gʻaliz birikma ham shuncha koʻp kiradi; hisobotdagi ogohlantirishlar shu sababli chiqadi. Muharrir tanlovlari `ab-hisobla --bankga` bilan bankka qaytadi.

Muharrir ikkala toʻplamni toʻldirgach (60 juftlik): toʻliq **33 : 27**. Agent-hakamning muharrir bilan mosligi 26/60; `nashriyot-qoidalari.md` dagi «Muharrir didi» boʻlimi (koʻr baholardan chiqqan 5 qoida) hakam koʻrsatmasiga qoʻshilgach — **32/60** (hakam oʻzi tanlagan joylarda 65 % → 71 %, «teng» 20 → 15). Agent-hakam saralash uchun yaraydi, yakuniy baho muharrirniki.

## Oʻrnatish (faqat API dvigateli uchun)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
$env:ANTHROPIC_API_KEY = "..."
.venv\Scripts\python bitikchi.py api ish\kitob
```

Model: `claude-opus-5-5`. Koʻrsatma keshlanadi. Model xavfsizlik sababli rad etsa, soʻrov avtomatik ravishda zaxira modelda qayta bajariladi (`fallbacks: "default"`). Ish uzilib qolsa, buyruqni qayta bering: tayyor abzatslar oʻtkazib yuboriladi.

## Repoga nima kirmaydi

Repoda faqat kod, nashriyot qoidalari (`qoidalar/`) va Claude Code agentlari (`.claude/agents/`) bor. Kitob matnlari va tarjimalar, namunalar banki (`bank/`), ish papkalari (`ish/`), jurnallar (`jurnal/`) va korpuslar (`korpus/`) mualliflik huquqi va litsenziya sababli kirmaydi, ularni oʻzingiz tayyorlaysiz:

- **Matn:** `asliyat.txt` + `tarjima.txt` (yuqoridagi «Kirish fayllari»).
- **Oʻzbek korpusi:** Digitaluz Uzbek Language Corpus (ODC-BY) parquet fayllari → `$env:BITIKCHI_OZBEK_MANBA` yoki `ozbek-korpus-qur --manba`.
- **«Jahon adabiyoti» korpusi** (ixtiyoriy): jurnal sonlarining PDF fayllaridan quriladi. Yuqoridagi «Korpusni qurish» boʻlimiga qarang.
- **Bank:** muharrir qarorlaridan toʻplanadi (`birlashtir`, `bank-qur --qarorlar`).

Korpus boʻlmasa ham Bitikchi ishlaydi, faqat lugʻat, darvoza va korpus ishoralari oʻchiriladi.

## Hissa qoʻshish

Yordamingiz kerak: tartib va boshlash uchun vazifalar — [CONTRIBUTING.md](CONTRIBUTING.md),
yangilar uchun [`good first issue`](https://github.com/RBB-vibecoder/uz-sayqal-noshir/labels/good%20first%20issue).

## Litsenziya

[Apache License 2.0](LICENSE).
