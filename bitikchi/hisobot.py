"""Muharrir uchun HTML hisobot: so'zma-so'z diff, ogohlantirishlar, qaror tugmalari."""

import difflib
import html
import json
import re
from pathlib import Path

from .kirish import hammasini_yukla
from .tekshiruv import tekshir
from .turlar import guruh, tur_nomi
from .uslublar import USLUBLAR

TOKEN = re.compile(r"\s+|[\w‘’ʻʼ'-]+|[^\w\s]")


def diff_html(eski: str, yangi: str) -> tuple[str, str]:
    """(eski matn — o'chirilganlar belgilangan, yangi matn — qo'shilganlar belgilangan)."""
    a_tok, b_tok = TOKEN.findall(eski), TOKEN.findall(yangi)
    sm = difflib.SequenceMatcher(None, a_tok, b_tok, autojunk=False)
    chap, ong = [], []
    for amal, i1, i2, j1, j2 in sm.get_opcodes():
        eski_qism = html.escape("".join(a_tok[i1:i2]))
        yangi_qism = html.escape("".join(b_tok[j1:j2]))
        if amal == "equal":
            chap.append(eski_qism)
            ong.append(yangi_qism)
            continue
        if eski_qism:
            chap.append(f"<del>{eski_qism}</del>")
        if yangi_qism:
            ong.append(f"<ins>{yangi_qism}</ins>")
    return "".join(chap), "".join(ong)


def _ozgarish(ozg: dict) -> dict:
    natija = {kalit: html.escape(ozg.get(kalit, "")) for kalit in ("oldin", "keyin", "sabab")}
    natija["tur"] = html.escape(tur_nomi(ozg.get("tur", "")) or ozg.get("tur", ""))
    natija["guruh"] = guruh(ozg.get("tur", ""))
    return natija


def _dalilchi_yukla(korpus_yoli: Path | None, muzlatilgan: list[str] = ()):
    """Korpus indeksi bo'lsa — Dalilchi, bo'lmasa None (hisobot korpussiz chiqadi)."""
    from .korpus import STANDART_INDEKS, Korpus
    from .korpus_dalil import Dalilchi
    from .ozbek_korpus import NGRAMM_BAZA
    if NGRAMM_BAZA.exists():
        from .korpus_ishora import Ishorachi
        return Dalilchi(ishorachi=Ishorachi(), muzlatilgan=muzlatilgan)
    yol = korpus_yoli or STANDART_INDEKS
    if not yol.exists():
        print(f"  Korpus indeksi yo'q ({yol}) — korpus dalillarisiz. Qurish: bitikchi.py korpus-qur")
        return None
    return Dalilchi(Korpus(yol), muzlatilgan=muzlatilgan)


def _dalil(joy: dict) -> dict:
    return {
        "eski": html.escape(joy["eski"]), "yangi": html.escape(joy["yangi"]),
        "eski_soni": joy["eski_soni"], "yangi_soni": joy["yangi_soni"],
        "eski_asl": joy.get("eski_asl"), "yangi_asl": joy.get("yangi_asl"),
        "tarjima_izi": joy.get("tarjima_izi", 0),
        "shubha": joy["shubha"], "sodiqlik": joy["sodiqlik"],
    }


