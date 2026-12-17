"""Ek S5 (zaman ölçeği ayrıştırması), Ek S7 (güç/ısı tablosu), Ek S8 (WLTC koşul tanımı tablosu); uçtan uca sınama çıktıları.

Kullanım: ek_g6.py <uçtan uca sınama zaman_olcegi.csv> <uçtan uca sınama guc_isi.csv> <uçtan uca sınama guc_isi_mutlak_ornek.csv> <uçtan uca sınama wltc_kosul_eoc.csv> <cikti>
S5: kume = cevrim (eğitim çevrim hücreleri). (a) bileşen başına σb/σw ve %95 aralığı (olcu = pay_c*), (b) koşullar
    arası varyans payı (olcu = varyans_payi_c1..c3; aralık = oran_GA sütunu). c1 ≤ 10 ms, c2 10–100 ms, c3 0,1–1 s,
    c4 1–10 s. c4 R_1s'in dışında; (b)'de yok.
S7: guc_isi.csv, olcum = ham, parameter_id = hepsi; tek eğri ve ANA_B2. Mutlak örnek %30.
S8: wltc_kosul_eoc.csv; WLTC koşulları ve direnç modeli çalışması ikiz eşlemesi (rapor §B). Uydurma yok.
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/ek_g6.py kopyası; yalnız S5 şekli üretilir (S7, S8 tabloları
şekil değil, adım 09 çıktısı geçerli; giriş argümanları aynı kaldı). Biçim: 174 mm, yazı 8 pt, eksen adları
Büyüklük/birim, panel başlıkları kaldırıldı. Veri ve hesap aynı.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import ortak_sekil as O  # noqa: E402

zaman_yol, guc_yol, mutlak_yol, eoc_yol, cikti = sys.argv[1:6]
O.stil()


def ga(s):
    s = str(s).replace("−", "-")
    i = s.index("–") if "–" in s else s.index("-", 1)
    return float(s[:i]), float(s[i + 1:])


# ---------------- S5
Z = pd.read_csv(zaman_yol)
Z = Z[Z.kume == "cevrim"]
BIL = [("c1_10ms", "≤ 10 ms", "#2a78d6", "o"), ("c2_10-100ms", "10–100 ms", "#eb6834", "s"),
       ("c3_100ms-1s", "0.1–1 s", "#1baf7a", "^"), ("c4_1-10s", "1–10 s (outside R_1s)", "#6250d6", "D")]
qs = sorted(Z.q.unique())
fig, (a, b) = plt.subplots(1, 2, figsize=(O.W15, 74 * O.MM))
fig.subplots_adjust(left=0.08, right=0.985, bottom=0.15, top=0.95, wspace=0.27)
m5 = O.Manifest("EkS5", __file__, [zaman_yol])
for k, (c, ad, renk, mk) in enumerate(BIL + [("R1s_toplam", "R_1s total", O.MUREKKEP, "_")]):
    d = Z[Z.olcu == f"pay_{c}"].sort_values("q")
    x = 100 * d.q.values + (k - 2) * 0.6
    for xx, g_ in zip(x, d.oran_GA):
        lo, hi = ga(g_)
        a.plot([xx, xx], [lo, hi], color=renk, lw=0.8)
    a.plot(x, d.oran, color=renk, marker=mk, ms=4 if mk != "_" else 7, mew=1.2 if mk == "_" else 0.4,
           mec=renk if mk == "_" else "white", lw=0.8, ls="-" if mk != "_" else "none", label=ad)
    for _, r in d.iterrows():
        m5.ekle(f"σb/σw {c} q={r.q}", float(r.oran), zaman_yol, f"kume=cevrim, olcu=pay_{c}, q={r.q} (GA {r.oran_GA})")
a.axhline(1, color=O.IZGARA, lw=0.8, zorder=0)
a.set_xticks([100 * q for q in qs])
a.set_xlabel(O.X_KAYIP)
a.set_ylabel(r"$\sigma_b/\sigma_w$ of the resistance component")
a.legend(loc="upper left", labelspacing=0.25, handletextpad=0.3, borderaxespad=0.2)
O.panel_etiket(a, "a", x=-0.16, y=1.0)
for k, (c, ad, renk, mk) in enumerate(BIL[:3]):
    d = Z[Z.olcu == f"varyans_payi_{c}"].sort_values("q")
    x = 100 * d.q.values + (k - 1) * 0.7
    for xx, g_ in zip(x, d.oran_GA):
        lo, hi = ga(g_)
        b.plot([xx, xx], [lo, hi], color=renk, lw=0.8)
    b.plot(x, d.ort, color=renk, marker=mk, ms=4, mec="white", mew=0.4, lw=0.8, label=ad)
    for _, r in d.iterrows():
        m5.ekle(f"varyans payı {c} q={r.q}", float(r.ort), zaman_yol,
                f"kume=cevrim, olcu=varyans_payi_{c}, q={r.q}, ort (GA {r.oran_GA})")
b.axhline(0, color=O.IZGARA, lw=0.8, zorder=0)
b.set_xticks([100 * q for q in qs])
b.set_xlabel(O.X_KAYIP)
b.set_ylabel("Share of between-condition variance")
b.legend(loc="upper right", labelspacing=0.25, handletextpad=0.3, borderaxespad=0.2)
O.panel_etiket(b, "b", x=-0.16, y=1.0)
O.kaydet(fig, cikti, "EkS5")
s30 = Z[(Z.q == 0.3) & Z.olcu.isin(["varyans_payi_c2_10-100ms", "varyans_payi_c3_100ms-1s"])].ort.sum()
m5.ekle("q=0.3 varyans payı c2 + c3 (10 ms–1 s)", float(s30), zaman_yol, "kume=cevrim, q=0.3, varyans_payi_c2 + c3 (G7 toplamı)")
nk = Z[(Z.olcu == "pay_R1s_toplam")].set_index("q").n_kosul
m5.ekle("koşul sayısı q=0.1/0.2/0.3", "/".join(str(int(nk[q])) for q in qs), zaman_yol, "olcu=pay_R1s_toplam, n_kosul")
m5.yaz(cikti)

print("S5 tamam (Adım 53: S7 ve S8 tabloları bu kopyada üretilmez)")
