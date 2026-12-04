"""O'zbek adabiy korpusi (Digitaluz) va «Jahon adabiyoti»: so'z birikmalari sanog'i.

Maqsad — tarjima izini ma'lumot bilan topish: o'zbek yozuvchilari kam, tarjimonlar ko'p
ishlatadigan birikmalar, hamda o'zbek nasrida umuman uchramaydigan (g'aliz) birikmalar.

Manba (repoga kirmaydi): BITIKCHI_OZBEK_MANBA muhit o'zgaruvchisi yoki --manba papkasidagi *.parquet
(Digitaluz Uzbek Language Corpus, ODC-BY). Faqat register = Literary, manbalar: Milliy kutubxona,
Tahrirchi, Ziyonet/Ziyouz. Kirill matn lotinga o'giriladi, hamma matn kichik harfga keltiriladi.

Bosqichlar:
  1. adabiy_qur   → korpus/adabiy/NNN.parquet  (id, manba, yil, tur, sozlar, satr_soz, matn)
                    tur: "tarjima" — boshida tarjima belgisi bor, aks holda "asl".
  2. ngramm_qur   → korpus/ngramm.duckdb  (1–3 so'zli birikmalar: asl, tarjima, jahon sanog'i)
  3. Ngramm(...)  — tez so'rov (Bitikchi ish paytida).

Faqat sanoqlar ishlatiladi; korpusdan matn ko'chirilmaydi.
"""

from __future__ import annotations

import os
import re
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .korpus import STANDART_INDEKS as JAHON_INDEKS, kirill_lotin

ILDIZ = Path(__file__).resolve().parent.parent
STANDART_MANBA = Path(os.environ.get("BITIKCHI_OZBEK_MANBA") or ILDIZ / "korpus" / "manba" / "digitaluz")
ADABIY_PAPKA = ILDIZ / "korpus" / "adabiy"
NGRAMM_BAZA = ILDIZ / "korpus" / "ngramm.duckdb"

MANBALAR = ("National Library", "Tahrirchi", "Ziyonet/Ziyouz")
# Kitob boshida (birinchi 4000 belgi) shulardan biri bo'lsa — tarjima asar.
TARJIMA_BELGISI = re.compile(
    r"tarjima|t\s?a\s?r\s?j\s?i\s?m\s?[ao]|tilidan|[a-zʻ]+chadan\b|jahon adabiyoti|perevod|translated", re.I)

# Kitob boshida tarjima belgisi bo'lmasa ham, xorijiy ism va unvonlar zich bo'lsa (1000 so'zga 3+) —
# tarjima deb olinadi (Tahrirchi kitoblarida nashr ma'lumoti ko'pincha yo'q). Bu zaif belgi: sovet davri
# asarlarida rus ismlari ko'p, shuning uchun chegara baland. «asl» qismida baribir bir oz tarjima qoladi.
XORIJIY_ISMLAR = (
    "jek|jeyms|jeyn|meri|uilyam|robert|richard|devid|jorj|tomas|charlz|piter|maykl|stiv|stiven|edvard|"
    "genri|garri|frenk|elizabet|ketrin|mister|missis|ledi|lord|ivanovich|petrovich|nikolay|sergey|aleksandr|"
    "aleksey|dmitriy|mixail|vladimir|andrey|pavel|fyodor|natasha|tatyana|pyotr|grigoriy|vasiliy|stepan|madam|"
    "mosye|fridrix|senyor|senyora|dollar|dollarga|dollarlik|funt|shilling|sherif|pastor|kardinal|abbat|"
    "grafinya|gertsog|knyaz|ser|jentlmen|mem")
XORIJIY_ANDOZA = rf"(^|[^a-zʻʼ-])({XORIJIY_ISMLAR})([^a-zʻʼ-]|$)"
XORIJIY_ZICHLIK = 3.0