def hisobot_yarat(ish: Path, korpus: bool = True, korpus_yoli: Path | None = None) -> Path:
    sozlamalar, bandlar, natijalar = hammasini_yukla(ish)
    glossariy = sozlamalar.get("glossariy", [])
    dalilchi = _dalilchi_yukla(korpus_yoli, [g["tarjima"] for g in glossariy]) if korpus else None
    if dalilchi:
        dalilchi.oldindan_yukla(
            (band["tarjima"], natijalar[band["id"]].get("taklif", ""), natijalar[band["id"]].get("ozgarishlar", []))
            for band in bandlar if band["id"] in natijalar)
    from . import xarita as xarita_moduli
    xarita = xarita_moduli.yukla(ish)
    darvoza = None
    if dalilchi and dalilchi.ishorachi:
        from .korpus_ishora import Darvoza
        darvoza = Darvoza(dalilchi.ishorachi.ngramm, [g["tarjima"] for g in glossariy])
        darvoza.oldindan_yukla([band["tarjima"] for band in bandlar]
                               + [natijalar[band["id"]].get("taklif", "") for band in bandlar if band["id"] in natijalar])
    kartalar, ogohli, kutilgan, korpus_ogoh, darvoza_otmadi = [], 0, 0, 0, 0
    for band in bandlar:
        n = natijalar.get(band["id"])
        if n is None:
            kutilgan += 1
            continue
        ogoh = tekshir(band, n, glossariy, sozlamalar["daraja"])
        ogoh += xarita_moduli.tekshir(band["tarjima"], n.get("taklif", ""), xarita)
        if darvoza:
            hukm = darvoza.tekshir(band["tarjima"], n.get("taklif", ""))
            if not hukm["otdi"]:
                ogoh.append(hukm["izoh"])
                darvoza_otmadi += 1
        dalillar = []
        if dalilchi:
            dalillar, korpus_ogohlari = dalilchi.tekshir(band["tarjima"], n.get("taklif", ""), n.get("ozgarishlar", []))
            ogoh += korpus_ogohlari
            korpus_ogoh += len(korpus_ogohlari)
        ogohli += bool(ogoh)
        eski, yangi = diff_html(band["tarjima"], n.get("taklif", ""))
        kartalar.append({
            "id": band["id"],
            "asl": html.escape(band["asl"]),
            "eski": eski,
            "yangi": yangi,
            "taklif": n.get("taklif", ""),
            "ozgarmagan": band["tarjima"].strip() == (n.get("taklif") or "").strip(),
            "sodiqlik": n.get("sodiqlik", ""),
            "izoh": html.escape(n.get("izoh", "")),
            "ozgarishlar": [_ozgarish(o) for o in n.get("ozgarishlar", [])],
            "ogoh": [html.escape(o) for o in ogoh],
            "dalillar": [_dalil(joy) for joy in dalillar],
        })

    malumot = {
        "kitob": sozlamalar["kitob"],
        "uslub": USLUBLAR[sozlamalar["uslub"]]["nomi"],
        "daraja": sozlamalar["daraja"],
        "jami": len(bandlar),
        "kutilgan": kutilgan,
        "kartalar": kartalar,
    }
    js_malumot = json.dumps(malumot, ensure_ascii=False).replace("</", "<\\/")
    sahifa = SHABLON.replace("__MALUMOT__", js_malumot).replace("__SARLAVHA__", html.escape(sozlamalar["kitob"]))
    yol = ish / "hisobot.html"
    yol.write_text(sahifa, encoding="utf-8")
    print(f"Hisobot: {yol}")
    print(f"  {len(kartalar)} abzats tayyor, {kutilgan} tasi hali qayta yozilmagan, {ogohli} tasida ogohlantirish.")
    if dalilchi:
        print(f"  Korpus: {korpus_ogoh} ta ogohlantirish (uslub tuzatishi korpusga zid yoki yangi gʻaliz birikma).")
    if darvoza:
        print(f"  Korpus darvozasi: {darvoza_otmadi} ta taklif oʻtmadi (oʻzbek nasriga yaqinlashmagan).")
    if xarita:
        takliflar = [(natijalar.get(band["id"]) or {}).get("taklif") or band["tarjima"] for band in bandlar]
        for asl, shakllar in xarita_moduli.hisob(takliflar, xarita):
            print(f"  Leytmotiv «{asl}»: " + ", ".join(f"{shakl} {soni}" for shakl, soni in shakllar.items()))
    return yol


