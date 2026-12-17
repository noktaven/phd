"""Ek şekil S6 (önceki Şekil 6 taslağı): WLTC sınaması, bütün CU noktaları (734; direnç modeli çalışması ana tablosu) ve koşul başına fark.
İkiz karşılaştırması ortak alt kümeyle Şekil 6'da (düzeltme notu ~00:00).

Kullanım: ek_wltc_tum.py <ana_tablo_wltc_dilim.csv> <wltc_ortak_bootstrap.csv> <wltc_kosul_fark_terim.csv> <cikti>
(a) x dilimlerinde CU noktası RMSE'si. Öne çıkan: tek eğri, ANA_B2, ikiz koşul, kopya tabanı, σw tabanı.
    Soluk: üs yasası, Fischer ön işlemeli üs yasası, Luh formülü, D2f. Aralıklar yalnız ANA ve tek eğri için
    (direnç modeli çalışması ortak bootstrap: eğitim × WLTC koşulları, 2000 tekrar); öbür tabanlar için direnç modeli çalışması aralık vermedi.
(b) Koşul başına ANA − tek eğri RMSE farkı (bütün CU noktaları) ve %95 aralığı (direnç modeli çalışması B6).
Uydurma yok; yalnız direnç modeli çalışması çıktıları çizilir.
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/ek_wltc_tum.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
eksen adları Büyüklük/birim, panel başlıkları kaldırıldı). 8 pt yazıyla yan yana sığmadığı için (a) üstte, (b) altta;
(a)nın açıklamaları sağ dışta. Veri ve hesap aynı.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import ortak_sekil as O  # noqa: E402

ana_yol, boot_yol, fark_yol, cikti = sys.argv[1:5]
O.stil()
A = pd.read_csv(ana_yol)
Bt = pd.read_csv(boot_yol)
F = pd.read_csv(fark_yol)


def aralik(s):
    a, b = str(s).strip("[]").split(",")
    return float(a), float(b)


dilimler = ["<=%10", "%10-20", "%20-30", ">%30", "hepsi"]
DAD = {"<=%10": "≤ 10", "%10-20": "10–20", "%20-30": "20–30", ">%30": "> 30", "hepsi": "All"}
A = A.set_index("dilim").loc[dilimler]
Bt = Bt.set_index("dilim")

on = [("TEK_EGRI_fED", "o", "Single curve"), ("ANA_B2", "s", "Frozen model"),
      ("IKIZ", "^", "Twin condition (0 parameters)"), ("KOPYA", "D", "Replicate floor"),
      ("SIGMA_W", "_", "σw floor")]
soluk = [("US_YASASI", "v", "Power law"), ("US_YASASI_FISCHER", "<", "Power law, Fischer preprocessing"),
         ("LUH_FORMUL", "x", "Proportional rule (Luh)"), ("D2f_iki_yol", "P", "Two-pathway form")]
SOLUK = "#b4b2ab"
on_ad = {m for m, _, _ in on}

fig = plt.figure(figsize=(O.W2, 180 * O.MM))
gs_a = fig.add_gridspec(1, 1, left=0.075, right=0.665, bottom=0.62, top=0.975)
gs_b = fig.add_gridspec(1, 1, left=0.3, right=0.985, bottom=0.075, top=0.49)
a = fig.add_subplot(gs_a[0, 0])
b = fig.add_subplot(gs_b[0, 0])

n_on = len(on) + len(soluk)
for k, (mdl, mk, ad) in enumerate(soluk + on):
    dx = (k - (n_on - 1) / 2) * 0.085
    xs = np.arange(len(dilimler)) + dx
    ys = A[mdl].values.astype(float)
    belirgin = mdl in on_ad
    renk = O.MODEL_RENK[mdl] if belirgin else SOLUK
    if mdl in ("ANA_B2", "TEK_EGRI_fED"):
        sut = "ANA_GA" if mdl == "ANA_B2" else "TEK_GA"
        for x, d in zip(xs, dilimler):
            lo, hi = aralik(Bt.loc[d, sut])
            a.plot([x, x], [lo, hi], color=renk, lw=0.9, zorder=2)
    cizgi = mk in ("x", "_")
    a.plot(xs, ys, ls="", marker=mk, ms=4.5 if belirgin else 3.2, color=renk,
           mfc=None if cizgi else renk, mec=renk if cizgi else "white", mew=1.0 if cizgi else 0.4,
           zorder=4 if belirgin else 3, label=ad)
for i, d in enumerate(dilimler):
    if i:
        a.axvline(i - 0.5, color=O.IZGARA if i < 4 else O.IKINCIL, lw=0.6, zorder=0)
a.set_xticks(range(len(dilimler)))
a.set_xticklabels([f"{DAD[d]}\n{int(A.loc[d, 'n_nokta'])} pts\n{int(A.loc[d, 'n_kosul'])} cond." for d in dilimler])
a.set_xlim(-0.5, len(dilimler) - 0.5)
a.set_ylim(0, 22)
a.set_xlabel("Capacity fade $x$ of WLTC check-ups/%", labelpad=4)
a.set_ylabel("Error/% of $R$")
h, l = a.get_legend_handles_labels()
leg1 = a.legend(h[len(soluk):], l[len(soluk):], loc="upper left", bbox_to_anchor=(1.02, 1.0), labelspacing=0.3,
                handletextpad=0.3)
a.add_artist(leg1)
a.legend(h[:len(soluk)], l[:len(soluk)], loc="upper left", bbox_to_anchor=(1.02, 0.52),
         labelspacing=0.3, handletextpad=0.3, title="Other baselines")
O.panel_etiket(a, "a", x=-0.12, y=1.0)

# (b)
F = F.sort_values(["T", "profil"]).reset_index(drop=True)
for i, r in F.iterrows():
    lo, hi = aralik(r.fark_GA_hepsi)
    renk = O.T_RENK[float(r["T"])]
    b.plot([lo, hi], [i, i], color=renk, lw=0.9)
    b.plot(r.fark_ANA_eksi_TEK_hepsi, i, marker=O.CHG_ISARET[round(float(r.chg), 2)], color=renk, mec="white",
           mew=0.4, ms=4.5, ls="")
b.axvline(0, color=O.IKINCIL, lw=0.6)
b.set_yticks(range(len(F)))
b.set_yticklabels([f"{int(r.parameter_id)}: {int(r['T'])} °C, {r.soc}, {r.chg:g}C" for _, r in F.iterrows()])
b.set_ylim(len(F) + 0.4, -0.6)
b.set_xlabel("RMSE difference, frozen model − single curve/% of $R$")
b.text(0.02, 0.02, "← model better", transform=b.transAxes, fontsize=O.PT, color=O.IKINCIL)
b.text(0.98, 0.02, "single curve better →", transform=b.transAxes, fontsize=O.PT, color=O.IKINCIL, ha="right")
O.panel_etiket(b, "b", x=-0.33, y=1.0)
O.kaydet(fig, cikti, "EkS6")

m = O.Manifest("EkS6", __file__, [ana_yol, boot_yol, fark_yol])
for d in dilimler:
    for mdl in ["ANA_B2", "TEK_EGRI_fED", "IKIZ", "KOPYA", "SIGMA_W", "US_YASASI", "US_YASASI_FISCHER",
                "LUH_FORMUL", "D2f_iki_yol"]:
        m.ekle(f"{mdl} RMSE {d}", float(A.loc[d, mdl]), ana_yol, f"dilim={d}, {mdl}")
    for s in ["ANA_GA", "TEK_GA", "fark_GA", "oran_azalma", "oran_GA", "P_ANA_iyi"]:
        m.ekle(f"bootstrap {s} {d}", str(Bt.loc[d, s]), boot_yol, f"dilim={d}, {s}")
for _, r in F.iterrows():
    m.ekle(f"koşul {int(r.parameter_id)} ANA−TEK", float(r.fark_ANA_eksi_TEK_hepsi), fark_yol,
           f"parameter_id={int(r.parameter_id)}, fark_ANA_eksi_TEK_hepsi ({r.fark_GA_hepsi})")
m.yaz(cikti)
