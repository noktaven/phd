"""Şekil 8: WLTC'de direnç ölçütlü ömür sonuna kadar EFC, ölçülen – kestirilen (uçtan uca sınama, Faz 2b).
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/sekil8.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
panel başlıkları kaldırıldı, panel harfi a b). Veri ve hesap aynı.

Kullanım: sekil8.py <uçtan uca sınama reol_hucre.csv> <uçtan uca sınama reol_uclu.csv> <cikti>
Hücre düzeyi: reol_hucre.csv, kume = WLTC, olcum = ham (ölçülen R, düzeltmesiz; uçtan uca sınama ana tablosu), model ∈ {tek eğri,
ANA_B2, İKİZ, KOPYA}. Ortak küme: dört kestiricinin hepsinde durum = "ikisi" (ölçülen ve kestirilen kesişme var) olan
hücreler; uçtan uca sınamanın reol_uclu.csv'deki aynı-hücre karşılaştırmasıyla aynı küme olması (n ve MAE) denetlenir.
Gösterge MAE'leri reol_uclu.csv'den (alan = efc, olcum = ham). Uydurma yok.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import ortak_sekil as O  # noqa: E402

hucre_yol, uclu_yol, cikti = sys.argv[1:4]
O.stil()
H = pd.read_csv(hucre_yol)
U = pd.read_csv(uclu_yol)
MOD = [("TEK_EGRI_fED", "o", "Single curve"), ("ANA_B2", "s", "Frozen model"),
       ("IKIZ", "^", "Twin condition"), ("KOPYA", "D", "Replicate floor")]
H = H[(H.kume == "WLTC") & (H.olcum == "ham") & H.model.isin([m for m, _, _ in MOD])]

fig, axes = plt.subplots(1, 2, figsize=(O.W15, 104 * O.MM))
fig.subplots_adjust(left=0.09, right=0.99, bottom=0.26, top=0.96, wspace=0.25)
man = O.Manifest("Sekil8", __file__, [hucre_yol, uclu_yol])
for ax, esik, harf in zip(axes, [1.25, 1.5], "ab"):
    h = H[np.isclose(H.esik, esik)]
    piv = h.pivot_table(index="hucre", columns="model", values="durum", aggfunc="first")
    ortak = piv.index[(piv == "ikisi").all(axis=1)]
    u = U[(U.olcum == "ham") & (U.alan == "efc") & np.isclose(U.esik, esik)].set_index("model")
    n_ortak = len(ortak)
    assert n_ortak == int(u.loc["ANA_B2", "n_hucre"]), (esik, n_ortak, u.loc["ANA_B2", "n_hucre"])
    lim = [0, 0]
    for mdl, mk, ad in MOD:
        d = h[(h.model == mdl) & h.hucre.isin(ortak)]
        mae = float(np.mean(np.abs(d.kes_efc - d.olc_efc)))
        assert abs(mae - float(u.loc[mdl, "mae"])) < 1e-6, (esik, mdl, mae, u.loc[mdl, "mae"])
        renk = O.MODEL_RENK[mdl]
        ax.plot(d.olc_efc, d.kes_efc, ls="", marker=mk, ms=4 if mdl != "KOPYA" else 3.2, color=renk,
                mfc=renk if mdl != "KOPYA" else "white", mec="white" if mdl != "KOPYA" else renk, mew=0.5,
                alpha=0.9, label=f"{ad}: MAE {float(u.loc[mdl, 'mae']):.0f} EFC", zorder=3 if mdl != "KOPYA" else 2)
        lim[1] = max(lim[1], d.olc_efc.max(), d.kes_efc.max())
        man.ekle(f"R/R0={esik} {mdl} MAE (EFC)", float(u.loc[mdl, "mae"]), uclu_yol,
                 f"olcum=ham, alan=efc, esik={esik}, model={mdl} (GA {u.loc[mdl, 'mae_GA']})")
    for k in ["TEK_EGRI_fED-ANA_B2", "TEK_EGRI_fED-IKIZ", "ANA_B2-IKIZ"]:
        man.ekle(f"R/R0={esik} {k} MAE farkı (EFC)", float(u.loc[k, "mae"]), uclu_yol,
                 f"olcum=ham, alan=efc, esik={esik}, model={k} (GA {u.loc[k, 'fark_GA']}; P {u.loc[k, 'P_ikinci_iyi']})")
    man.ekle(f"R/R0={esik} hücre / koşul", f"{n_ortak} / {int(u.loc['ANA_B2', 'n_kosul'])}", uclu_yol,
             f"esik={esik}, ANA_B2 n_hucre, n_kosul")
    top = 1.05 * lim[1]
    ax.plot([0, top], [0, top], color=O.IKINCIL, lw=0.7, ls=(0, (4, 2)), zorder=1)
    ax.set_xlim(0, top)
    ax.set_ylim(0, top)
    ax.set_aspect("equal")
    if esik == 1.5:
        ax.set_xticks([0, 500, 1000, 1500])  # eski şekildeki tikler
    ax.set_xlabel(f"Measured EFC to {O.RR0} = {esik:g}")
    ax.set_ylabel(f"Predicted EFC to {O.RR0} = {esik:g}")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), handletextpad=0.2, labelspacing=0.3)
    O.panel_etiket(ax, harf, x=-0.2, y=1.0)
O.kaydet(fig, cikti, "Sekil8")
man.yaz(cikti)
