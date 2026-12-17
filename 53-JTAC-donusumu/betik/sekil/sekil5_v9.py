"""Adım 47: Şekil 5'in (dosya adı Sekil6) üç panelli hâli ve eşdeğerlik ölçütü panelinin ek şekli.
Adım 53 (JTAC biçimi): 47-Ek-karsilastirmalarin-eke-tasinmasi/betik/sekil5_v9.py kopyası; yalnız biçim değişti (174 mm,
yazı 8 pt, eksen adları Büyüklük/birim, panel başlıkları kaldırıldı, panel harfi a b c; ortak_sekil bu klasörden).
Veri ve hesap aynı.

09-Sekiller-ve-tablolar/betik/sekil6.py'nin çizim kodu değişmeden kullanılır; yalnız yerleşim değişir:
  Sekil6_v9 : (a) havuzlanmış RMSE, (b) koşul ağırlıklı RMSE, (c) ikiz − model ve ikiz − tek eğri (eski (d) paneli)
  EkS9      : eşdeğerlik ölçütünün üç büyüklüğü (eski (c) paneli), tek panel
Girdi dosyaları ve çizilen değerler eski şekille aynıdır; uydurma yok.
Kullanım: sekil5_v9.py <hakem_kosul_agirlikli.csv> <hakem_kosul_agirlikli_fark.csv> <hakem_esdegerlik.csv> <ikiz_dilim.csv> <cikti>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

import ortak_sekil as O  # noqa: E402

ka_yol, fark_yol, esd_yol, ikiz_yol, cikti = sys.argv[1:6]
O.stil()
KA = pd.read_csv(ka_yol)
FA = pd.read_csv(fark_yol)
ES = pd.read_csv(esd_yol)
IK = pd.read_csv(ikiz_yol).set_index("dilim")
dilimler = ["<=%10", "%10-20", "%20-30", ">%30", "hepsi"]
DAD = {"<=%10": "≤ 10", "%10-20": "10–20", "%20-30": "20–30", ">%30": "> 30", "hepsi": "All"}
x0 = np.arange(len(dilimler))


def ga(s):
    a, b = str(s).strip("[]").split(",")
    return float(a), float(b)


def ayrac(ax):
    for i in range(1, len(dilimler)):
        ax.axvline(i - 0.5, color=O.IZGARA if i < 4 else O.IKINCIL, lw=0.6, zorder=0)
    ax.set_xticks(x0)
    ax.set_xticklabels([DAD[d] for d in dilimler])
    ax.set_xlim(-0.5, len(dilimler) - 0.5)


fig = plt.figure(figsize=(O.W2, 165 * O.MM))
gs = fig.add_gridspec(2, 4, wspace=0.55, hspace=0.45, left=0.075, right=0.99, bottom=0.07, top=0.875)
a, b = fig.add_subplot(gs[0, 0:2]), fig.add_subplot(gs[0, 2:4], sharey=None)
d = fig.add_subplot(gs[1, 1:3])
man = O.Manifest("Sekil6_v9", __file__, [ka_yol, fark_yol, esd_yol, ikiz_yol])

SER = [("TEK_EGRI_fED", "o"), ("ANA_B2", "s"), ("IKIZ", "^"), ("KOPYA", "D"), ("SIFIR", "v")]
YMAX = 10.5
for ax, sut, gsut, baslik, harf in [(a, "havuz", "havuz_GA", "Pooled over check-up points", "a"),
                                    (b, "kosul_ort", "kosul_ort_GA", "Conditions weighted equally", "b")]:
    n_ser = len(SER) + (1 if ax is a else 0)
    for k, (mdl, mk) in enumerate(SER):
        dx = (k - (n_ser - 1) / 2) * 0.13
        renk = O.MODEL_RENK[mdl]
        for i, dl in enumerate(dilimler):
            r = KA[(KA.dilim == dl) & (KA.kestirici == mdl)].iloc[0]
            v = float(r[sut])
            lo, hi = ga(r[gsut])
            if v <= YMAX:
                ax.plot([i + dx, i + dx], [lo, min(hi, YMAX)], color=renk, lw=0.9, zorder=2)
                ax.plot(i + dx, v, marker=mk, ms=4.5, color=renk, mec="white", mew=0.4, ls="", zorder=3)
            else:
                ax.plot(i + dx, YMAX - 0.12, marker="^", ms=3.5, color=renk, ls="", zorder=3)
                ax.text(i + dx, YMAX - 0.35, f"{v:.0f}", ha="center", va="top", fontsize=O.PT, color=renk)
            man.ekle(f"{sut} RMSE {mdl} {dl}", v, ka_yol, f"dilim={dl}, kestirici={mdl}, {sut} ({r[gsut]})")
    if ax is a:
        k = len(SER)
        dx = (k - (n_ser - 1) / 2) * 0.13
        ys = [float(IK.loc[dl, "SIGMA_W"]) for dl in dilimler]
        ax.plot(x0 + dx, ys, ls="", marker="_", ms=7, mew=1.4, color=O.MODEL_RENK["SIGMA_W"], zorder=3)
        for dl, y in zip(dilimler, ys):
            man.ekle(f"σw tabanı {dl}", y, ikiz_yol, f"dilim={dl}, SIGMA_W")
    for i, dl in enumerate(dilimler):
        r = KA[(KA.dilim == dl) & (KA.kestirici == "IKIZ")].iloc[0]
        ax.text(i, -0.95, f"{int(r.n_nokta)} pts\n{int(r.n_kosul)} cond.", ha="center", va="top", fontsize=O.PT,
                color=O.IKINCIL)
    ayrac(ax)
    ax.set_ylim(0, YMAX)
    ax.set_ylabel("Error/% of $R$")
    ax.set_xlabel(O.X_KAYIP, labelpad=24)
    O.panel_etiket(ax, harf, x=-0.13, y=1.0)
h = [Line2D([], [], color=O.MODEL_RENK[m], marker=mk, ls="", ms=4.5, mec="white", label=O.MODEL_AD[m])
     for m, mk in SER] + [Line2D([], [], color=O.MODEL_RENK["SIGMA_W"], marker="_", ls="", ms=7, mew=1.4,
                                  label="σw floor (pooled only)")]
fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.53, 0.998), handletextpad=0.2, ncol=3,
           columnspacing=1.5, title="(a), (b): off-scale values of the no-change predictor are written at the top")

# (d) ikiz − model, ikiz − tek eğri
FK = [("IKIZ - ANA_B2", "Twin − frozen model", O.MODEL_RENK["ANA_B2"], "s"),
      ("IKIZ - TEK_EGRI_fED", "Twin − single curve", O.MODEL_RENK["TEK_EGRI_fED"], "o")]
for k, (fk, ad, renk, mk) in enumerate(FK):
    for j, olcu in enumerate(["havuz", "kosul_ort"]):
        dx = (k - 0.5) * 0.3 + (j - 0.5) * 0.11
        for i, dl in enumerate(dilimler):
            r = FA[(FA.dilim == dl) & (FA.fark == fk) & (FA.olcu == olcu)].iloc[0]
            lo, hi = ga(r.GA)
            d.plot([i + dx, i + dx], [lo, hi], color=renk, lw=0.8, zorder=2)
            d.plot(i + dx, float(r.deger), marker=mk, ms=4, color=renk, mfc=renk if j == 0 else "white",
                   mec="white" if j == 0 else renk, mew=0.6, ls="", zorder=3)
            man.ekle(f"{fk} {olcu} {dl}", float(r.deger), fark_yol, f"dilim={dl}, fark={fk}, olcu={olcu} ({r.GA}; P_neg {r.P_negatif})")
d.axhline(0, color=O.IKINCIL, lw=0.6, zorder=1)
ayrac(d)
d.set_ylim(-11.5, 2.5)
d.set_ylabel("RMSE difference/% of $R$")
d.set_xlabel(O.X_KAYIP)
d.text(1.04, 0.22, "negative: twin better", transform=d.transAxes, ha="left", va="bottom", color=O.IKINCIL)
h = [Line2D([], [], color=r_, marker=mk, ls="", ms=4, mec="white", label=ad) for _, ad, r_, mk in FK]
h += [Line2D([], [], color=O.IKINCIL, marker="o", ls="", ms=4, mec="white", label="filled: pooled"),
      Line2D([], [], color=O.IKINCIL, marker="o", ls="", ms=4, mfc="white", label="open: conditions equal")]
d.legend(handles=h, loc="center left", bbox_to_anchor=(1.03, 0.5), labelspacing=0.4, handletextpad=0.2)
O.panel_etiket(d, "c", x=-0.13, y=1.0)
O.kaydet(fig, cikti, "Sekil6_v9")
man.yaz(cikti)

# ---- ek şekil: eşdeğerlik ölçütü (eski (c) paneli)
fig2 = plt.figure(figsize=(O.W15, 85 * O.MM))
c = fig2.add_axes([0.075, 0.12, 0.915, 0.86])
man2 = O.Manifest("EkS9", __file__, [esd_yol])
# (c) eşdeğerlik büyüklükleri
UC = [("sapma", "sapma_GA", r"Signed deviation, $R_{\mathrm{WLTC}}/R_{\mathrm{twin}} - 1$", "#008300", "^"),
      ("eksi_kopya", "eksi_kopya_GA", "Twin − replicate floor", O.MODEL_RENK["KOPYA"], "D"),
      ("eksi_sigmaw", "eksi_sigmaw_GA", "Twin − σw floor", "#8a8985", "o")]
for i, dl in enumerate(dilimler):
    s = float(ES[(ES.dilim == dl) & (ES.kestirici == "IKIZ")].sinir.iloc[0])
    c.add_patch(Rectangle((i - 0.45, -s), 0.9, 2 * s, color="#ecebe7", lw=0, zorder=0))
    man2.ekle(f"eşdeğerlik sınırı {dl}", s, esd_yol, f"dilim={dl}, sinir")
for k, (sut, gsut, ad, renk, mk) in enumerate(UC):
    for j, tur in enumerate(["havuz (önceden yazılan)", "koşul ağırlıklı (ek)"]):
        dx = (k - 1) * 0.25 + (j - 0.5) * 0.09
        for i, dl in enumerate(dilimler):
            r = ES[(ES.dilim == dl) & (ES.kestirici == "IKIZ") & (ES.tur == tur)].iloc[0]
            lo, hi = ga(r[gsut])
            if np.isfinite(lo):
                c.plot([i + dx, i + dx], [lo, hi], color=renk, lw=0.8, zorder=2)
            c.plot(i + dx, float(r[sut]), marker=mk, ms=4, color=renk, mfc=renk if j == 0 else "white",
                   mec="white" if j == 0 else renk, mew=0.6, ls="", zorder=3)
            man2.ekle(f"ikiz {sut} {tur} {dl}", float(r[sut]), esd_yol, f"dilim={dl}, kestirici=IKIZ, tur={tur} ({r[gsut]})")
c.axhline(0, color=O.IKINCIL, lw=0.6, zorder=1)
ayrac(c)
c.set_ylim(-6.2, 4.0)
c.set_ylabel("Difference/% of $R$")
c.set_xlabel(O.X_KAYIP)
h = [Line2D([], [], color=r_, marker=mk, ls="", ms=4, mec="white", label=ad) for _, _, ad, r_, mk in UC]
h += [Line2D([], [], color=O.IKINCIL, marker="o", ls="", ms=4, mec="white", label="filled: pooled"),
      Line2D([], [], color=O.IKINCIL, marker="o", ls="", ms=4, mfc="white", label="open: conditions equal")]
c.legend(handles=h, loc="lower left", labelspacing=0.3, handletextpad=0.3, ncol=2, columnspacing=1.5,
         handlelength=0.8)

O.kaydet(fig2, cikti, "EkS9")
man2.yaz(cikti)
