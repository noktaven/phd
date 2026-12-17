"""Şekil 1: deney matrisi ve ulaşılan en büyük kapasite kaybı.
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/sekil1.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
eksen adları Büyüklük/birim, panel başlıkları kaldırıldı, panel harfi a b c). Veri ve hesap aynı.

Kullanım: sekil1.py <kit_kosul.csv> <kit_cu_R.csv> <g3_hucre_sayilari_kosul.csv> <cikti klasörü>
Hücre başına en büyük kayıp = max_CU (1 − C/C0), C0 = hücrenin ilk CU kapasitesi.
Isı haritasının rengi ve yazısı: koşulun üç kopyasının ortancası. Yazının altı: kopya sayısı.
Veri kalitesi denetiminin koşul tablosuyla (kayip_max_min/max) çapraz denetlenir; fark rapora yazılır.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402

import ortak_sekil as O  # noqa: E402

kosul_yol, cu_yol, g3_yol, cikti = sys.argv[1:5]
O.stil()
kos = pd.read_csv(kosul_yol)
cu = pd.read_csv(cu_yol)

cap = cu.drop_duplicates(["hucre", "cu"])[["hucre", "cu", "cap_Ah", "parameter_id"]].sort_values(["hucre", "cu"])
cap["C0"] = cap.groupby("hucre").cap_Ah.transform("first")
cap["x"] = 1 - cap.cap_Ah / cap.C0
hx = cap.groupby("hucre").agg(pid=("parameter_id", "first"), xmax=("x", "max")).reset_index()
kx = hx.groupby("pid").agg(n=("xmax", "size"), med=("xmax", "median"), lo=("xmax", "min"),
                           hi=("xmax", "max")).reset_index()
kx = kx.merge(kos, left_on="pid", right_on="parameter_id")
kx.to_csv(os.path.join(cikti, "Sekil1_veri.csv"), index=False)

# Veri kalitesi denetimi ile çapraz denetim
g3 = pd.read_csv(g3_yol)
cmp_ = kx.merge(g3[["parameter_id", "kayip_max_min", "kayip_max_max"]], on="parameter_id")
d_lo = (cmp_.lo - cmp_.kayip_max_min).abs().max()
d_hi = (cmp_.hi - cmp_.kayip_max_max).abs().max()
print(f"G3 ile en büyük fark: alt {d_lo:.2e}, üst {d_hi:.2e}")

cmap = O.bos_beyaz(LinearSegmentedColormap.from_list("mor", ["#f3f1fb", "#b9b0ea", "#6250d6", "#2e2178"]))
norm = Normalize(0, 0.6)

cev_sut = []
for w in [(0.0, 100.0), (10.0, 100.0), (10.0, 90.0)]:
    for cd in [(0.33, 0.33), (0.33, 1.0), (1.0, 1.0), (1.67, 1.0)]:
        cev_sut.append((w, cd))

fig = plt.figure(figsize=(O.W2, 86 * O.MM))
gs = fig.add_gridspec(1, 4, width_ratios=[4, 12, 3, 0.35], wspace=0.12, left=0.085, right=0.925,
                      bottom=0.30, top=0.88)
axes = [fig.add_subplot(gs[0, i]) for i in range(3)]
cax = fig.add_subplot(gs[0, 3])


def ciz(ax, satirlar):
    """satirlar: her T için sütun listesindeki koşul satırları (ya da None)."""
    M = np.full((4, len(satirlar[0])), np.nan)
    for i, row in enumerate(satirlar):
        for j, r in enumerate(row):
            if r is not None:
                M[i, j] = r.med
    ax.imshow(M, cmap=cmap, norm=norm, aspect="auto", interpolation="none")
    for i, row in enumerate(satirlar):
        for j, r in enumerate(row):
            if r is None:
                continue
            renk = "white" if r.med > 0.30 else O.MUREKKEP
            ax.text(j, i - 0.12, f"{100 * r.med:.0f}", ha="center", va="center", fontsize=O.PT, color=renk)
            ax.text(j, i + 0.27, f"n={int(r.n)}", ha="center", va="center", fontsize=O.PT, color=renk)
    ax.set_yticks(range(4))
    ax.set_yticklabels([f"{int(t)}" for t in O.T_SIRA])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_xticks(np.arange(-0.5, M.shape[1], 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 4, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.5)
    ax.tick_params(which="minor", length=0)


def bul(**kw):
    d = kx
    for k, v in kw.items():
        d = d[np.isclose(d[k], v)] if isinstance(v, float) else d[d[k] == v]
    return d.iloc[0] if len(d) else None


# (a) takvim
socs = [10.0, 50.0, 90.0, 100.0]
ciz(axes[0], [[bul(tur="takvim", T=t, age_soc=s) for s in socs] for t in O.T_SIRA])
axes[0].set_xticks(range(4))
axes[0].set_xticklabels([f"{int(s)}" for s in socs])
axes[0].set_xlabel("Storage SOC/%")
axes[0].set_ylabel("Aging temperature/°C")

# (b) çevrim
ciz(axes[1], [[bul(tur="cevrim", T=t, soc_min=w[0], soc_max=w[1], chg=cd[0], dch=cd[1])
               for (w, cd) in cev_sut] for t in O.T_SIRA])
axes[1].set_xticks(range(12))
axes[1].set_xticklabels([f"{cd[0]:g}/{cd[1]:g}" for (_, cd) in cev_sut], rotation=90)
axes[1].set_xlabel("Charge and discharge rate/C")
axes[1].set_yticklabels([])
for k, w in enumerate(["SOC 0–100%", "SOC 10–100%", "SOC 10–90%"]):
    axes[1].text(4 * k + 1.5, -0.58, w, ha="center", va="bottom", fontsize=O.PT, color=O.IKINCIL)
    if k:
        axes[1].axvline(4 * k - 0.5, color="white", lw=3)

# (c) WLTC
prof = [(2.0, "10–100, 0.33"), (3.0, "10–90, 0.33"), (4.0, "10–90, 1.67")]
ciz(axes[2], [[bul(tur="WLTC", T=t, age_profile=p) for p, _ in prof] for t in O.T_SIRA])
axes[2].set_xticks(range(3))
axes[2].set_xticklabels([a for _, a in prof], rotation=90)
axes[2].set_xlabel("SOC window/%, charge rate/C")
axes[2].set_yticklabels([])

for ax, h in zip(axes, "abc"):
    bb = ax.get_position()
    fig.text(bb.x0 - (0.075 if h == "a" else 0.008), 0.985, h, fontsize=O.PT_PANEL, fontweight="bold", va="top")

cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax)
cb.set_label("Maximum capacity fade reached/%")
cb.set_ticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
cb.set_ticklabels(["0", "10", "20", "30", "40", "50", "60"])
cb.outline.set_visible(False)
O.kaydet(fig, cikti, "Sekil1")

# manifest: başlıktaki sayılar
m = O.Manifest("Sekil1", __file__, [kosul_yol, cu_yol, g3_yol])
v = os.path.join(cikti, "Sekil1_veri.csv")
m.ekle("koşul sayısı", len(kx), v, "satır sayısı")
m.ekle("hücre sayısı", int(kx.n.sum()), v, "n sütunu toplamı")
for tur in ["takvim", "cevrim", "WLTC"]:
    d = kx[kx.tur == tur]
    m.ekle(f"{tur}: ortanca en büyük kayıp, en az", float(d.med.min()), v, f"tur={tur}, med min")
    m.ekle(f"{tur}: ortanca en büyük kayıp, en çok", float(d.med.max()), v, f"tur={tur}, med max")
m.ekle("G3 ile en büyük fark (alt/üst)", f"{d_lo:.2e}/{d_hi:.2e}", g3_yol, "kayip_max_min, kayip_max_max")
m.yaz(cikti)