# Gap bo'laklari: birikma tinish belgisidan o'tmaydi.
BOLAK_AJRATGICH = r"[.!?;:,«»\"“”„()\[\]…—–\n]+"
SOZ_ANDOZA = r"[a-zʻʼ]+(?:-[a-zʻʼ]+)*"


def matn_tozala(matn: str, kirill: bool) -> str:
    if kirill:
        matn = kirill_lotin(matn)
    matn = re.sub(r"(\w)-\n(\w)", r"\1\2", matn)
    matn = matn.lower()
    matn = re.sub(r"([og])['`‘’ʼ]", "\\1ʻ", matn)
    matn = re.sub(r"(?<=\w)['`’](?=\w)", "ʼ", matn)
    return matn


def _fayl_qayta_ishla(vazifa: tuple[str, str]) -> tuple[str, int, int]:
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    manba, chiqish = vazifa
    jadval = pq.read_table(manba, columns=["id", "text", "source", "register", "script",
                                           "publication_year", "word_count"])
    filtr = pc.and_(pc.equal(jadval["register"], "Literary"),
                    pc.is_in(jadval["source"], value_set=pa.array(MANBALAR)))
    jadval = jadval.filter(filtr)
    if jadval.num_rows == 0:
        return manba, 0, 0
    qatorlar = {"id": [], "manba": [], "yil": [], "tur": [], "sozlar": [], "satr_soz": [], "matn": []}
    for yozuv in jadval.to_pylist():
        matn = matn_tozala(yozuv["text"], yozuv["script"] != "Latin")
        satrlar = max(matn.count("\n") + 1, 1)
        qatorlar["id"].append(yozuv["id"])
        qatorlar["manba"].append(yozuv["source"])
        qatorlar["yil"].append(yozuv["publication_year"])
        zichlik = 1000 * len(re.findall(XORIJIY_ANDOZA, matn)) / max(yozuv["word_count"], 1)
        tarjimami = TARJIMA_BELGISI.search(matn[:4000]) or zichlik >= XORIJIY_ZICHLIK
        qatorlar["tur"].append("tarjima" if tarjimami else "asl")
        qatorlar["sozlar"].append(yozuv["word_count"])
        qatorlar["satr_soz"].append(round(yozuv["word_count"] / satrlar, 1))
        qatorlar["matn"].append(matn)
    pq.write_table(pa.table(qatorlar), chiqish, compression="zstd")
    return manba, len(qatorlar["id"]), sum(qatorlar["sozlar"])


def adabiy_qur(manba: Path = STANDART_MANBA, chiqish: Path = ADABIY_PAPKA, jarayonlar: int = 6) -> dict:
    """Adabiy hujjatlarni lotin, kichik harf, asl/tarjima belgisi bilan alohida parquet'larga yozadi."""
    chiqish.mkdir(parents=True, exist_ok=True)
    vazifalar = []
    for fayl in sorted(manba.glob("train-*.parquet")):
        natija_fayli = chiqish / f"{fayl.stem.split('-')[1]}.parquet"
        if not natija_fayli.exists():
            vazifalar.append((str(fayl), str(natija_fayli)))
    boshlandi = time.time()
    jami_hujjat, jami_soz = 0, 0
    with ProcessPoolExecutor(max_workers=jarayonlar) as ijro:
        for nom, hujjat, soz in ijro.map(_fayl_qayta_ishla, vazifalar):
            jami_hujjat, jami_soz = jami_hujjat + hujjat, jami_soz + soz
            if hujjat:
                print(f"{Path(nom).name}  hujjat {hujjat}  so'z {soz:,}  ({time.time() - boshlandi:.0f} s)",
                      flush=True)
    return {"hujjat": jami_hujjat, "soz": jami_soz, "vaqt": round(time.time() - boshlandi)}


