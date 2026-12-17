"""Adim 34: ikinci veri setinin sekli (ana metinde Fig. 7). Yeni hesap yok: adim 32'nin duzeltilmis
ciktisindaki (sapma 1, ek kosullu) nokta tablosu ve sonuc.json cizilir.
(a) R/R0 - kapasite kaybi, hucre hucre; (b) sigma_b/sigma_w duzeylere gore, bootstrap araligi;
(c) Q' dilimlere gore, jackknife araligi.
Kullanim: python sekil_ikinci.py <sonuc klasoru> <sekil betikleri klasoru (ortak_sekil.py)> <cikti klasoru>
Adim 53 (JTAC bicimi): 34-Tek-makale-kurgusu/betik/sekil_ikinci.py kopyasi; yalniz bicim degisti (174 mm, yazi 8 pt,
eksen adlari Buyukluk/birim, panel basliklari kaldirildi, kayit ortak_sekil.kaydet ile). Veri ve hesap ayni.
(c) tik yazilarinda RMSE ile taban arasindaki " / " ayraci ", " oldu (bolu isaretiyle karismasin diye); sayilar ayni."""
import csv
import json
import math
import os
import sys

kl, ortak_kl, cikti = sys.argv[1:4]
sys.path.insert(0, ortak_kl)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import ortak_sekil as O  # noqa: E402

O.stil()
d = json.load(open(os.path.join(kl, "sonuc.json"), encoding="utf-8"))
ana = d["olcu"]["ana"]
with open(os.path.join(kl, "nokta_tablosu.csv"), encoding="utf-8") as f:
    N = [r for r in csv.DictReader(f) if r["olcu"] == "ana"]

DENEY = sorted({r["deney"] for r in N}, key=lambda s: float(s.replace(",", ".")))
assert len(DENEY) == 5, DENEY
ISARET = dict(zip(DENEY, ["o", "s", "^", "D", "v"]))
DENEY_AD = dict(zip(DENEY, ["0–30% SOC, 1C", "70–85% SOC, 1C", "85–100% SOC, 1C",
                            "0–100% SOC, drive cycle", "0–100% SOC, 1C"]))
MAVI = "#2a78d6"

fig, (a, b, c) = plt.subplots(1, 3, figsize=(O.W2, 96 * O.MM), gridspec_kw={"width_ratios": [1.5, 1.12, 1.05]})
fig.subplots_adjust(left=0.065, right=0.985, bottom=0.19, top=0.955, wspace=0.36)

hucre = {}
for r in N:
    if r["x"] in ("", "nan") or r["z"] in ("", "nan"):
        continue
    hucre.setdefault((r["deney"], r["hucre"], float(r["sicaklik"])), []).append((int(r["set"]), float(r["x"]), float(r["z"])))
for (dn, h, t), v in sorted(hucre.items()):
    v.sort()
    x = [100 * p[1] for p in v]
    y = [math.exp(p[2]) for p in v]
    a.plot(x, y, color=O.T_RENK[t], lw=0.6, alpha=0.75, marker=ISARET[dn], ms=3.2, mec="white", mew=0.3)
a.set_xlabel(O.X_KAYIP)
a.set_xticks(range(0, 51, 10))  # eski sekildeki tikler
a.set_ylabel("Resistance ratio " + O.RR0)
h1 = [Line2D([], [], color=O.T_RENK[t], marker="o", ls="-", lw=0.8, mec="white", mew=0.3, ms=4, label=f"{int(t)} °C")
      for t in (10.0, 25.0, 40.0)]
h2 = [Line2D([], [], color=O.IKINCIL, marker=ISARET[k], ls="", mec="white", mew=0.3, ms=4, label=DENEY_AD[k]) for k in DENEY]
a.legend(handles=h1 + h2, loc="upper left", handlelength=1.2, handletextpad=0.5, labelspacing=0.25, borderaxespad=0.2)
O.panel_etiket(a, "a", x=-0.12, y=1.0)

