"""Har abzatsga korpus ishoralari: tarjima izi va o'zbek nasrida uchramaydigan birikmalar.

Ikki korpus solishtiriladi (bitikchi/ozbek_korpus.py):
  asl    — o'zbek adabiy korpusidagi asl (tarjima bo'lmagan) asarlar;
  jahon  — «Jahon adabiyoti» jurnali (faqat tarjimalar).

Ishora turlari:
  tarjima izi — birikma tarjimalarda o'zbek nasriga nisbatan kamida NISBAT_IZ barobar ko'p
                (va uning so'zlari alohida olinganda bunday farq yo'q — mavzu so'zi emas);
  g'aliz      — ikkala so'zi ham keng tarqalgan, birga kelishi kutiladi, lekin o'zbek nasrida
                deyarli uchramaydi.

Ishora hukm emas: model asliyat va kontekstga qarab o'zi hal qiladi. Kod hisobotda ham xuddi
shu o'lchovlar bilan Bitikchi kiritgan yangi birikmalarni tekshiradi (korpus_dalil.py).
"""

from __future__ import annotations

import re

from .ozbek_korpus import BOLAK_AJRATGICH, SOZ_ANDOZA, Ngramm

NISBAT_IZ = 2.5          # tarjima izi: Jahon/asl chastotalar nisbati
JAHON_KAMIDA = 15        # tarjima izi uchun Jahon adabiyotida kamida shuncha uchrashi…
JAHON_SONLARDA = 8       # …va jurnalning kamida shuncha sonida (bitta asardagi ism yoki sarlavha emas)
SOZ_NISBAT_MAX = 2.0     # birikma so'zlarining o'zi tarjimalarga xos bo'lsa — mavzu so'zi, ishora emas
KENG_SOZ = 300           # g'aliz: har ikki so'z asl korpusda kamida shuncha uchraydi
ASL_KAM = 3              # g'aliz: birikma asl korpusda shundan kam (jadvalda yo'q)
KUTILGAN_KAMIDA = 8.0    # g'aliz: tasodifan birga kelish kutilgan soni kamida shuncha
# G'aliz tekshiruvida yordamchi so'zlar qatnashgan juftlar olinmaydi: ular gap bo'laklari chegarasida
# («xonani biz», «ketardim ham») tabiiy ravishda kam uchraydi — bu g'alizlik emas.
YORDAMCHI = set(
    "u men sen biz siz ular bu shu oʻsha ana mana ham va esa yoki lekin ammo biroq chunki deb emas edi "
    "ekan bir har hech yana endi hali hatto faqat axir goʻyo balki albatta".split())
BIR_ABZATSGA = 4         # har tur bo'yicha abzatsga ko'pi bilan nechta ishora
ASL_KAMIDA = 20          # tarjima izi o'zbek nasrida ham uchraydi (kamroq); umuman yo'q bo'lsa — ism, shtamp
# Ikkinchi guvoh: o'zbek korpusidagi tarjima kitoblar. Haqiqiy tarjima izi ularda ham asl nasrdagidan
# ko'proq uchraydi; jurnal shtampi, rukn va sarlavhalar («matbuot va axborot») esa — yo'q.
TARJIMA_NISBAT = 1.15
NISBAT_MAX = 30          # bundan katta nisbat — tarjima izi emas, jurnalga xos ism yoki shtamp
# Tarjima izi deyarli doim yordamchi so'z bilan bog'liq (olmosh, bog'lovchi, ko'makchi, to'liqsiz fe'l):
# «javob berdi u», «u yoki bu», «qaysidir darajada». Faqat mustaqil so'zlardan iborat birikma
# («birinchi jahon urushi», «bibi maryam») — mavzu, ishora qilinmaydi.
FUNKSIONAL = YORDAMCHI | set(
    "uning unga uni undan unda ularning ularga ularni mening menga meni mendan sening senga seni "
    "bizning bizga bizni sizning sizga sizni oʻz oʻzi oʻzining oʻzini qaysidir qandaydir allaqanday "
    "bularning bari barcha barchasi darajada uchun bilan kabi haqida haqidagi orqali sababli tomonidan "
    "davomida mumkin kerak lozim shart ayni aynan bois boisdan holda tarzda yoʻsinda paytda vaqtda "
    "edim eding edik edingiz edilar ekanman ekan boʻlib boʻlsa-da".split())