SHABLON = r"""<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bitikchi — __SARLAVHA__</title>
<style>
  :root { --qogoz:#fbfaf7; --siyoh:#1f2328; --kul:#6a6f76; --chiziq:#e4e1da;
          --yashil:#1f7a4d; --yashil-fon:#e3f4ea; --qizil:#b42318; --qizil-fon:#fde8e6;
          --sariq:#8a5a00; --sariq-fon:#fff4d6; --kok:#1d4ed8; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--qogoz); color:var(--siyoh);
         font: 15px/1.5 system-ui, "Segoe UI", sans-serif; }
  header { position: sticky; top:0; z-index:10; background:#fff; border-bottom:1px solid var(--chiziq);
           padding:12px 24px; display:flex; flex-wrap:wrap; gap:12px 24px; align-items:center; }
  header h1 { font-size:17px; margin:0; }
  .meta { color:var(--kul); font-size:13px; }
  .hisob { display:flex; gap:12px; font-size:13px; }
  .hisob b { font-variant-numeric: tabular-nums; }
  .filtr button, .amallar button, #saqla { font:inherit; font-size:13px; border:1px solid var(--chiziq);
           background:#fff; border-radius:6px; padding:5px 10px; cursor:pointer; }
  .filtr button.faol { background:var(--siyoh); color:#fff; border-color:var(--siyoh); }
  #saqla { background:var(--kok); color:#fff; border-color:var(--kok); margin-left:auto; }
  main { max-width:1100px; margin:0 auto; padding:24px; }
  .karta { background:#fff; border:1px solid var(--chiziq); border-radius:10px; margin-bottom:18px; overflow:hidden; }
  .karta.qabul { border-left:4px solid var(--yashil); }
  .karta.rad { border-left:4px solid var(--kul); opacity:.75; }
  .karta.tahrir { border-left:4px solid var(--kok); }
  .bosh { display:flex; gap:10px; align-items:center; padding:10px 16px; border-bottom:1px solid var(--chiziq); }
  .bosh .raqam { font-weight:600; }
  .nishon { font-size:12px; border-radius:999px; padding:2px 8px; }
  .toliq { background:var(--yashil-fon); color:var(--yashil); }
  .qisman { background:var(--sariq-fon); color:var(--sariq); }
  .shubhali { background:var(--qizil-fon); color:var(--qizil); }
  .ozgarmagan { background:#eef0f3; color:var(--kul); }
  .ogoh { margin:0; padding:8px 16px; background:var(--sariq-fon); color:var(--sariq); font-size:13px; list-style:none; }
  .ogoh li::before { content:"⚠ "; }
  .asl { padding:10px 16px; color:var(--kul); font-size:13.5px; border-bottom:1px dashed var(--chiziq); }
  .juft { display:grid; grid-template-columns:1fr 1fr; }
  .ustun { padding:12px 16px; font-family: Georgia, "Times New Roman", serif; font-size:16px; line-height:1.65; }
  .ustun + .ustun { border-left:1px solid var(--chiziq); }
  .ustun h3 { font: 600 11px/1 system-ui, sans-serif; letter-spacing:.06em; text-transform:uppercase; color:var(--kul); margin:0 0 8px; }
  del { background:var(--qizil-fon); color:var(--qizil); text-decoration: line-through; }
  ins { background:var(--yashil-fon); color:var(--yashil); text-decoration:none; }
  .tahrir-maydon { width:100%; min-height:120px; font:inherit; border:1px solid var(--kok); border-radius:6px; padding:8px; }
  details { padding:0 16px 10px; font-size:13.5px; }
  details summary { cursor:pointer; color:var(--kul); padding:6px 0; }
  details table { border-collapse:collapse; width:100%; }
  details td { border-top:1px solid var(--chiziq); padding:5px 8px 5px 0; vertical-align:top; }
  .izoh { padding:0 16px 10px; font-size:13.5px; color:var(--sariq); }
  details.korpus th { text-align:left; font-weight:600; color:var(--kul); font-size:12px; padding:4px 8px 4px 0; }
  details.korpus td.son { font-variant-numeric: tabular-nums; text-align:right; padding-right:16px; }
  details.korpus td.izohcha { color:var(--kul); font-size:12px; }
  span.tur { font-size:11.5px; border-radius:4px; padding:1px 6px; white-space:nowrap; }
  span.tur.majburiy { background:var(--qizil-fon); color:var(--qizil); }
  span.tur.uslub { background:#eef0f3; color:var(--kul); }
  details.korpus tr.shubha td { background:var(--sariq-fon); color:var(--sariq); }
  .amallar { display:flex; gap:8px; padding:10px 16px; border-top:1px solid var(--chiziq); background:#fcfcfb; }
  .amallar button.tanlangan { background:var(--siyoh); color:#fff; border-color:var(--siyoh); }
  .bosh-xabar { color:var(--kul); text-align:center; padding:40px; }
  @media (max-width:760px) { .juft { grid-template-columns:1fr; } .ustun + .ustun { border-left:0; border-top:1px solid var(--chiziq); } }
</style>
</head>
<body>
<header>
  <h1 id="sarlavha"></h1>
  <span class="meta" id="meta"></span>
  <div class="hisob" id="hisob"></div>
  <div class="filtr" id="filtr">
    <button data-f="hammasi" class="faol">Hammasi</button>
    <button data-f="ogoh">Ogohlantirishli</button>
    <button data-f="qolgan">Qaror qilinmagan</button>
  </div>
  <button id="saqla">Qarorlarni saqlash</button>
</header>
<main id="royxat"></main>
<script>
const M = __MALUMOT__;
const KALIT = "bitikchi-qarorlar-" + M.kitob;
const qarorlar = JSON.parse(localStorage.getItem(KALIT) || "{}");
let filtr = "hammasi";
const SODIQLIK = { toliq: "Asliyatga to'liq sodiq", qisman: "Qisman sodiq", shubhali: "Shubhali" };
const HTML_BELGI = { "&": "&amp;", "<": "&lt;", ">": "&gt;" };

document.getElementById("sarlavha").textContent = M.kitob;
document.getElementById("meta").textContent =
  `Uslub: ${M.uslub} · daraja: ${M.daraja} · ${M.kartalar.length}/${M.jami} abzats` +
  (M.kutilgan ? ` · ${M.kutilgan} tasi hali qayta yozilmagan` : "");

function saqlaMahalliy() { localStorage.setItem(KALIT, JSON.stringify(qarorlar)); hisobla(); }

function hisobla() {
  const sana = { qabul: 0, rad: 0, tahrir: 0 };
  for (const qr of Object.values(qarorlar)) sana[qr.qaror]++;
  // O'zgarishsiz abzatslarga qaror kerak emas (faqat ixtiyoriy Tahrir): «Qolgan» — taklifli abzatslar orasidan.
  const qolgan = M.kartalar.filter(kr => !kr.ozgarmagan && !qarorlar[kr.id]).length;
  document.getElementById("hisob").innerHTML =
    `<span>Qabul: <b>${sana.qabul}</b></span><span>Tahrir: <b>${sana.tahrir}</b></span>` +
    `<span>Rad: <b>${sana.rad}</b></span><span>Qolgan: <b>${qolgan}</b></span>`;
}

function karta(kr) {
  const qr = qarorlar[kr.id];
  const el = document.createElement("section");
  el.className = "karta" + (qr ? " " + qr.qaror : "");
  el.id = "a" + kr.id;
  const nishon = kr.ozgarmagan
    ? `<span class="nishon ozgarmagan">O'zgarishsiz</span>`
    : `<span class="nishon ${kr.sodiqlik}">${SODIQLIK[kr.sodiqlik] || kr.sodiqlik}</span>`;
  const ogoh = kr.ogoh.length ? `<ul class="ogoh">${kr.ogoh.map(o => `<li>${o}</li>`).join("")}</ul>` : "";
  const ozg = kr.ozgarishlar.length
    ? `<details><summary>O'zgarishlar va sabablari (${kr.ozgarishlar.length})</summary><table>` +
      kr.ozgarishlar.map(o => `<tr><td><del>${o.oldin}</del></td><td><ins>${o.keyin}</ins></td>` +
        `<td>${o.tur ? `<span class="tur ${o.guruh}">${o.tur}</span>` : ""}</td><td>${o.sabab}</td></tr>`).join("") +
      `</table></details>` : "";
  const izoh = kr.izoh ? `<div class="izoh">Izoh: ${kr.izoh}</div>` : "";
  const dalil = (kr.dalillar || []).length
    ? (kr.dalillar[0].eski_asl === null || kr.dalillar[0].eski_asl === undefined
      ? `<details class="korpus"><summary>Jahon adabiyotida (${kr.dalillar.length} ibora)</summary><table>` +
        `<tr><th>Tarjimada</th><th>marta</th><th>Taklifda</th><th>marta</th><th></th></tr>` +
        kr.dalillar.map(d => `<tr class="${d.shubha ? "shubha" : ""}"><td>${d.eski}</td><td class="son">${d.eski_soni}</td>` +
          `<td>${d.yangi}</td><td class="son">${d.yangi_soni}</td>` +
          `<td class="izohcha">${d.shubha ? "⚠ korpusga zid" : (d.sodiqlik ? "majburiy tuzatish" : "")}</td></tr>`).join("")
      : `<details class="korpus"><summary>Korpusda (${kr.dalillar.length} ibora): oʻzbek nasri / Jahon adabiyoti</summary><table>` +
        `<tr><th>Tarjimada</th><th>nasr</th><th>Jahon</th><th>Taklifda</th><th>nasr</th><th>Jahon</th><th></th></tr>` +
        kr.dalillar.map(d => `<tr class="${d.shubha ? "shubha" : ""}"><td>${d.eski}</td><td class="son">${d.eski_asl}</td>` +
          `<td class="son">${d.eski_soni}</td><td>${d.yangi}</td><td class="son">${d.yangi_asl}</td><td class="son">${d.yangi_soni}</td>` +
          `<td class="izohcha">${d.shubha ? "⚠ oʻzbek nasriga zid" : (d.tarjima_izi ? `tarjima izi ×${d.tarjima_izi}` : (d.sodiqlik ? "majburiy tuzatish" : ""))}</td></tr>`).join("")) +
      `</table></details>` : "";
  const tahrirda = qr && qr.qaror === "tahrir";
  const ong = tahrirda
    ? `<textarea class="tahrir-maydon">${qr.matn.replace(/[&<>]/g, belgi => HTML_BELGI[belgi])}</textarea>`
    : kr.yangi;
  el.innerHTML = `
    <div class="bosh"><span class="raqam">${kr.id}-abzats</span>${nishon}</div>
    ${ogoh}
    <div class="asl">${kr.asl}</div>
    <div class="juft">
      <div class="ustun"><h3>Tarjima</h3>${kr.eski}</div>
      <div class="ustun"><h3>Taklif</h3><div class="ong">${ong}</div></div>
    </div>
    ${izoh}${ozg}${dalil}
    <div class="amallar">${kr.ozgarmagan
      ? `<button data-q="tahrir" class="${tahrirda ? "tanlangan" : ""}">✎ Tahrir</button>`
      : `<button data-q="qabul" class="${qr && qr.qaror === "qabul" ? "tanlangan" : ""}">✓ Qabul</button>
      <button data-q="tahrir" class="${tahrirda ? "tanlangan" : ""}">✎ Tahrir</button>
      <button data-q="rad" class="${qr && qr.qaror === "rad" ? "tanlangan" : ""}">✗ Rad (tarjima qoladi)</button>`}
    </div>`;
  el.querySelectorAll(".amallar button").forEach(tugma => tugma.onclick = () => {
    const tur = tugma.dataset.q;
    if (qr && qr.qaror === tur) delete qarorlar[kr.id];
    else qarorlar[kr.id] = { qaror: tur, matn: tur === "tahrir" ? (qr && qr.matn) || kr.taklif : "" };
    saqlaMahalliy(); el.replaceWith(karta(kr));
  });
  const maydon = el.querySelector(".tahrir-maydon");
  if (maydon) maydon.oninput = () => { qarorlar[kr.id].matn = maydon.value; saqlaMahalliy(); };
  return el;
}

function chiz() {
  const joy = document.getElementById("royxat");
  joy.innerHTML = "";
  const royxat = M.kartalar.filter(kr =>
    filtr === "hammasi" || (filtr === "ogoh" && kr.ogoh.length) || (filtr === "qolgan" && !qarorlar[kr.id]));
  if (!royxat.length) joy.innerHTML = `<p class="bosh-xabar">Bu filtr bo'yicha abzats yo'q.</p>`;
  royxat.forEach(kr => joy.appendChild(karta(kr)));
  hisobla();
}

document.querySelectorAll("#filtr button").forEach(tugma => tugma.onclick = () => {
  document.querySelectorAll("#filtr button").forEach(t => t.classList.remove("faol"));
  tugma.classList.add("faol"); filtr = tugma.dataset.f; chiz();
});

document.getElementById("saqla").onclick = () => {
  const fayl = new Blob([JSON.stringify(qarorlar, null, 2)], { type: "application/json" });
  const havola = document.createElement("a");
  havola.href = URL.createObjectURL(fayl);
  havola.download = "qarorlar.json";
  havola.click();
};

chiz();
</script>
</body>
</html>
"""