def turni_yangila(adabiy: Path = ADABIY_PAPKA) -> dict:
    """Qurilgan korpusda «asl»ni xorijiy ism zichligi bo'yicha qayta belgilash (adabiy_qur'ni qayta
    ishga tushirmasdan)."""
    import duckdb

    con = duckdb.connect()
    con.execute("SET enable_progress_bar=false")
    for fayl in sorted(adabiy.glob("*.parquet")):
        vaqtincha = fayl.with_suffix(".tmp")
        con.execute(f"""COPY (
            SELECT * REPLACE (CASE WHEN tur = 'tarjima'
                OR 1000.0 * len(regexp_extract_all(matn, '{XORIJIY_ANDOZA}')) / greatest(sozlar, 1) >= {XORIJIY_ZICHLIK}
                THEN 'tarjima' ELSE 'asl' END AS tur)
            FROM '{fayl.as_posix()}') TO '{vaqtincha.as_posix()}' (FORMAT parquet, COMPRESSION zstd)""")
        vaqtincha.replace(fayl)
    return dict(con.execute(f"SELECT tur, sum(sozlar) FROM '{adabiy.as_posix()}/*.parquet' GROUP BY 1").fetchall())


# --- n-grammlar -------------------------------------------------------------

def _ngramm_sql(manba_sql: str, uzunlik: int) -> str:
    """manba_sql — (matn) ustunli so'rov. Natija: (ngramm, son)."""
    ifoda = " || ' ' || ".join(f"s[ii + {qadam}]" for qadam in range(uzunlik))
    return f"""
        WITH bolaklar AS (
            SELECT unnest(regexp_split_to_array(matn, '{BOLAK_AJRATGICH}')) AS bolak FROM ({manba_sql})
        ), sozlar AS (
            SELECT regexp_extract_all(bolak, '{SOZ_ANDOZA}') AS s FROM bolaklar
        )
        SELECT ngramm, count(*) AS son FROM (
            SELECT unnest(list_transform(range(1, len(s) - {uzunlik - 2}), lambda ii: {ifoda})) AS ngramm
            FROM sozlar WHERE len(s) >= {uzunlik}
        ) GROUP BY ngramm"""


def ngramm_qur(adabiy: Path = ADABIY_PAPKA, jahon_indeks: Path = JAHON_INDEKS, baza: Path = NGRAMM_BAZA,
               xotira: str = "7GB", min_son: int = 3) -> dict:
    """1–3 so'zli birikmalar sanog'i: asl o'zbek nasri, o'zbek korpusidagi tarjimalar, Jahon adabiyoti."""
    import duckdb

    if baza.exists():
        baza.unlink()
    vaqtinchalik = baza.parent / "duckdb_tmp"
    con = duckdb.connect(str(baza))
    con.execute(f"SET memory_limit='{xotira}'; SET temp_directory='{vaqtinchalik.as_posix()}'; "
                "SET preserve_insertion_order=false; SET enable_progress_bar=false; SET threads=6")
    boshlandi = time.time()

    # Katta korpus bir yo'la sig'maydi (ro'yxat funksiyalari xotiradan chiqmaydi): har fayl alohida
    # sanaladi, keyin qismlar yig'iladi (yig'ish diskka chiqishi mumkin).
    fayllar = sorted(adabiy.glob("*.parquet"))
    manbalar = {
        "asl": [f"SELECT matn FROM '{fayl.as_posix()}' WHERE tur = 'asl'" for fayl in fayllar],
        "tarjima": [f"SELECT matn FROM '{fayl.as_posix()}' WHERE tur = 'tarjima'" for fayl in fayllar],
    }
    jami = {}
    for nom, sorovlar in manbalar.items():
        for uzunlik in (1, 2, 3):
            chegara = 1 if uzunlik == 1 else min_son
            con.execute("CREATE OR REPLACE TEMP TABLE qism (ngramm VARCHAR, son BIGINT)")
            for sql in sorovlar:
                con.execute(f"INSERT INTO qism {_ngramm_sql(sql, uzunlik)}")
            con.execute(f"CREATE TABLE {nom}_{uzunlik} AS SELECT ngramm, sum(son) AS son FROM qism "
                        f"GROUP BY ngramm HAVING sum(son) >= {chegara}")
            con.execute("DROP TABLE qism")
            soni = con.execute(f"SELECT count(*) FROM {nom}_{uzunlik}").fetchall()[0][0]
            print(f"{nom} {uzunlik}-gramm {soni:,} ({time.time() - boshlandi:.0f} s)", flush=True)
        jami[nom] = con.execute(f"SELECT sum(son) FROM {nom}_1").fetchall()[0][0]

    # Yagona jadval: ngramm → asl, tarjima (Jahon adabiyoti ustunlarini jahon_qosh qo'shadi).
    qismlar = []
    for uzunlik in (1, 2, 3):
        qismlar.append(f"""
            SELECT ngramm, {uzunlik} AS uzunlik, coalesce(a.son, 0) AS asl, coalesce(t.son, 0) AS tarjima
            FROM asl_{uzunlik} a FULL OUTER JOIN tarjima_{uzunlik} t USING (ngramm)""")
    con.execute("CREATE TABLE ngramm AS " + " UNION ALL ".join(qismlar))
    con.execute("CREATE TABLE malumot (kalit VARCHAR, qiymat BIGINT)")
    con.executemany("INSERT INTO malumot VALUES (?, ?)", list(jami.items()))
    for nom in manbalar:
        for uzunlik in (1, 2, 3):
            con.execute(f"DROP TABLE {nom}_{uzunlik}")
    con.close()
    jahon = jahon_qosh(jahon_indeks, baza, xotira)
    return {"sozlar": jami | {"jahon": jahon["sozlar"]}, "ngrammlar": jahon["ngrammlar"],
            "vaqt": round(time.time() - boshlandi)}


