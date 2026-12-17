"""Şekil 7: her WLTC koşulu ve ikiz sabit akımlı çevrim koşulu (12 küçük panel; karar ~23:55).
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/sekil7.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
eksen adları Büyüklük/birim). Köşe yazısı 8 pt'de 50 mm'lik panele sığmadığı için kısaltıldı: sayılar ve sırası aynı
("vs twin" sapma; "RMSE" ikiz, dondurulmuş model, tek eğri; nokta sayısı). Sütun başlıkları (SOC penceresi, şarj akımı)
kategori etiketi olarak kaldı. Veri ve hesap aynı.

Kullanım: sekil7.py <sekil_gozlem_noktalari.csv> <sekil_model_egrileri.csv> <direnç modeli çalışması hakem_kosul_tablosu.csv> <cikti>
Panel köşesi (Faz 3): direnç modeli çalışması hakem_kosul_tablosu.csv, Şekil 6 ile aynı 645 ortak nokta (sayı denetimi U4): ikiz sapması ve RMSE
(ikiz, dondurulmuş model, tek eğri). İkiz eşlemesi betikteki sözlükten (direnç modeli raporu §B); dosyada ikiz sütunu yok.
Gözlemler direnç modeli çalışmasının sekil_gozlem_noktalari.csv dosyasından (kit_cu_R.csv'den direnç modeli çalışmasının ana tanımıyla: R = R_1s, SOC %50;
R0 ve C0 = ilk CU). İkiz eşlemesi direnç modeli raporu §B "İkiz koşul" (65→21, 66→25, 67→28, 68→33, 69→37, 70→40, 71→45,
72→49, 73→52, 74→57, 75→61, 76→64). Eğriler: direnç modeli çalışmasının tek eğrisi (kesik) ve dondurulmuş ANA_B2'nin o WLTC koşulu
için eğrisi (ince düz). Uydurma yok.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import ortak_sekil as O  # noqa: E402

goz_yol, egri_yol, ikiz_yol, cikti = sys.argv[1:5]
IK = pd.read_csv(ikiz_yol).set_index("parameter_id")
assert sorted(IK.index) == list(range(65, 77))
O.stil()
g = pd.read_csv(goz_yol)
e = pd.read_csv(egri_yol)
IKIZ = {65: 21, 66: 25, 67: 28, 68: 33, 69: 37, 70: 40, 71: 45, 72: 49, 73: 52, 74: 57, 75: 61, 76: 64}
PROFIL = [(2.0, "SOC 10–100%, 0.33C charge"), (3.0, "SOC 10–90%, 0.33C charge"),
          (4.0, "SOC 10–90%, 1.67C charge")]
kos = g.drop_duplicates("parameter_id").set_index("parameter_id")
IKIZ_RENK = "#8a8985"

fig, axes = plt.subplots(4, 3, figsize=(O.W2, 215 * O.MM), sharex=True, sharey=True)
fig.subplots_adjust(left=0.1, right=0.99, bottom=0.055, top=0.92, wspace=0.12, hspace=0.12)
denetim = []
for p in range(65, 77):
    w = kos.loc[float(p)]
    t = kos.loc[float(IKIZ[p])]
    # eşleme denetimi: aynı T, şarj akımı, SOC penceresi
    ayni = (w["T"] == t["T"]) and abs(w.chg - t.chg) < 1e-6 and w.soc_min == t.soc_min and w.soc_max == t.soc_max
    denetim.append((p, IKIZ[p], ayni))
    i = O.T_SIRA.index(float(w["T"]))
    gw = g[g.parameter_id == p]
    # profil numarası gözlem dosyasında yok: SOC penceresi ve şarjdan
    j = 0 if w.soc_max > 99 else (1 if w.chg < 1 else 2)
    ax = axes[i, j]
    renk = O.T_RENK[float(w["T"])]
    for hc, d in g[g.parameter_id == IKIZ[p]].sort_values("cu").groupby("hucre"):
        ax.plot(100 * d.x, d.RR0, color=IKIZ_RENK, lw=0.6, marker="o", ms=2.4, mfc="white", mew=0.5, zorder=2)
    for hc, d in gw.sort_values("cu").groupby("hucre"):
        ax.plot(100 * d.x, d.RR0, color=renk, lw=0.5, alpha=0.7, zorder=3)
        ax.plot(100 * d.x, d.RR0, ls="", marker=O.CHG_ISARET[round(float(w.chg), 2)], ms=2.8, color=renk,
                mec="white", mew=0.3, zorder=4)
    ee = e[e.parameter_id == p]
    ax.plot(100 * ee.x, ee.RR0_TEK_EGRI_fED, color=O.MUREKKEP, lw=0.9, ls=(0, (4, 2)), zorder=5)
    ax.plot(100 * ee.x, ee.RR0_ANA_B2, color=O.MUREKKEP, lw=0.7, zorder=5)
    ax.text(0.03, 0.96, f"WLTC {p}\n↔ cycling {IKIZ[p]}", transform=ax.transAxes, fontsize=O.PT, va="top")
    r = IK.loc[p]
    ax.text(0.97, 0.08, f"vs twin {r.sapma_IKIZ:+.1f}%\nRMSE {r.rmse_IKIZ:.1f}, "
            f"{r.rmse_ANA_B2:.1f}, {r.rmse_TEK_EGRI_fED:.1f}\n({int(r.n)} points)",
            transform=ax.transAxes, fontsize=O.PT, va="bottom", ha="right", color=O.IKINCIL)
    if i == 0:
        ax.set_title(PROFIL[j][1], pad=3)
    if j == 0:
        ax.set_ylabel(f"{int(w['T'])} °C\n" + O.RR0)
    if i == 3:
        ax.set_xlabel(O.X_KAYIP)
    ax.axhline(1, color=O.IZGARA, lw=0.5, zorder=1)
assert all(d[2] for d in denetim), denetim
for ax in axes.flat:
    ax.set_xlim(0, 70)
    ax.set_ylim(0.9, 2.5)
    ax.set_xticks(range(0, 71, 10))
    ax.set_yticks([1.0, 1.5, 2.0, 2.5])
    ax.set_yticklabels(["1.0", "1.5", "2.0", "2.5"])
h = [Line2D([], [], color=O.IKINCIL, marker="o", ms=3.5, lw=0.5, label="WLTC cells (color = temperature, marker = charge rate)"),
     Line2D([], [], color=IKIZ_RENK, marker="o", mfc="white", ms=3, lw=0.6, label="Twin cycling condition, 3 cells"),
     Line2D([], [], color=O.MUREKKEP, lw=0.9, ls=(0, (4, 2)), label="Single curve"),
     Line2D([], [], color=O.MUREKKEP, lw=0.7, label="Frozen model")]
fig.legend(handles=h, loc="upper center", ncol=2, bbox_to_anchor=(0.53, 0.998), handletextpad=0.3,
           columnspacing=1.5)
O.kaydet(fig, cikti, "Sekil7")

m = O.Manifest("Sekil7", __file__, [goz_yol, egri_yol, ikiz_yol])
for p, t, ok in denetim:
    m.ekle(f"ikiz {p}→{t} (T, şarj, SOC penceresi aynı)", str(ok), "G2 rapor.md", "§B İkiz koşul tanımı")
    gw = g[g.parameter_id == p]
    m.ekle(f"WLTC {p} en büyük x", float(gw.x.max()), goz_yol, f"parameter_id={p}, x max")
    r = IK.loc[p]
    for c in ["sapma_IKIZ", "rmse_IKIZ", "rmse_ANA_B2", "rmse_TEK_EGRI_fED", "n"]:
        m.ekle(f"WLTC {p} {c}", float(r[c]), ikiz_yol, f"parameter_id={p}, {c}")
m.yaz(cikti)
# Başlık için sayım: |ikiz sapması| < σw tabanı (bütün noktalar, 2,73 %; direnç modeli raporu §0.0 / ana_tablo_wltc_dilim.csv hepsi SIGMA_W)
SIGMA_W_HEPSI = 2.73
ic = IK.loc[list(IKIZ)].sapma_IKIZ.abs() < SIGMA_W_HEPSI
m2 = O.Manifest("Sekil7_sayim", __file__, [ikiz_yol])
m2.ekle("|ikiz sapması| < σw (2,73) olan koşul", int(ic.sum()), ikiz_yol, "sapma_IKIZ (645 nokta), 12 koşul")
m2.ekle("dışarıda kalan koşullar", ";".join(str(p) for p in ic.index[~ic]), ikiz_yol, "sapma_IKIZ (645 nokta)")
m2.yaz(cikti)
print("ikiz |sapma|<σw:", int(ic.sum()), "dışarıda:", list(ic.index[~ic]))
