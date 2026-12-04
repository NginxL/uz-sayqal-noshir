"""Kanon: zamonaviy o'zbek nasri ustalarining asl asarlari — Bitikchining asosiy til mezoni.

Ro'yxat: qoidalar/kanon-mualliflar.md (tahririy qaror, nashriyot belgilaydi). Korpusdagi asl
hujjatlar ichidan muallif qatori (byline) shu ro'yxatdagi muallif bo'lganlari olinadi; muallif
HAQIDAGI kitoblar (tadqiqot, xotira, darslik) chiqariladi.

Natija:
    korpus/kanon/*.parquet      tanlangan asarlar (id, muallif, sozlar, matn)
    ngramm.duckdb → ngramm.kanon ustuni (1–3 so'zli birikmalar kanonda necha marta)
    birikma_lugat               kanondan (kanon ≥ 5)
    gaplar.sqlite               misol gaplar faqat kanondan
    meyorlar.json               o'zbek nasri me'yorlari kanondan
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from .ozbek_korpus import ADABIY_PAPKA, BOLAK_AJRATGICH, NGRAMM_BAZA, SOZ_ANDOZA, _ngramm_sql

ILDIZ = Path(__file__).resolve().parent.parent
KANON_ROYXATI = ILDIZ / "qoidalar" / "kanon-mualliflar.md"
KANON_PAPKA = ILDIZ / "korpus" / "kanon"
BYLINE_UZUNLIGI = 160      # muallif nomi asar boshida shu oraliqda bo'lsin
# Boshida shular bo'lsa — muallif haqidagi kitob, asar emas.
HAQIDA = re.compile(r"haqida|ijodi\b|hayoti va|xotiralar|tadqiq|adabiyotshunos|monografiya|darslik|oʻquv qoʻllanma|"
                    r"maqolalar|tanqid|portret|saboqlari|dunyosi\b|ijodiy")


def mualliflar(royxat: Path = KANON_ROYXATI) -> list[str]:
    natija = []
    for qator in royxat.read_text(encoding="utf-8-sig").split("\n"):
        qator = qator.strip()
        if qator and not qator.startswith("#"):
            natija.append(qator.lower())
    return natija


def _izlar(matn: str) -> set[int]:
    """Matn izi: so'z 5-liklari xeshlaridan har 8-tasi (xesh bo'yicha izchil tanlov) — ikki matn bir xil
    parchalarni o'z ichiga olsa, bir xil izlar chiqadi; nashr farqlari (imlo, bo'linish) kam ta'sir qiladi."""
    sozlar = re.findall(r"[a-zʻʼ]+", matn)
    return {xesh for xesh in (hash(" ".join(sozlar[k:k + 5])) for k in range(max(len(sozlar) - 5, 0))) if xesh % 8 == 0}


def takrorlarni_ol(hujjatlar: list[dict], chegara: float = 0.5) -> tuple[list[dict], int]:
    """Bir muallifning qayta nashrlari va to'plamlari: kichik hujjat izlarining yarmidan ko'pi katta
    (saqlangan) hujjatda bo'lsa — takror, chiqariladi. Kattasidan boshlanadi (to'plam qoladi)."""
    hujjatlar = sorted(hujjatlar, key=lambda h: -h["sozlar"])
    izlar = [_izlar(h["matn"]) for h in hujjatlar]
    qoldi, tashlandi = [], 0
    for k, hujjat in enumerate(hujjatlar):
        takror = False
        for j in qoldi:
            if hujjat["muallif"] != hujjatlar[j]["muallif"] or not izlar[k]:
                continue
            if len(izlar[k] & izlar[j]) / len(izlar[k]) > chegara:
                takror = True
                break
        if takror:
            tashlandi += 1
        else:
            qoldi.append(k)
    return [hujjatlar[k] for k in qoldi], tashlandi