SOZ = re.compile(SOZ_ANDOZA)
AJRATGICH = re.compile(BOLAK_AJRATGICH)


def toza(matn: str) -> str:
    matn = matn.lower().replace("‘", "ʻ")
    matn = re.sub(r"([og])['`’ʼ]", "\\1ʻ", matn)
    return re.sub(r"(?<=\w)['`’](?=\w)", "ʼ", matn)


def birikmalar(matn: str) -> list[tuple[str, ...]]:
    """Abzatsdagi so'z ketma-ketliklari (tinish belgisidan o'tmaydi): har bo'lak — so'zlar ro'yxati."""
    return [tuple(SOZ.findall(bolak)) for bolak in AJRATGICH.split(toza(matn))]


def ismlar(matn: str, muzlatilgan: list[str]) -> set[str]:
    """Gap o'rtasida bosh harf bilan yozilgan so'zlar va glossariy — birikma tekshiruvidan chiqariladi."""
    # Oldida so'z (yoki vergul) turgan bosh harfli so'z — gap boshi ham, dialog boshi ham emas.
    natija = {toza(soz) for soz in re.findall(r"(?<=[\wʻʼ,;] )[A-Z][\wʻʼ‘’'-]*", matn)}
    for soz in muzlatilgan:
        natija.update(SOZ.findall(toza(soz)))
    return natija


def _ism_bormi(sozlar: tuple[str, ...], ism_sozlar: set[str]) -> bool:
    # Qo'shimchali shakllar ham (jon → jonning): ism bilan boshlangan so'z.
    return any(soz.startswith(ism) for soz in sozlar for ism in ism_sozlar if len(ism) >= 3)


