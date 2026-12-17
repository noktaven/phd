"""Şekil 2: R/R0 – kapasite kaybı; üç panel (takvim, çevrim, WLTC).
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/sekil2.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
eksen adları Büyüklük/birim, panel başlıkları kaldırıldı, panel harfi a b c). Veri ve hesap aynı.

Kullanım: sekil2.py <sekil_gozlem_noktalari.csv> <sekil_model_egrileri.csv> <cikti klasörü>
Renk = yaşlanma sıcaklığı, işaret = şarj akımı (takvim: elmas). Her hücre ince çizgiyle bağlanır.
Çizgiler: direnç modeli çalışmasının dondurulmuş tek eğrisi (TEK_EGRI_fED) ve Luh orantılı kuralı (C0 = 2,94 Ah); ikisi de
koşuldan bağımsız (direnç modeli çalışması çıktısında her x için tek değer; betik bunu denetler).
WLTC hücreleri yalnız (c) panelinde ve yalnız gözlem olarak çizilir.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import ortak_sekil as O  # noqa: E402

gozlem_yol, egri_yol, cikti = sys.argv[1:4]
O.stil()
g = pd.read_csv(gozlem_yol)
e = pd.read_csv(egri_yol)
for c in ["RR0_TEK_EGRI_fED", "RR0_LUH_C0_2p94"]:
    assert e.groupby("x")[c].nunique().max() == 1, c
egri = e.groupby("x")[["RR0_TEK_EGRI_fED", "RR0_LUH_C0_2p94"]].first().reset_index()

fig, axes = plt.subplots(1, 3, figsize=(O.W2, 72 * O.MM), sharey=True)
fig.subplots_adjust(left=0.075, right=0.985, bottom=0.16, top=0.93, wspace=0.13)
basliklar = {"takvim": "Calendar (48 cells)", "cevrim": "Cycling (144 cells)",
             "WLTC": "WLTC test cells (36 cells)"}
for ax, tur, harf in zip(axes, ["takvim", "cevrim", "WLTC"], "abc"):
    d = g[g.tur == tur]
    for (hc), dd in d.sort_values(["hucre", "cu"]).groupby("hucre"):
        T = float(dd["T"].iloc[0])
        chg = 0.0 if tur == "takvim" else round(float(dd.chg.iloc[0]), 2)
        ax.plot(100 * dd.x, dd.RR0, color=O.T_RENK[T], lw=0.5, alpha=0.55, zorder=2)
        ax.plot(100 * dd.x, dd.RR0, ls="", marker=O.CHG_ISARET[chg], ms=2.2, mew=0.3,
                mfc=O.T_RENK[T], mec="white", alpha=0.9, zorder=3)
    ax.plot(100 * egri.x, egri.RR0_TEK_EGRI_fED, color=O.MUREKKEP, lw=1.3, zorder=5)
    ax.plot(100 * egri.x, egri.RR0_LUH_C0_2p94, color=O.MUREKKEP, lw=1.1, ls=(0, (4, 2)), zorder=5)
    ax.set_xlabel(O.X_KAYIP)
    ax.set_xlim(0, 70)
    ax.set_ylim(0.9, 3.6)
    ax.axhline(1, color=O.IZGARA, lw=0.6, zorder=1)
    O.panel_etiket(ax, harf, x=-0.08 if harf != "a" else -0.2, y=1.0)
axes[0].set_ylabel("Resistance ratio " + O.RR0)
axes[0].set_xlim(0, 35)
axes[0].set_xticks(range(0, 36, 5))
for ax in axes[1:]:
    ax.set_xticks(range(0, 71, 10))

leg = O.T_aciklama(axes[0], loc="upper left", handletextpad=0.2, labelspacing=0.3)
axes[0].add_artist(leg)
O.chg_aciklama(axes[0], anahtarlar=(0.0,), loc="upper left", bbox_to_anchor=(0.0, 0.6), handletextpad=0.2)
O.chg_aciklama(axes[1], anahtarlar=(0.33, 1.0, 1.67), loc="upper left", handletextpad=0.2, labelspacing=0.3)
h = [Line2D([], [], color=O.MUREKKEP, lw=1.3, label="Single curve (fitted on\ncalendar + cycling cells)"),
     Line2D([], [], color=O.MUREKKEP, lw=1.1, ls=(0, (4, 2)), label="Proportional rule (Luh 2024)")]
axes[2].legend(handles=h, loc="upper left", handlelength=2.2)
O.kaydet(fig, cikti, "Sekil2")

m = O.Manifest("Sekil2", __file__, [gozlem_yol, egri_yol])
for tur in ["takvim", "cevrim", "WLTC"]:
    d = g[g.tur == tur]
    m.ekle(f"{tur}: hücre", int(d.hucre.nunique()), gozlem_yol, f"tur={tur}, hucre benzersiz")
    m.ekle(f"{tur}: nokta", len(d), gozlem_yol, f"tur={tur}, satır")
    m.ekle(f"{tur}: en büyük x", float(d.x.max()), gozlem_yol, f"tur={tur}, x max")
    m.ekle(f"{tur}: en büyük R/R0", float(d.RR0.max()), gozlem_yol, f"tur={tur}, RR0 max")
for xq in [0.1, 0.2, 0.3]:
    r = egri.iloc[(egri.x - xq).abs().argmin()]
    m.ekle(f"tek eğri R/R0, x={xq}", float(r.RR0_TEK_EGRI_fED), egri_yol, f"x={xq}, RR0_TEK_EGRI_fED")
    m.ekle(f"Luh R/R0, x={xq}", float(r.RR0_LUH_C0_2p94), egri_yol, f"x={xq}, RR0_LUH_C0_2p94")
m.yaz(cikti)
