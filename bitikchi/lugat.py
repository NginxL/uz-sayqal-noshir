"""O'zbek nasri lug'ati: korpusni yozish bosqichiga ulash.

Korpus (bitikchi/ozbek_korpus.py) hozirgacha faqat yozilgan matnni tekshirardi. Bu modul uni
yozishdan OLDIN ishlatadi: abzatsdagi asosiy so'zlar uchun o'zbek yozuvchilarining asl asarlaridan
(tarjima emas) haqiqiy birikmalar va gaplar olinadi va dvigatelga «o'zbek adibi buni qanday deydi»
ko'rinishida beriladi.

Fayllar:
    korpus/ngramm.duckdb      birikma_lugat jadvali — so'z → u bilan keladigan birikmalar (asl ≥ 30)
    korpus/gaplar.sqlite      asl nasrdan tasodifiy ~5 mln gap, FTS5 (misol gaplar uchun)

Buyruqlar: `lugat-qur` (bir marta), `soz "ibora"` (agent va muharrir uchun tezkor so'rov).
"""

from __future__ import annotations

import random
import re
import sqlite3
import time
from pathlib import Path

from .korpus_ishora import FUNKSIONAL, YORDAMCHI, toza
from .ozbek_korpus import ADABIY_PAPKA, NGRAMM_BAZA, SOZ_ANDOZA, Ngramm

GAPLAR_BAZA = NGRAMM_BAZA.parent / "gaplar.sqlite"
SOZ = re.compile(SOZ_ANDOZA)
GAP_CHEGARASI = re.compile(r"(?<=[.!?…])\s+")
BIRIKMA_KAMIDA = 30       # birikma_lugat ga kiradigan bigramma kamida shuncha marta (asl)
OZAK_UZUNLIGI = 6         # so'z shakllarini birlashtiruvchi o'zak (birinchi harflar)
# Misol gaplarga kirmaydigan davr belgilari: sovet matbuoti uslubi muharrirga namuna emas.
DAVR_BELGISI = re.compile(r"(stalin|lenin|kolxoz|sovxoz|sovet|partiya|kommunist|sotsialis|komsomol|"
                          r"revolyutsi|inqilob|besh yillik|plan|raykom|sekretar)")
TOXTASH = YORDAMCHI | FUNKSIONAL | set(
    "boʻldi boʻladi boʻlgan boʻlib boʻlsa qildi qiladi qilgan qilib qilish keldi keladi ketdi dedi deydi "
    "degan deb edi ekan emas yoʻq bor ham kerak mumkin kabi uchun bilan haqida".split())


# --- qurish -------------------------------------------------------------------

def birikma_lugat_qur(baza: Path = NGRAMM_BAZA) -> int:
    """ngramm (2-gramm, asl ≥ 30) → birikma_lugat(soz, ngramm, asl): har so'z uchun uning birikmalari."""
    import duckdb

    con = duckdb.connect(str(baza))
    con.execute("SET enable_progress_bar=false")
    con.execute("DROP TABLE IF EXISTS birikma_lugat")
    # ozak — so'zning birinchi 6 harfi: «jarohatni», «jarohati», «jarohat» bitta kalit ostida.
    con.execute(f"""CREATE TABLE birikma_lugat AS
        SELECT soz, substr(soz, 1, {OZAK_UZUNLIGI}) AS ozak, ngramm, asl FROM (
            SELECT unnest(string_split(ngramm, ' ')) AS soz, ngramm, asl
            FROM ngramm WHERE uzunlik = 2 AND asl >= {BIRIKMA_KAMIDA})""")
    soni = con.execute("SELECT count(*) FROM birikma_lugat").fetchall()[0][0]
    con.execute("CHECKPOINT")
    con.close()
    return soni