class Ishorachi:
    def __init__(self, ngramm: Ngramm | None = None):
        self.ngramm = ngramm or Ngramm()
        self.jami_asl = self.ngramm.jami["asl"]

    @staticmethod
    def _sorov(bolaklar: list[tuple[str, ...]]) -> set[str]:
        sorov = set()
        for sozlar in bolaklar:
            sorov.update(sozlar)
            for uzunlik in (2, 3):
                sorov.update(" ".join(sozlar[k:k + uzunlik]) for k in range(len(sozlar) - uzunlik + 1))
        return sorov

    def _sanoq(self, bolaklar: list[tuple[str, ...]]) -> dict[str, tuple[int, int, int]]:
        return self.ngramm.sana(self._sorov(bolaklar))

    def oldindan_yukla(self, matnlar) -> None:
        """Butun kitob birikmalarini bitta so'rovda keshga olish (har abzatsga alohida so'rov sekin)."""
        sorov = set()
        for matn in matnlar:
            sorov |= self._sorov(birikmalar(matn))
        self.ngramm.sana(sorov)

    def tarjima_izi(self, birikma: str, sanoq: dict) -> float:
        """Tarjima izi bo'lsa — nisbat, aks holda 0."""
        asl, tarjima, jahon, jahon_sonlar, _kanon = sanoq.get(birikma, (0, 0, 0, 0, 0))
        if (jahon < JAHON_KAMIDA or jahon_sonlar < JAHON_SONLARDA or asl < ASL_KAMIDA
                or not FUNKSIONAL & set(birikma.split())):
            return 0.0
        nisbat = self.ngramm.nisbat(asl, jahon)
        if not NISBAT_IZ <= nisbat <= NISBAT_MAX or self.ngramm.tarjima_nisbati(asl, tarjima) < TARJIMA_NISBAT:
            return 0.0
        for soz in birikma.split():
            soz_asl, _, soz_jahon, _, _ = sanoq.get(soz, (0, 0, 0, 0, 0))
            if self.ngramm.nisbat(soz_asl, soz_jahon) >= SOZ_NISBAT_MAX:
                return 0.0
        return nisbat

    def galiz(self, birikma: str, sanoq: dict) -> float:
        """O'zbek nasrida deyarli uchramaydigan birikma bo'lsa — kutilgan soni, aks holda 0."""
        sozlar = birikma.split()
        if len(sozlar) != 2 or sanoq.get(birikma, (0, 0, 0, 0, 0))[0] >= ASL_KAM or YORDAMCHI & set(sozlar):
            return 0.0
        birinchi, ikkinchi = (sanoq.get(soz, (0, 0, 0, 0, 0))[0] for soz in sozlar)
        if min(birinchi, ikkinchi) < KENG_SOZ:
            return 0.0
        kutilgan = birinchi * ikkinchi / self.jami_asl
        return kutilgan if kutilgan >= KUTILGAN_KAMIDA else 0.0

    def abzats(self, matn: str, muzlatilgan: list[str] = (), cheksiz: bool = False) -> list[dict]:
        """Abzats uchun ishoralar: [{"tur", "birikma", "izoh"}]."""
        bolaklar = birikmalar(matn)
        sanoq = self._sanoq(bolaklar)
        ism_sozlar = ismlar(matn, list(muzlatilgan))
        izlar, galizlar = {}, {}
        for sozlar in bolaklar:
            for uzunlik in (3, 2):
                for k in range(len(sozlar) - uzunlik + 1):
                    qism = sozlar[k:k + uzunlik]
                    if _ism_bormi(qism, ism_sozlar):
                        continue
                    birikma = " ".join(qism)
                    if any(birikma in boshqa for boshqa in izlar):
                        continue
                    nisbat = self.tarjima_izi(birikma, sanoq)
                    if nisbat:
                        izlar[birikma] = nisbat
                    elif uzunlik == 2:
                        kutilgan = self.galiz(birikma, sanoq)
                        if kutilgan:
                            galizlar[birikma] = kutilgan
        natija = []
        chegara = None if cheksiz else BIR_ABZATSGA
        for birikma, nisbat in sorted(izlar.items(), key=lambda juft: -juft[1])[:chegara]:
            asl, _, jahon, _, _ = sanoq[birikma]
            natija.append({"tur": "tarjima izi", "birikma": birikma,
                           "izoh": f"tarjimalarda o'zbek nasriga nisbatan {nisbat:.1f} barobar ko'p "
                                   f"(o'zbek nasrida {asl}, Jahon adabiyotida {jahon})"})
        for birikma, kutilgan in sorted(galizlar.items(), key=lambda juft: -juft[1])[:chegara]:
            natija.append({"tur": "gʻaliz", "birikma": birikma,
                           "izoh": f"o'zbek nasrida deyarli uchramaydi (kutilgan ~{kutilgan:.0f} marta)"})
        return natija


# --- korpus darvozasi -----------------------------------------------------------

DARVOZA_FARQ = 0.05        # taklif 3-grammlarining tasdiqlanish ulushi asl matnnikidan shuncha kam bo'lsa — o'tmadi
DARVOZA_GALIZ = 4          # taklif kiritgan, ikkala soʻzi keng tarqalgan, lekin oʻzbek nasrida uchramaydigan juftlar shuncha boʻlsa — oʻtmadi (2 da joyiz birikmalar ham qaytardi: «taniy oladiganlar», «ulkan xazinasini»)
DARVOZA_KAMIDA = 5         # 3-gramm ulushi faqat shuncha 3-grammdan boshlab solishtiriladi (sarlavha, qisqa gap — faqat g'aliz juft bo'yicha)


