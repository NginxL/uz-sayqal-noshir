# Loyihaga hissa qoʻshish

Sayqal oʻzbek tilidagi badiiy tarjimalarni oʻzbekcha yozilgandek qilish uchun yaratilgan ochiq vosita.
Oʻzbek tili bilan ishlaydigan har kimning yordami kerak: dasturchilar, tarjimonlar, muharrirlar, tilshunoslar.
Kod yozmasangiz ham foydangiz tegadi: xato haqida xabar berish, hujjatni yaxshilash yoki tahrir qoidasini taklif qilish ham hissa.

## Nimadan boshlash mumkin

- [`good first issue`](https://github.com/RBB-vibecoder/uz-sayqal-noshir/labels/good%20first%20issue) belgili vazifalar yangi ishtirokchilar uchun tanlangan. Ular kichik va loyihani butunlay bilishni talab qilmaydi.
- [`help wanted`](https://github.com/RBB-vibecoder/uz-sayqal-noshir/labels/help%20wanted) — kattaroq ishlar, yordam ayniqsa kerak boʻlgan joylar.
- Xato topsangiz yoki gʻoyangiz boʻlsa, [issue oching](https://github.com/RBB-vibecoder/uz-sayqal-noshir/issues/new/choose).

Vazifani olishdan oldin issue ostida «Men olaman» deb yozing, shunda ikki kishi bir ishni qilib qoʻymaydi.

## Oʻrnatish

```powershell
git clone https://github.com/<sizning-akkauntingiz>/uz-sayqal-noshir.git
cd uz-sayqal-noshir
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pip install pytest  # faqat testlar uchun
.venv\Scripts\python sayqal.py --help
```

Linux yoki macOS'da `.venv\Scripts\` oʻrniga `.venv/bin/` yoziladi. Python 3.10 yoki undan yangisi kerak (loyiha 3.12 da sinalgan).

Korpuslarsiz ham koʻp narsani sinash mumkin: `tayyorla`, `hisobot`, `birlashtir` buyruqlari korpus boʻlmasa
ham ishlaydi, faqat lugʻat, darvoza va korpus ishoralari oʻchadi. Korpusni qurish README'da yozilgan.

## Pull request tartibi

1. Repo'ni fork qiling va alohida branch oching: `git checkout -b tuzatish/apostrof-istisnosi`.
2. Oʻzgarishni kichik va bitta maqsadga qaratilgan qiling: bitta PR, bitta masala.
3. Tekshiring: `python -m compileall -q sayqal sayqal.py` xatosiz oʻtsin, oʻzgartirgan buyruqni haqiqiy matnda ishga tushiring.
4. PR tavsifida nimani va nega oʻzgartirganingizni, qanday tekshirganingizni yozing. Issue bilan bogʻliq boʻlsa: `Closes #12`.

## Kod uslubi

- **Nomlar oʻzbekcha.** Funksiya, oʻzgaruvchi va izohlar oʻzbek tilida yoziladi (`tayyorla`, `abzatslar`, `korpus_ishora`). Yangi kod ham shu uslubda boʻlsin.
- **Imlo.** Matn chiqaradigan joylarda nashriyot standarti: `oʻ`, `gʻ` — U+02BB, tutuq — U+02BC, qoʻshtirnoq « ». Qoidalar: [qoidalar/nashriyot-qoidalari.md](qoidalar/nashriyot-qoidalari.md).
- **Bir harfli oʻzgaruvchi nomlaridan qoching**, maʼnoli nom bering (`for abzats in abzatslar`, `for i in ...` emas).
- Yangi kutubxona qoʻshsangiz, `requirements.txt` ga yozing va nega kerakligini PR'da tushuntiring.

## Repoga nima qoʻyilmaydi

- **Mualliflik huquqi bilan himoyalangan matnlar**: kitoblar, tarjimalar, jurnal sonlari, korpus fayllari. Namuna kerak boʻlsa — faqat jamoat mulkidagi asar va oʻzingiz qilgan tarjima.
- **API kalitlari va shaxsiy maʼlumotlar.** `ANTHROPIC_API_KEY` faqat muhit oʻzgaruvchisida turadi.
- **Kompyuteringizdagi yoʻllar** (`C:\Users\...`, `D:\...`). Yoʻl kerak boʻlsa, parametr yoki muhit oʻzgaruvchisi orqali bering.

`.gitignore` ruxsat roʻyxati bilan ishlaydi: yangi papka qoʻshsangiz, uni `.gitignore` dagi roʻyxatga ham kiriting.

## Muloqot

Savollar va muhokama — [Issues](https://github.com/RBB-vibecoder/uz-sayqal-noshir/issues) boʻlimida. Oʻzbek
yoki ingliz tilida yozishingiz mumkin. Bir-biringizga hurmat bilan munosabatda boʻling.

Hissangiz uchun rahmat!