def kanon_qur(adabiy: Path = ADABIY_PAPKA, chiqish: Path = KANON_PAPKA, royxat: Path = KANON_ROYXATI) -> dict:
    """Asl hujjatlardan kanon mualliflarining asarlarini ajratib korpus/kanon ga yozadi
    (muallif haqidagi kitoblar va qayta nashrlar chiqariladi)."""
    import duckdb
    import pyarrow as pa
    import pyarrow.parquet as pq

    nomlar = mualliflar(royxat)
    chiqish.mkdir(parents=True, exist_ok=True)
    for eski in chiqish.glob("*.parquet"):
        eski.unlink()
    con = duckdb.connect()
    con.execute("SET enable_progress_bar=false")
    chiqarildi = 0
    hujjatlar: list[dict] = []
    for fayl in sorted(adabiy.glob("*.parquet")):
        qatorlar = con.execute(
            f"SELECT id, sozlar, matn FROM '{fayl.as_posix()}' WHERE tur = 'asl' AND satr_soz BETWEEN 5 AND 400").fetchall()
        for id_, sozlar, matn in qatorlar:
            bosh = matn[:BYLINE_UZUNLIGI]
            muallif = next((nom for nom in nomlar if nom in bosh), None)
            if not muallif:
                continue
            if HAQIDA.search(matn[:400]):
                chiqarildi += 1
                continue
            hujjatlar.append({"id": id_, "muallif": muallif, "sozlar": sozlar, "matn": matn})
    hujjatlar, takror = takrorlarni_ol(hujjatlar)
    sanoq: dict[str, list[int]] = {nom: [0, 0] for nom in nomlar}
    for hujjat in hujjatlar:
        sanoq[hujjat["muallif"]][0] += 1
        sanoq[hujjat["muallif"]][1] += hujjat["sozlar"]
    for bosh in range(0, len(hujjatlar), 150):
        qism = hujjatlar[bosh:bosh + 150]
        pq.write_table(pa.table({kalit: [h[kalit] for h in qism] for kalit in ("id", "muallif", "sozlar", "matn")}),
                       chiqish / f"{bosh // 150:03d}.parquet", compression="zstd")
    return {"mualliflar": {nom: tuple(qiymat) for nom, qiymat in sanoq.items() if qiymat[0]},
            "hujjat": len(hujjatlar), "soz": sum(h["sozlar"] for h in hujjatlar),
            "haqida_chiqarildi": chiqarildi, "takror_chiqarildi": takror}


def kanon_ngramm(kanon: Path = KANON_PAPKA, baza: Path = NGRAMM_BAZA, xotira: str = "6GB") -> dict:
    """ngramm jadvaliga `kanon` ustuni: 1–3 so'zli birikmalar kanonda necha marta."""
    import duckdb

    con = duckdb.connect(str(baza))
    con.execute(f"SET memory_limit='{xotira}'; SET preserve_insertion_order=false; SET enable_progress_bar=false")
    boshlandi = time.time()
    fayllar = sorted(kanon.glob("*.parquet"))
    for uzunlik in (1, 2, 3):
        con.execute("CREATE OR REPLACE TEMP TABLE qism (ngramm VARCHAR, son BIGINT)")
        for fayl in fayllar:
            manba_sql = "SELECT matn FROM '" + fayl.as_posix() + "'"
            con.execute("INSERT INTO qism " + _ngramm_sql(manba_sql, uzunlik))
        con.execute(f"CREATE OR REPLACE TEMP TABLE kanon_{uzunlik} AS SELECT ngramm, sum(son) AS son FROM qism GROUP BY ngramm")
        con.execute("DROP TABLE qism")
        print(f"kanon {uzunlik}-gramm ({time.time() - boshlandi:.0f} s)", flush=True)
    con.execute("CREATE OR REPLACE TEMP TABLE kanon_hamma AS "
                "SELECT ngramm, 1 AS uzunlik, son FROM kanon_1 UNION ALL "
                "SELECT ngramm, 2, son FROM kanon_2 UNION ALL SELECT ngramm, 3, son FROM kanon_3")
    ustunlar = [qator[1] for qator in con.execute("PRAGMA table_info('ngramm')").fetchall()]
    if "kanon" in ustunlar:
        con.execute("ALTER TABLE ngramm DROP COLUMN kanon")
    # Kanon birikmalari ngramm da bo'lmasligi mumkin (asl ≥ 3 filtri) — ularni ham qo'shamiz.
    con.execute("""CREATE TABLE ngramm_yangi AS
        SELECT coalesce(n.ngramm, k.ngramm) AS ngramm, coalesce(n.uzunlik, k.uzunlik) AS uzunlik,
               coalesce(n.asl, 0) AS asl, coalesce(n.tarjima, 0) AS tarjima,
               coalesce(n.jahon, 0) AS jahon, coalesce(n.jahon_sonlar, 0) AS jahon_sonlar,
               coalesce(k.son, 0) AS kanon
        FROM ngramm n FULL OUTER JOIN kanon_hamma k ON n.ngramm = k.ngramm AND n.uzunlik = k.uzunlik""")
    con.execute("DROP TABLE ngramm")
    con.execute("ALTER TABLE ngramm_yangi RENAME TO ngramm")
    jami = con.execute("SELECT sum(son) FROM kanon_1").fetchall()[0][0]
    con.execute("DELETE FROM malumot WHERE kalit = 'kanon'")
    con.execute("INSERT INTO malumot VALUES ('kanon', ?)", [jami])
    # birikma_lugat endi kanondan
    con.execute("DROP TABLE IF EXISTS birikma_lugat")
    con.execute("""CREATE TABLE birikma_lugat AS
        SELECT soz, substr(soz, 1, 6) AS ozak, ngramm, kanon AS asl FROM (
            SELECT unnest(string_split(ngramm, ' ')) AS soz, ngramm, kanon
            FROM ngramm WHERE uzunlik = 2 AND kanon >= 5)""")
    con.execute("CHECKPOINT")
    con.close()
    return {"kanon_sozlar": jami, "vaqt": round(time.time() - boshlandi)}
