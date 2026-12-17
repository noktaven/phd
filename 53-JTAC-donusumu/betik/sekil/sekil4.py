"""Şekil 4: R/R0 = 1,25 ve 1,5'e ulaşıldığı andaki kapasite kaybı, koşul başına (sıralı nokta grafiği).
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/sekil4.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
eksen adları Büyüklük/birim, panel başlıkları kaldırıldı, panel harfi a b c d). Veri ve hesap aynı.

Kullanım: sekil4.py <plan denetimi direnc_eol_hucre.csv> <cikti klasörü>
Koşul kuralı plan denetimininki: eşiğe en az 2 kopyası ulaşan koşul girer (plan denetimi direnc_eol.log sayılarını yeniden üretir:
çevrim 46/36, WLTC 12/10 koşul). Nokta = ulaşan kopyaların ortalaması; çubuk = ulaşan kopyaların en az–en çok
aralığı. Renk = sıcaklık, işaret = şarj akımı. Yatay çizgiler: %20 ve %30 kayıp (%80 ve %70 kapasite).
WLTC ayrı panellerde (sınama koşulları; burada yalnız betimsel).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import ortak_sekil as O  # noqa: E402

eol_yol, cikti = sys.argv[1:3]
O.stil()
d = pd.read_csv(eol_yol)
d = d[d.ulasti == True]  # noqa: E712
k = (d.groupby(["tur", "esik", "pid"])
     .agg(T=("T", "first"), chg=("chg", "first"), n=("x_esik", "size"), ort=("x_esik", "mean"),
          lo=("x_esik", "min"), hi=("x_esik", "max")).reset_index())
k = k[k.n >= 2]
k.to_csv(os.path.join(cikti, "Sekil4_veri.csv"), index=False)

fig = plt.figure(figsize=(O.W2, 128 * O.MM))
gs = fig.add_gridspec(2, 2, width_ratios=[46, 13], wspace=0.05, hspace=0.36, left=0.09, right=0.995,
                      bottom=0.085, top=0.965)
duzen = [("cevrim", 1.25, 0, 0, "a"), ("WLTC", 1.25, 0, 1, "b"), ("cevrim", 1.5, 1, 0, "c"), ("WLTC", 1.5, 1, 1, "d")]
for tur, esik, i, j, harf in duzen:
    ax = fig.add_subplot(gs[i, j])
    s = k[(k.tur == tur) & (k.esik == esik)].sort_values("ort").reset_index(drop=True)
    for xx, r in s.iterrows():
        renk = O.T_RENK[float(r["T"])]
        ax.plot([xx, xx], [100 * r.lo, 100 * r.hi], color=renk, lw=0.9, alpha=0.8, zorder=2)
        ax.plot(xx, 100 * r.ort, marker=O.CHG_ISARET[round(float(r.chg), 2)], color=renk, ms=4.2,
                mec="white", mew=0.4, ls="", zorder=3)
    for y, ad in [(20, "80% capacity"), (30, "70% capacity")]:
        ax.axhline(y, color=O.IKINCIL, lw=0.6, ls=(0, (3, 2)), zorder=1)
        if j == 0:
            ax.text(len(s) - 0.4, y - 0.4, ad, fontsize=O.PT, color=O.IKINCIL, va="top", ha="right")
    ax.set_xticks(range(len(s)))
    ax.set_xticklabels([f"{int(p)}" for p in s.pid], rotation=90)
    ax.set_xlim(-1, len(s))
    ax.set_ylim(12, 38)
    if j == 0:
        ax.set_ylabel(f"Capacity fade $x$/%\nat $R/R_0$ = {esik:g}")
        ax.set_xlabel("Cycling condition (sorted)")
    else:
        ax.set_yticklabels([])
        ax.set_xlabel("WLTC condition")
    O.panel_etiket(ax, harf, x=-0.1 if j == 0 else -0.16, y=1.0)
    if (i, j) == (0, 0):
        leg = O.T_aciklama(ax, loc="upper left", ncol=4, handletextpad=0.1, columnspacing=0.8)
        ax.add_artist(leg)
        O.chg_aciklama(ax, loc="upper left", bbox_to_anchor=(0.42, 1.0), ncol=3, handletextpad=0.1,
                       columnspacing=0.8)
O.kaydet(fig, cikti, "Sekil4")

m = O.Manifest("Sekil4", __file__, [eol_yol])
v = os.path.join(cikti, "Sekil4_veri.csv")
for tur in ["cevrim", "WLTC"]:
    for esik in [1.25, 1.5]:
        s = k[(k.tur == tur) & (k.esik == esik)]
        m.ekle(f"{tur} R/R0={esik}: koşul", len(s), v, f"tur={tur}, esik={esik}, satır")
        m.ekle(f"{tur} R/R0={esik}: en az ort. x", float(s.ort.min()), v, f"tur={tur}, esik={esik}, ort min")
        m.ekle(f"{tur} R/R0={esik}: en çok ort. x", float(s.ort.max()), v, f"tur={tur}, esik={esik}, ort max")
        m.ekle(f"{tur} R/R0={esik}: koşul ort. SD", float(s.ort.std()), v, f"tur={tur}, esik={esik}, ort std")
m.yaz(cikti)
