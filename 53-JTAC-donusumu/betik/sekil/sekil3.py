"""Şekil 3: koşul etkisi kayıpla büyüyor (yalnız eğitim çevrim hücreleri). Faz 3 (iç hakem incelemesi/G9 düzeltmesi).
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/sekil3.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
eksen adları Büyüklük/birim, panel başlığı kaldırıldı, panel harfi a b). Veri ve hesap aynı.

Kullanım: sekil3.py <plan denetimi egitim_R0_sigma.csv> <yazım çalışması g8_betimsel.log> <cikti klasörü>
Nüfus: plan denetimi egitim_R0_sigma.csv yalnız çevrim hücreleri (d1_egitim.py satır 52: L.tur == "cevrim"; en az 2 kopyası o
kayba ulaşan koşullar; 48 → 33 koşul). Tahminci: koşul ortalamalarının ham SD'si / σw, R0 = ilk CU.
%95 aralıklar: yazım çalışması g8_betimsel.log bölüm B (koşullar yeniden örneklendi, B = 2000; sayı denetimi bağımsız doğruladı). Betik, log'daki
oranın plan denetimi dosyasındaki oranla (2 ondalık) aynı olduğunu denetler. Pilot serisi (başka tahminci) kaldırıldı.
Kesik yatay çizgi: koşul etkisi yokken beklenen oran ≈ 1/√3 (log'daki not; 3 kopya).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import ortak_sekil as O  # noqa: E402

d1_yol, log_yol, cikti = sys.argv[1:4]
O.stil()
d = pd.read_csv(d1_yol)
ilk = d[d.R0 == "ilk"].sort_values("q").reset_index(drop=True)
satirlar = {}
desen = re.compile(r"q=(\d\.\d+)\s+n_kosul=(\d+)\s+sigma_w\(ln\)=([\d.]+)\s+oran=([\d.]+)\s+GA95=\[([\d.]+),\s*([\d.]+)\]")
for i, line in enumerate(open(log_yol, encoding="utf-8", errors="replace"), start=1):
    mm = desen.search(line)
    if mm:
        satirlar[round(float(mm.group(1)), 2)] = (i, int(mm.group(2)), float(mm.group(4)), float(mm.group(5)),
                                                   float(mm.group(6)))
lo, hi = [], []
for _, r in ilk.iterrows():
    k = round(float(r.q), 2)
    sat, n, oran, a, b = satirlar[k]
    assert n == int(r.n_kosul) and abs(oran - round(float(r.oran), 2)) < 0.006, (k, n, oran, r.oran)
    lo.append(a)
    hi.append(b)
ilk["ga_alt"], ilk["ga_ust"] = lo, hi

MAVI, GRI = "#2a78d6", "#52514e"
fig, (a, b) = plt.subplots(1, 2, figsize=(O.W15, 66 * O.MM))
fig.subplots_adjust(left=0.075, right=0.985, bottom=0.17, top=0.93, wspace=0.26)
beklenen = 1 / np.sqrt(3)
a.axhline(beklenen, color=O.IKINCIL, lw=0.7, ls=(0, (3, 2)), zorder=1)
a.text(31.5, beklenen + 0.06, "no condition effect (≈ 1/√3)", ha="right", va="bottom", fontsize=O.PT, color=O.IKINCIL)
for _, r in ilk.iterrows():
    a.plot([100 * r.q, 100 * r.q], [r.ga_alt, r.ga_ust], color=MAVI, lw=1.0, zorder=2)
a.plot(100 * ilk.q, ilk.oran, color=MAVI, marker="s", ms=4.5, mec="white", mew=0.5, lw=1.4, zorder=3,
       label="SD of condition means / σw,\n95% interval")
a.set_xlabel(O.X_KAYIP)
a.set_ylabel("Between-to-within condition spread")
a.set_xlim(3, 32)
a.set_ylim(0, 4.8)
a.legend(loc="upper left")
O.panel_etiket(a, "a", x=-0.13, y=1.0)

b.plot(100 * ilk.q, 100 * ilk.kosul_ort_SD, color=MAVI, marker="o", ms=4, mec="white", mew=0.5,
       label="SD of condition means")
b.plot(100 * ilk.q, 100 * ilk.sigma_w, color=GRI, marker="s", ms=3.5, mfc="white", ls=(0, (3, 1.5)),
       lw=0.9, label="Replicate scatter σw")
b.set_xlabel(O.X_KAYIP)
b.set_ylabel("Spread of $R$ at equal fade/% of $R$")
b.set_xlim(3, 32)
b.set_ylim(0, 10)
b.legend(loc="upper left")
for _, r in ilk.iterrows():
    b.annotate(f"{int(r.n_kosul)}", (100 * r.q, 100 * r.kosul_ort_SD), textcoords="offset points",
               xytext=(0, 5), ha="center", fontsize=O.PT, color=O.IKINCIL)
b.text(0.98, 0.04, "numbers: conditions", transform=b.transAxes, ha="right", fontsize=O.PT, color=O.IKINCIL)
O.panel_etiket(b, "b", x=-0.13, y=1.0)
O.kaydet(fig, cikti, "Sekil3")

m = O.Manifest("Sekil3", __file__, [d1_yol, log_yol])
for _, r in ilk.iterrows():
    q = round(float(r.q), 2)
    m.ekle(f"oran q={q}", float(r.oran), d1_yol, f"R0=ilk, q={q}, oran")
    m.ekle(f"oran %95 GA q={q}", f"{r.ga_alt:.2f}–{r.ga_ust:.2f}", log_yol, f"satır {satirlar[q][0]} (bölüm B)")
    m.ekle(f"koşul ort. SD (%R) q={q}", float(100 * r.kosul_ort_SD), d1_yol, f"R0=ilk, q={q}, kosul_ort_SD×100")
    m.ekle(f"σw (%R) q={q}", float(100 * r.sigma_w), d1_yol, f"R0=ilk, q={q}, sigma_w×100")
    m.ekle(f"koşul sayısı q={q}", int(r.n_kosul), d1_yol, f"R0=ilk, q={q}, n_kosul")
m.ekle("koşul etkisi yokken beklenen oran", float(beklenen), log_yol, "bölüm B notu: 1/sqrt(3) = 0.58")
m.ekle("nüfus", "yalnız çevrim (d1_egitim.py satır 52: L.tur == 'cevrim')", d1_yol, "betik d1_egitim.py")
m.yaz(cikti)