SARLAVHA_TAKRORI = 3     # bir sonda shuncha sahifada takrorlangan qator — kolontitul, olib tashlanadi
NASHR_QATORI = re.compile(r"bosishga ruxsat|tahrir hayʼati|navbatchi muharrir|bichimi|adadi|buyurtma|"
                          r"manzilimiz|obuna|ofset|shartli bosma|nashriyot-matbaa")


def jahon_matni(jahon_indeks: Path = JAHON_INDEKS) -> list[tuple[str, str]]:
    """(son, sahifa matni): faqat katalogda asar biriktirilgan (tarjima) sahifalar, kolontitul va
    nashr ma'lumotlari qatorlarisiz, kichik harfda."""
    import collections
    import sqlite3

    manba = sqlite3.connect(jahon_indeks)
    qatorlar = manba.execute(
        "SELECT s.son, m.matn FROM sahifalar s JOIN matnlar m ON m.rowid = s.id WHERE s.muallif != ''").fetchall()
    manba.close()
    sonlar = collections.defaultdict(list)
    for son, sahifa in qatorlar:
        sonlar[son].append([qator.strip() for qator in str(sahifa).lower().split("\n")])
    natija = []
    for son, sahifalar in sonlar.items():
        takror = collections.Counter(qator for sahifa in sahifalar for qator in set(sahifa) if qator)
        for sahifa in sahifalar:
            toza = [qator for qator in sahifa
                    if qator and takror[qator] < SARLAVHA_TAKRORI and not NASHR_QATORI.search(qator)]
            natija.append((son, "\n".join(toza)))
    return natija