def gap_indeks_qur(adabiy: Path = ADABIY_PAPKA, indeks: Path = GAPLAR_BAZA, hujjatlar: int = 1500,
                   har_biridan: int = 40000, min_soz: int = 6, max_soz: int = 35, manba_sql: str = "") -> dict:
    """Asl o'zbek nasridan tasodifiy asarlar, har biridan ~har_biridan so'z — gaplarga bo'lib FTS5 ga.
    manba_sql berilsa ((id, matn) ustunli so'rov, masalan kanon) — tasodifiy tanlov undan."""
    import duckdb

    boshlandi = time.time()
    if indeks.exists():
        indeks.unlink()
    baza = sqlite3.connect(indeks)
    baza.executescript("""
        CREATE VIRTUAL TABLE gaplar USING fts5(matn, tokenize = "unicode61 remove_diacritics 0 tokenchars 'ʻʼ-'");
        CREATE TABLE malumot (kalit TEXT PRIMARY KEY, qiymat TEXT);
    """)
    con = duckdb.connect()
    con.execute("SET enable_progress_bar=false")
    manba_sql = manba_sql or (f"SELECT id, matn FROM '{adabiy.as_posix()}/*.parquet' "
                              "WHERE tur = 'asl' AND satr_soz BETWEEN 10 AND 400 AND sozlar > 20000")
    hujjat_sanoq = con.execute(f"SELECT id, matn FROM ({manba_sql}) USING SAMPLE {hujjatlar} ROWS (reservoir, 11)")
    jami_gap = jami_soz = jami_hujjat = 0
    tasodif = random.Random(11)
    while True:
        qatorlar = hujjat_sanoq.fetchmany(50)
        if not qatorlar:
            break
        for _, matn in qatorlar:
            jami_hujjat += 1
            # Muqova va so'zboshi tushmasin: boshidan 5000 belgi tashlanadi; o'rtadan tasodifiy qism olinadi.
            qism = matn[5000:]
            if len(qism) < 20000:
                continue
            bosh = tasodif.randrange(0, max(1, len(qism) - har_biridan * 7))
            qism = qism[bosh:bosh + har_biridan * 7]
            toplam = []
            for gap in GAP_CHEGARASI.split(qism.replace("\n", " ")):
                gap = gap.strip()
                sozlar = SOZ.findall(gap)
                if (min_soz <= len(sozlar) <= max_soz and gap[0].isalpha() and not gap.startswith("#")
                        and not DAVR_BELGISI.search(gap)):
                    toplam.append((gap,))
                    jami_soz += len(sozlar)
            baza.executemany("INSERT INTO gaplar(matn) VALUES (?)", toplam)
            jami_gap += len(toplam)
        baza.commit()
    baza.executemany("INSERT INTO malumot VALUES (?, ?)",
                     [("hujjatlar", str(jami_hujjat)), ("gaplar", str(jami_gap)), ("sozlar", str(jami_soz)),
                      ("qurilgan", time.strftime("%Y-%m-%d %H:%M"))])
    baza.commit()
    baza.execute("INSERT INTO gaplar(gaplar) VALUES ('optimize')")
    baza.commit()
    baza.close()
    return {"hujjatlar": jami_hujjat, "gaplar": jami_gap, "sozlar": jami_soz, "vaqt": round(time.time() - boshlandi)}


# --- so'rov -------------------------------------------------------------------

def kalit_sozlar(matn: str, ngramm: Ngramm, soni: int = 4) -> list[str]:
    """Abzatsning mazmunli so'zlari: yordamchi emas, 5+ harf, korpusda bor (asl ≥ 20), kamroq uchragani oldin."""
    sozlar = []
    for bolak in re.split(r"[^\wʻʼ-]+", toza(matn)):
        if len(bolak) >= 5 and bolak not in TOXTASH and bolak not in sozlar and bolak[0].isalpha():
            sozlar.append(bolak)
    sanoq = ngramm.sana(sozlar)
    ustun = 4 if ngramm.kanon_bor else 0     # kanon bo'lsa — kanondagi soni, bo'lmasa keng korpus
    bor = [(sanoq[soz][ustun], soz) for soz in sozlar if sanoq[soz][ustun] >= 5]
    bor.sort()
    return [soz for _, soz in bor[:soni]]