def _uchliklar(matn: str) -> list[str]:
    natija = []
    for sozlar in birikmalar(matn):
        natija += [" ".join(sozlar[k:k + 3]) for k in range(len(sozlar) - 2)]
    return natija


def _juftlar(matn: str) -> list[str]:
    natija = []
    for sozlar in birikmalar(matn):
        natija += [" ".join(sozlar[k:k + 2]) for k in range(len(sozlar) - 1)]
    return natija


class Darvoza:
    """Qayta yozilgan abzats o'zbek nasriga yaqinlashdimi? Taklifdagi 3-grammlarning o'zbek asl nasrida
    (kamida 3 marta) tasdiqlanish ulushi asl matnnikidan kam bo'lmasin; taklif kiritgan yangi 3-grammlar
    orasida hech qayerda uchramaydiganlari ko'p bo'lmasin."""

    def __init__(self, ngramm: Ngramm | None = None, muzlatilgan: list[str] = ()):
        self.ngramm = ngramm or Ngramm()
        self.muzlatilgan = list(muzlatilgan)

    def oldindan_yukla(self, matnlar) -> None:
        sorov = set()
        for matn in matnlar:
            sorov.update(_uchliklar(matn))
        self.ngramm.sana(sorov)

    def tekshir(self, tarjima: str, taklif: str) -> dict:
        if taklif.strip() == tarjima.strip():
            return {"otdi": True, "izoh": ""}
        eski3, yangi3 = _uchliklar(tarjima), _uchliklar(taklif)
        eski2, yangi2 = _juftlar(tarjima), _juftlar(taklif)
        sozlar = {soz for juft in yangi2 for soz in juft.split()}
        sanoq = self.ngramm.sana(set(eski3) | set(yangi3) | set(yangi2) | sozlar)
        ism_sozlar = ismlar(tarjima + " " + taklif, self.muzlatilgan)

        def tasdiq(royxat):
            return sum(1 for u in royxat if sanoq[u][0] >= 3) / max(len(royxat), 1)

        # 1. O'zbek nasri bilan mosligi: 3-gramm tasdiqlanish ulushi asl matnnikidan tushmasin.
        eski_ulush, yangi_ulush = tasdiq(eski3), tasdiq(yangi3)
        sabablar = []
        if len(yangi3) >= DARVOZA_KAMIDA and yangi_ulush < eski_ulush - DARVOZA_FARQ:
            sabablar.append(f"oʻzbek nasrida tasdiqlangan birikmalar ulushi {eski_ulush:.0%} → {yangi_ulush:.0%}")
        # 2. Yangi g'aliz juftlar: ikkala so'z keng tarqalgan, birga esa hech uchramaydi.
        eski_juft = set(eski2)
        galiz = []
        for juft in dict.fromkeys(yangi2):
            if juft in eski_juft or _ism_bormi(tuple(juft.split()), ism_sozlar):
                continue
            a, b = juft.split()
            if (sanoq[juft][0] == 0 and sanoq[a][0] >= KENG_SOZ and sanoq[b][0] >= KENG_SOZ
                    and not YORDAMCHI & {a, b}):
                galiz.append(juft)
        # Uzun abzatsda bir-ikki noyob juft tabiiy: chegara yangi juftlar sonining 6 % i, kamida DARVOZA_GALIZ.
        chegara = max(DARVOZA_GALIZ, round(0.06 * sum(1 for juft in dict.fromkeys(yangi2) if juft not in eski_juft)))
        if len(galiz) >= chegara:
            sabablar.append("oʻzbek nasrida uchramaydigan yangi birikmalar: " + "; ".join(f"«{j}»" for j in galiz[:6]))
        return {"otdi": not sabablar, "eski_ulush": eski_ulush, "yangi_ulush": yangi_ulush, "galiz": galiz,
                "izoh": ("Korpus darvozasidan oʻtmadi — " + "; ".join(sabablar)) if sabablar else ""}