def jahon_qosh(jahon_indeks: Path = JAHON_INDEKS, baza: Path = NGRAMM_BAZA, xotira: str = "6GB") -> dict:
    """«Jahon adabiyoti» sanog'ini bazaga qo'shadi yoki yangilaydi: jahon — necha marta, jahon_sonlar —
    jurnalning nechta sonida (bitta asardagi ism yoki sarlavha tarjima izi emas)."""
    import duckdb
    import pyarrow as pa
    import pyarrow.parquet as pq

    jahon_fayl = baza.parent / "jahon_matn.parquet"
    sahifalar = jahon_matni(jahon_indeks)
    pq.write_table(pa.table({"son": [son for son, _ in sahifalar], "matn": [matn for _, matn in sahifalar]}),
                   jahon_fayl, compression="zstd")
    del sahifalar
    con = duckdb.connect(str(baza))
    con.execute(f"SET memory_limit='{xotira}'; SET preserve_insertion_order=false; SET enable_progress_bar=false")
    qismlar = []
    for uzunlik in (1, 2, 3):
        ifoda = " || ' ' || ".join(f"s[ii + {qadam}]" for qadam in range(uzunlik))
        qismlar.append(f"""
            SELECT ngramm, {uzunlik} AS uzunlik, count(*) AS jahon, count(DISTINCT son) AS jahon_sonlar FROM (
                SELECT son, unnest(list_transform(range(1, len(s) - {uzunlik - 2}), lambda ii: {ifoda})) AS ngramm
                FROM (SELECT son, regexp_extract_all(bolak, '{SOZ_ANDOZA}') AS s FROM (
                    SELECT son, unnest(regexp_split_to_array(matn, '{BOLAK_AJRATGICH}')) AS bolak
                    FROM '{jahon_fayl.as_posix()}'))
                WHERE len(s) >= {uzunlik}) GROUP BY ngramm""")
    con.execute("CREATE OR REPLACE TEMP TABLE jahon AS " + " UNION ALL ".join(qismlar))
    con.execute("""CREATE TABLE ngramm_yangi AS
        SELECT ngramm, uzunlik, coalesce(n.asl, 0) AS asl, coalesce(n.tarjima, 0) AS tarjima,
               coalesce(j.jahon, 0) AS jahon, coalesce(j.jahon_sonlar, 0) AS jahon_sonlar
        FROM (SELECT ngramm, uzunlik, asl, tarjima FROM ngramm WHERE asl > 0 OR tarjima > 0) n
        FULL OUTER JOIN jahon j USING (ngramm, uzunlik)""")
    con.execute("DROP TABLE ngramm")
    con.execute("ALTER TABLE ngramm_yangi RENAME TO ngramm")
    jami = con.execute("SELECT sum(jahon) FROM jahon WHERE uzunlik = 1").fetchall()[0][0]
    con.execute("DELETE FROM malumot WHERE kalit = 'jahon'")
    con.execute("INSERT INTO malumot VALUES ('jahon', ?)", [jami])
    con.execute("CHECKPOINT")
    sonlar = dict(con.execute("SELECT uzunlik, count(*) FROM ngramm GROUP BY uzunlik").fetchall())
    con.close()
    return {"sozlar": jami, "ngrammlar": sonlar}