class Lugat:
    def __init__(self, ngramm: Ngramm | None = None, gaplar_bazasi: Path = GAPLAR_BAZA):
        self.ngramm = ngramm or Ngramm()
        bor = self.ngramm.con.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = 'birikma_lugat'").fetchall()[0][0]
        if not bor:
            raise SystemExit("birikma_lugat jadvali yo'q — avval: bitikchi.py lugat-qur")
        self.gaplar_bazasi = sqlite3.connect(gaplar_bazasi) if gaplar_bazasi.exists() else None
        self._birikmalar: dict[str, list[tuple[str, int]]] = {}

    def oldindan_yukla(self, sozlar) -> None:
        """Butun kitob so'zlari uchun birikmalarni bitta so'rovda olish."""
        import pyarrow as pa

        yangilar = sorted({soz for soz in sozlar if soz not in self._birikmalar})
        if not yangilar:
            return
        ozaklar = sorted({soz[:OZAK_UZUNLIGI] for soz in yangilar})
        self.ngramm.con.register("sorov_ozak", pa.table({"ozak": ozaklar}))
        qatorlar = self.ngramm.con.execute("""
            SELECT ozak, ngramm, asl FROM birikma_lugat SEMI JOIN sorov_ozak USING (ozak)
            ORDER BY ozak, asl DESC""").fetchall()
        self.ngramm.con.unregister("sorov_ozak")
        ozak_birikmalari: dict[str, list[tuple[str, int]]] = {ozak: [] for ozak in ozaklar}
        for ozak, ngramm, asl in qatorlar:
            royxat = ozak_birikmalari[ozak]
            if len(royxat) < 8 and ngramm not in {b for b, _ in royxat}:
                royxat.append((ngramm, asl))
        for soz in yangilar:
            self._birikmalar[soz] = ozak_birikmalari.get(soz[:OZAK_UZUNLIGI], [])

    def birikmalar(self, soz: str) -> list[tuple[str, int]]:
        if soz not in self._birikmalar:
            self.oldindan_yukla([soz])
        return self._birikmalar[soz]

    def gaplar(self, sozlar: list[str], soni: int = 4) -> list[str]:
        """Kalit so'zlar (o'zak sifatida 6 harf) bilan FTS5: avval juftlik, keyin yakka so'z."""
        if not self.gaplar_bazasi or not sozlar:
            return []
        ozaklar = [f'"{soz[:6]}"*' if len(soz) > 6 else f'"{soz}"*' for soz in sozlar]
        natija: list[str] = []

        def qosh(sorov: str, limit: int) -> None:
            try:
                qatorlar = self.gaplar_bazasi.execute(
                    "SELECT matn FROM gaplar WHERE gaplar MATCH ? ORDER BY length(matn) LIMIT ?",
                    (sorov, limit * 3)).fetchall()
            except sqlite3.OperationalError:
                return
            for (gap,) in qatorlar:
                if gap not in natija and len(natija) < soni:
                    natija.append(gap)

        for birinchi in range(len(ozaklar)):
            for ikkinchi in range(birinchi + 1, len(ozaklar)):
                qosh(f"{ozaklar[birinchi]} AND {ozaklar[ikkinchi]}", 2)
        for ozak in ozaklar:
            if len(natija) >= soni:
                break
            qosh(ozak, 1)
        return natija[:soni]

    def abzats(self, matn: str) -> dict:
        kalitlar = kalit_sozlar(matn, self.ngramm)
        return {"birikmalar": {soz: self.birikmalar(soz) for soz in kalitlar if self.birikmalar(soz)},
                "gaplar": self.gaplar(kalitlar)}

    def soz(self, ibora: str) -> dict:
        """CLI uchun: ibora sanog'i, so'z bo'lsa birikmalari, misol gaplar."""
        ibora = toza(ibora).strip()
        sozlar = ibora.split()
        sanoq = self.ngramm.sana([ibora] + sozlar) if len(sozlar) <= 3 else self.ngramm.sana(sozlar)
        return {
            "ibora": ibora,
            "asl": sanoq[ibora][0] if len(sozlar) <= 3 else None,
            "tarjima": sanoq[ibora][1] if len(sozlar) <= 3 else None,
            "kanon": sanoq[ibora][4] if len(sozlar) <= 3 else None,
            "sozlar": {soz: (sanoq[soz][4], sanoq[soz][0]) for soz in sozlar},
            "birikmalar": {soz: self.birikmalar(soz) for soz in sozlar if len(sozlar) <= 2},
            "gaplar": self.gaplar(sozlar, soni=3),
        }