DUZ = ["0.05", "0.10", "0.15", "0.20", "0.25", "0.30"]
xs = [100 * float(L) for L in DUZ]
bek = [1 / math.sqrt(ana["A"]["duzey"][L]["nbar"]) for L in DUZ]
b.plot(xs, bek, color=O.IKINCIL, lw=0.7, ls=(0, (3, 2)), zorder=1)
cx = [100 * float(L) for L in DUZ if ana["A"]["duzey"][L]["cikarim"]]
cy = [ana["A"]["duzey"][L]["r"] for L in DUZ if ana["A"]["duzey"][L]["cikarim"]]
for L in DUZ:
    v = ana["A"]["duzey"][L]
    if v["cikarim"]:
        b.plot([100 * float(L)] * 2, v["r_boot"], color=MAVI, lw=1.0, zorder=2)
b.plot(cx, cy, color=MAVI, marker="s", ms=4.5, mec="white", mew=0.5, lw=1.4, zorder=3,
       label="SD of condition means / σw,\n95% interval")
bx = [100 * float(L) for L in DUZ if not ana["A"]["duzey"][L]["cikarim"]]
by = [ana["A"]["duzey"][L]["r"] for L in DUZ if not ana["A"]["duzey"][L]["cikarim"]]
b.plot(bx, by, color=MAVI, marker="s", ms=4.5, mfc="white", mec=MAVI, mew=0.9, ls="", zorder=3,
       label="fewer than 4 conditions\n(descriptive)")
for L in DUZ:
    v = ana["A"]["duzey"][L]
    ust = v["r_boot"][1] if v["cikarim"] else v["r"]
    b.text(100 * float(L), ust + 0.3, str(v["K"]), ha="center", va="bottom", fontsize=O.PT, color=O.IKINCIL)
b.set_xlabel(O.X_KAYIP)
b.set_ylabel("Between-to-within condition spread")
b.set_xlim(2, 33)
b.set_ylim(0, 16.5)
b.legend(loc="upper left", labelspacing=0.4, borderaxespad=0.2, handlelength=1.5, handletextpad=0.5)
O.panel_etiket(b, "b", x=-0.2, y=1.0)

DIL = list(ana["B"]["dilim"].keys())
assert len(DIL) == 3, DIL
AD = ["≤ 10%", "10–20%", "> 20%"]
c.axhline(1.0, color=O.IKINCIL, lw=0.7, ls=(0, (3, 2)), zorder=1)
c.axhline(1.25, color=O.IKINCIL, lw=0.5, ls=(0, (1, 2)), zorder=1)
for i, k in enumerate(DIL):
    v = ana["B"]["dilim"][k]
    c.plot([i, i], v["Qd_aralik"], color=MAVI, lw=1.0, zorder=2)
    c.plot([i], [v["Qd"]], color=MAVI, marker="s", ms=4.5, mec="white", mew=0.5, zorder=3)
c.set_yscale("log")
c.set_yticks([0.25, 0.5, 1, 2, 5, 10])
c.set_yticklabels(["0.25", "0.5", "1", "2", "5", "10"])
c.minorticks_off()
c.set_ylim(0.2, 22)
c.set_xlim(-0.5, 2.5)
c.set_xticks(range(3))
c.set_xticklabels([AD[i] + "\n" + f"{ana['B']['dilim'][k]['rmse']:.1f}, {ana['B']['dilim'][k]['Fd']:.1f}"
                   for i, k in enumerate(DIL)])
c.set_xlabel("Fade slice;\nRMSE, floor/% of $R$")
c.set_ylabel("Single-curve RMSE to floor ratio Q′")
O.panel_etiket(c, "c", x=-0.24, y=1.0)

O.kaydet(fig, cikti, "Sekil9")
print("yazildi:", os.path.join(cikti, "Sekil9.png"), "hucre", len(hucre), "nokta", sum(len(v) for v in hucre.values()))