class Ngramm:
    """Birikmalar sanog'iga tez so'rov."""

    def __init__(self, baza: Path = NGRAMM_BAZA):
        import duckdb

        self.con = duckdb.connect(str(baza), read_only=True)
        self.jami = dict(self.con.execute("SELECT kalit, qiymat FROM malumot").fetchall())
        self._kesh: dict[str, tuple[int, int, int, int, int]] = {}
        ustunlar = [qator[1] for qator in self.con.execute("PRAGMA table_info('ngramm')").fetchall()]
        self.kanon_ustuni = "kanon" if "kanon" in ustunlar else "0"

    def sana(self, birikmalar) -> dict[str, tuple[int, int, int, int, int]]:
        """birikma → (asl, tarjima, jahon, jahon_sonlar, kanon). Birikma kichik harfda, so'zlar bitta bo'shliq bilan.
        kanon — zamonaviy o'zbek nasri ustalarining asarlarida (qoidalar/kanon-mualliflar.md) necha marta.
        Jadvalda yo'q birikma (asl/tarjimada 3 martadan kam, Jahonda hech uchramagan) — nollar.
        Natijalar keshlanadi: kitob bo'yicha birikmalarni oldindan bitta so'rovda yuklash tez."""
        birikmalar = set(birikmalar)
        yangilar = sorted(birikma for birikma in birikmalar if birikma not in self._kesh)
        if yangilar:
            import pyarrow as pa
            self.con.register("sorov", pa.table({"ngramm": yangilar}))
            for qator in self.con.execute(
                    f"SELECT ngramm, asl, tarjima, jahon, jahon_sonlar, {self.kanon_ustuni} FROM ngramm SEMI JOIN sorov USING (ngramm)"
            ).fetchall():
                self._kesh[qator[0]] = tuple(qator[1:])
            for birikma in yangilar:
                self._kesh.setdefault(birikma, (0, 0, 0, 0, 0))
            self.con.unregister("sorov")
        return {birikma: self._kesh[birikma] for birikma in birikmalar}

    @property
    def kanon_bor(self) -> bool:
        return self.kanon_ustuni == "kanon"

    def nisbat(self, asl: int, jahon: int) -> float:
        """Jahon adabiyotida (tarjimalar) asl o'zbek nasriga nisbatan necha barobar ko'p (silliqlangan)."""
        return ((jahon + 0.5) / self.jami["jahon"]) / ((asl + 0.5) / self.jami["asl"])

    def tarjima_nisbati(self, asl: int, tarjima: int) -> float:
        """O'zbek korpusidagi tarjima kitoblarda asl nasrga nisbatan necha barobar ko'p."""
        return ((tarjima + 0.5) / self.jami["tarjima"]) / ((asl + 0.5) / self.jami["asl"])


def meyor_qur(adabiy: Path = ADABIY_PAPKA, hujjatlar: int = 200, har_biridan: int = 2000, manba_sql: str = "") -> dict:
    """O'zbek asl nasri me'yorlari (oqiluvchanlik ko'rsatkichlari): korpus/meyorlar.json.

    Tasodifiy nasriy asarlar (she'r emas: qatorda o'rtacha 10+ so'z), har biridan o'rtasidagi
    ~har_biridan so'z (muqova va so'zboshi tushmasligi uchun boshidan 5000 belgi tashlanadi)."""
    import json

    import duckdb

    from .korpus_ishora import Ishorachi
    from .oqiluvchanlik import MEYOR_FAYLI, MEYORLI, olchov

    # Tanlov filtrdan KEYIN olinadi (DuckDB'da USING SAMPLE jadvalning o'ziga qo'llanadi).
    manba_sql = manba_sql or (f"SELECT id, matn FROM '{adabiy.as_posix()}/*.parquet' "
                              "WHERE tur = 'asl' AND satr_soz BETWEEN 10 AND 400 AND sozlar > 20000")
    matnlar = duckdb.sql(f"SELECT matn FROM ({manba_sql}) USING SAMPLE {hujjatlar} ROWS (reservoir, 42)").fetchall()
    abzatslar = []
    for (matn,) in matnlar:
        sozlar = 0
        for abzats in matn[5000:].split("\n")[1:]:
            abzats = abzats.strip()
            if len(abzats) < 40 or abzats.startswith("#"):
                continue
            abzatslar.append(abzats)
            sozlar += len(abzats.split())
            if sozlar >= har_biridan:
                break
    olcham = olchov(abzatslar, Ishorachi(), kichik_harf=True)
    meyor = {kalit: round(qiymat, 2) for kalit, qiymat in olcham.items() if kalit in MEYORLI}
    meyor["manba"] = f"{len(matnlar)} ta {'kanon' if manba_sql and 'kanon' in manba_sql else 'asl'} asar, {olcham['sozlar']:,} so'z"
    MEYOR_FAYLI.write_text(json.dumps(meyor, ensure_ascii=False, indent=2), encoding="utf-8")
    return meyor
