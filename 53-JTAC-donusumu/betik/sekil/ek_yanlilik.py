"""Ek şekil S4: WLTC koşul × kayıp dilimi yanlılık ısı haritası (tek eğri ve ANA_B2; CU noktaları).

Kullanım: ek_yanlilik.py <direnç modeli çalışması wltc_kosul_yanlilik_dilim.csv> <kit_kosul.csv> <cikti>
Yanlılık = ortalama(R_gözlenen/R_kestirilen − 1) × 100 (direnç modeli çalışması tanımı; + = direnç az kestirilmiş). Değerler direnç modeli çalışmasının;
burada yalnız çizilir. Hücre içi yazı: yanlılık; altında nokta sayısı.
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/ek_yanlilik.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
renk çubuğu adı "Bias/%" (tanım şekil başlığında), boş hücre beyaz, imshow ara değerlemesiz). "Single curve" ve
"Frozen model" sütun etiketi olarak kaldı (şekil başlığı panelleri harfle ayırmıyor). Veri ve hesap aynı.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

import ortak_sekil as O  # noqa: E402

yan_yol, kos_yol, cikti = sys.argv[1:4]
O.stil()
Y = pd.read_csv(yan_yol)
K = pd.read_csv(kos_yol).set_index("parameter_id")
dilimler = ["<=%10", "%10-20", "%20-30", ">%30"]
DAD = {"<=%10": "≤ 10", "%10-20": "10–20", "%20-30": "20–30", ">%30": "> 30"}
pidler = sorted(Y.parameter_id.unique())
cmap = O.bos_beyaz(LinearSegmentedColormap.from_list("ik", ["#104281", "#5598e7", "#f0efec", "#e66767", "#8e1b1b"]))
norm = TwoSlopeNorm(0, -12, 12)

fig = plt.figure(figsize=(O.W15, 125 * O.MM))
gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 0.06], wspace=0.06, left=0.25, right=0.89, bottom=0.085, top=0.95)
for k, (sut, ad, harf) in enumerate([("TEK_yan", "Single curve", "a"), ("ANA_yan", "Frozen model", "b")]):
    ax = fig.add_subplot(gs[0, k])
    M = np.full((len(pidler), len(dilimler)), np.nan)
    N = np.zeros_like(M)
    for i, p in enumerate(pidler):
        for j, d in enumerate(dilimler):
            s = Y[(Y.parameter_id == p) & (Y.dilim == d)]
            if len(s):
                M[i, j], N[i, j] = s[sut].iloc[0], s.n_nokta.iloc[0]
    ax.imshow(M, cmap=cmap, norm=norm, aspect="auto", interpolation="none")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if np.isfinite(M[i, j]):
                v = int(round(M[i, j]))
                renk = "white" if abs(M[i, j]) > 8 else O.MUREKKEP
                ax.text(j, i - 0.12, "0" if v == 0 else f"{v:+d}", ha="center", va="center", fontsize=O.PT, color=renk)
                ax.text(j, i + 0.3, f"n={int(N[i, j])}", ha="center", va="center", fontsize=O.PT, color=renk)
            else:
                ax.text(j, i, "–", ha="center", va="center", fontsize=O.PT, color=O.IKINCIL)
    ax.set_xticks(range(len(dilimler)))
    ax.set_xticklabels([DAD[d] for d in dilimler])
    ax.set_xlabel(O.X_KAYIP)
    ax.set_yticks(range(len(pidler)))
    if k == 0:
        lab = []
        for p in pidler:
            r = K.loc[float(p)]
            lab.append(f"{int(p)}: {int(r['T'])} °C, {int(r.soc_min)}–{int(r.soc_max)}%, {r.chg:g}C")
        ax.set_yticklabels(lab)
    else:
        ax.set_yticklabels([])
    for s_ in ax.spines.values():
        s_.set_visible(False)
    ax.tick_params(length=0)
    ax.set_xticks(np.arange(-0.5, len(dilimler), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(pidler), 1), minor=True)
    ax.grid(which="minor", color="white", lw=1.2)
    ax.tick_params(which="minor", length=0)
    ax.set_title(ad, pad=3)
    O.panel_etiket(ax, harf, x=-0.06 if k else -0.72, y=1.0)
cax = fig.add_subplot(gs[0, 2])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax)
cb.set_label("Bias/%\n(+ = resistance underestimated)")
cb.outline.set_visible(False)
O.kaydet(fig, cikti, "EkS4")

m = O.Manifest("EkS4", __file__, [yan_yol, kos_yol])
for sut in ["TEK_yan", "ANA_yan"]:
    i = Y[sut].abs().idxmax()
    m.ekle(f"{sut} en büyük |yanlılık|", float(Y.loc[i, sut]), yan_yol,
           f"parameter_id={Y.loc[i, 'parameter_id']}, dilim={Y.loc[i, 'dilim']}")
m.yaz(cikti)
