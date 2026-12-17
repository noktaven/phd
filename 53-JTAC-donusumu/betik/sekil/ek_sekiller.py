"""Ek şekiller (S1–S3).

Kullanım: ek_sekiller.py <kit_cu_R.csv> <sekil_gozlem_noktalari.csv> <plan denetimi egitim_R0_sigma.csv> <cikti>
S1: kayıtlı r_ref_1s sütunu ile ham sinyalden hesaplanan 100 ms ve 1 s direnç (SOC %50, bütün CU'lar).
S2: erken düşüş türe göre: (a) x ≤ %5'te hücre başına en küçük ln(R/R0); (b) ikinci CU'da R/R0.
S3: R0 tanımına göre koşul ortalamalarının SD'si / σw (plan denetimi, dört tanım).
Yalnız betimsel özet (ortanca, yüzdelik); uydurma yok.
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/ek_sekiller.py kopyası; yalnız biçim değişti (S1, S2 174 mm,
S3 84 mm; yazı 8 pt; eksen adları Büyüklük/birim). Veri ve hesap aynı.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import ortak_sekil as O  # noqa: E402

cu_yol, goz_yol, r0_yol, cikti = sys.argv[1:5]
O.stil()
m = O.Manifest("EkS1-S3", __file__, [cu_yol, goz_yol, r0_yol])
TUR_AD = {"takvim": "Calendar", "cevrim": "Cycling", "WLTC": "WLTC"}

# ---------------- S1
cu = pd.read_csv(cu_yol)
s = cu[(cu.soc == 50)].dropna(subset=["r_ref_1s_kayit", "R_100ms", "R_1s"])
oran1 = s.r_ref_1s_kayit / s.R_1s
fark100 = (s.r_ref_1s_kayit - s.R_100ms).abs()
fig, (a, b) = plt.subplots(1, 2, figsize=(O.W15, 68 * O.MM))
fig.subplots_adjust(left=0.08, right=0.985, bottom=0.16, top=0.93, wspace=0.28)
lim = [s[["R_100ms", "R_1s", "r_ref_1s_kayit"]].min().min() * 0.97, s[["R_100ms", "R_1s"]].max().max() * 1.02]
a.plot(lim, lim, color=O.IZGARA, lw=0.8, zorder=1)
a.plot(s.R_1s, s.r_ref_1s_kayit, ls="", marker="o", ms=1.6, mew=0, alpha=0.5, color="#eb6834",
       label="vs raw 0–1 s", zorder=2)
a.plot(s.R_100ms, s.r_ref_1s_kayit, ls="", marker="o", ms=1.6, mew=0, alpha=0.5, color="#2a78d6",
       label="vs raw 0–100 ms", zorder=3)
a.set_xlim(lim)
a.set_ylim(lim)
a.set_xlabel("Resistance from raw samples/mΩ")
a.set_ylabel("Stored r_ref_1s/mΩ")
a.legend(loc="upper left", markerscale=3)
O.panel_etiket(a, "a", x=-0.2, y=1.0)
b.hist(oran1, bins=60, color="#eb6834", alpha=0.85, lw=0)
med = float(np.median(oran1))
b.axvline(med, color=O.MUREKKEP, lw=0.8)
b.text(med - 0.005, b.get_ylim()[1] * 0.95, f"median {med:.3f} ", fontsize=O.PT, va="top", ha="right")
b.set_xlabel("Ratio of stored r_ref_1s to raw 0–1 s resistance")
b.set_ylabel("Measurements at 50% SOC")
O.panel_etiket(b, "b", x=-0.2, y=1.0)
O.kaydet(fig, cikti, "EkS1")
m.ekle("S1: ölçüm sayısı (SOC 50)", len(s), cu_yol, "soc=50, üç sütun dolu")
m.ekle("S1: r_ref_1s/R_1s ortanca", med, cu_yol, "soc=50, r_ref_1s_kayit/R_1s")
m.ekle("S1: oran p5", float(np.percentile(oran1, 5)), cu_yol, "soc=50")
m.ekle("S1: oran p95", float(np.percentile(oran1, 95)), cu_yol, "soc=50")
m.ekle("S1: |r_ref_1s − R_100ms| en çok (mΩ)", float(fark100.max()), cu_yol, "soc=50")

# ---------------- S2
g = pd.read_csv(goz_yol)
erken = g[g.x <= 0.05].groupby("hucre").agg(tur=("tur", "first"), T=("T", "first"), zmin=("z", "min")).reset_index()
cu1 = g.sort_values(["hucre", "cu"]).groupby("hucre").nth(1)[["hucre", "tur", "T", "RR0"]]
fig, (a, b) = plt.subplots(1, 2, figsize=(O.W15, 68 * O.MM))
fig.subplots_adjust(left=0.08, right=0.985, bottom=0.1, top=0.93, wspace=0.28)
rng = np.random.default_rng(0)  # yalnız noktaların yatay dağıtımı için
for ax, df, col, ylab in [(a, erken, "zmin", "Minimum ln(" + O.RR0 + ") at $x$ ≤ 5%"),
                          (b, cu1, "RR0", O.RR0 + " at the second check-up")]:
    for i, tur in enumerate(["takvim", "cevrim", "WLTC"]):
        d = df[df.tur == tur]
        xx = i + rng.uniform(-0.22, 0.22, len(d))
        ax.scatter(xx, d[col], s=6, c=[O.T_RENK[float(t)] for t in d["T"]], linewidths=0, alpha=0.85)
        md = float(d[col].median())
        ax.plot([i - 0.3, i + 0.3], [md, md], color=O.MUREKKEP, lw=1.2)
        ax.text(i + 0.32, md, f"{md:.3f}", fontsize=O.PT, va="center")
        m.ekle(f"S2: {col} ortanca, {tur}", md, goz_yol, f"tur={tur}, {col} (hücre başına)")
    ax.axhline(0 if col == "zmin" else 1, color=O.IZGARA, lw=0.8, zorder=0)
    ax.set_xticks(range(3))
    ax.set_xticklabels([TUR_AD[t] for t in ["takvim", "cevrim", "WLTC"]])
    ax.set_xlim(-0.5, 2.8)
    ax.set_ylabel(ylab)
O.T_aciklama(b, loc="upper left", ncol=2, handletextpad=0.1, columnspacing=0.5)  # (a)da noktalarla çakışıyordu
O.panel_etiket(a, "a", x=-0.2, y=1.0)
O.panel_etiket(b, "b", x=-0.2, y=1.0)
O.kaydet(fig, cikti, "EkS2")

# ---------------- S3
r0 = pd.read_csv(r0_yol)
AD = {"ilk": "first check-up", "erken_reg": "early regression", "ilk2_yavas": "first two (slow cells)",
      "mutlak": "common R0 (no per-cell normalization)"}
STIL = {"ilk": ("#2a78d6", "o", "-"), "erken_reg": ("#eb6834", "s", (0, (3, 1.5))),
        "ilk2_yavas": ("#1baf7a", "^", (0, (1, 1))), "mutlak": ("#6250d6", "D", "-")}
fig, ax = plt.subplots(figsize=(O.W1, 100 * O.MM))
fig.subplots_adjust(left=0.15, right=0.97, bottom=0.34, top=0.98)
for k, d in r0.groupby("R0", sort=False):
    renk, mk, ls = STIL[k]
    ax.plot(100 * d.q, d.oran, color=renk, marker=mk, ms=3.5, ls=ls, lw=0.9, mfc="white", label=AD[k])
    m.ekle(f"S3: oran x=30 %, {k}", float(d[np.isclose(d.q, 0.3)].oran.iloc[0]), r0_yol, f"R0={k}, q=0.3")
ax.axhline(1, color=O.IZGARA, lw=0.8, zorder=0)
ax.set_xlabel(O.X_KAYIP)
ax.set_ylabel("Between-to-within condition spread")
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.16), title="R0 definition")
O.kaydet(fig, cikti, "EkS3")
m.yaz(cikti)
