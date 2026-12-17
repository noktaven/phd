"""Tablo 2 (eski Tablo 1; iç hakem incelemesi madde 10): veri ve koşullar (tür, koşul, hücre, CU, ulaşılan kayıp).

Kullanım: tablo1.py <kit_kosul.csv> <kit_cu_R.csv> <veri kalitesi denetimi g3_hucre_sayilari_tur.csv> <cikti>
Kayıp = 1 − C/C0 (C0 = hücrenin ilk CU kapasitesi). CU sayısı: kapasitesi olan CU. Eşik sayıları: veri kalitesi denetimi tanımıyla,
eşik R_1s (SOC %50) ölçümü olan bir CU'da geçilmiş sayılır. Veri kalitesi denetimi tür tablosuyla çapraz denetlenir.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ortak_sekil as O  # noqa: E402

kos_yol, cu_yol, g3_yol, cikti = sys.argv[1:5]
kos = pd.read_csv(kos_yol)
cu = pd.read_csv(cu_yol)
s50 = cu[cu.soc == 50].sort_values(["hucre", "cu"]).copy()
s50["C0"] = s50.groupby("hucre").cap_Ah.transform("first")
s50["x"] = 1 - s50.cap_Ah / s50.C0
s50 = s50.merge(kos[["parameter_id", "tur"]], on="parameter_id")
hc = s50.groupby("hucre").agg(tur=("tur", "first"), n_cu=("cu", "nunique"), gun=("gun", "max"), efc=("efc", "max"),
                              xmax=("x", "max"))
hR = s50.dropna(subset=["R_1s"]).groupby("hucre").x.max()
hc["xmax_R"] = hR
FAK = {"takvim": "T: 0/10/25/40 °C; storage SOC: 10/50/90/100%",
       "cevrim": "T: 0/10/25/40 °C; SOC window: 0–100/10–100/10–90%; charge/discharge: 0.33/0.33, 0.33/1, 1/1, 1.67/1 C",
       "WLTC": "T: 0/10/25/40 °C; WLTC discharge; SOC window 10–100/10–90%; charge 0.33 or 1.67 C"}
AD = {"takvim": "Calendar", "cevrim": "Cycling (constant current)", "WLTC": "WLTC driving profile (test only)"}
rows = []
for tur in ["takvim", "cevrim", "WLTC"]:
    d = hc[hc.tur == tur]
    rows.append({
        "Test type": AD[tur], "Conditions": int(kos[kos.tur == tur].shape[0]), "Cells": len(d),
        "Stress factors": FAK[tur],
        "Check-ups per cell, median (range)": f"{np.median(d.n_cu):g} ({d.n_cu.min()}–{d.n_cu.max()})",
        "Longest test (days)": f"{d.gun.max():.0f}",
        "EFC at last check-up, median": f"{np.median(d.efc):.0f}",
        "Max. capacity fade per cell, median (range) (%)":
            f"{100 * np.median(d.xmax):.1f} ({100 * d.xmax.min():.1f}–{100 * d.xmax.max():.1f})",
        "Cells ≥ 20% / ≥ 30% fade": f"{int((d.xmax_R >= 0.2).sum())} / {int((d.xmax_R >= 0.3).sum())}",
    })
T = pd.DataFrame(rows)
T.to_csv(os.path.join(cikti, "Tablo2.csv"), index=False)
O.md_tablo(T, os.path.join(cikti, "Tablo2.md"), notlar=[
    ": Table 2. Test matrix of the open KIT dataset (LG INR18650HG2, 3 replicates per condition). Fade x = 1 − C/C0 "
    "with C0 from each cell's first check-up; threshold counts use check-ups with a resistance measurement. "
    "WLTC cells were not used in any model fit."])

g3 = pd.read_csv(g3_yol).set_index("tur")
m = O.Manifest("Tablo2", __file__, [kos_yol, cu_yol, g3_yol])
for tur in ["takvim", "cevrim", "WLTC"]:
    d = hc[hc.tur == tur]
    for ad, benim, g3s in [("≥20 %", int((d.xmax_R >= 0.2).sum()), "kayip_ge_20"),
                           ("≥30 %", int((d.xmax_R >= 0.3).sum()), "kayip_ge_30"),
                           ("hücre", len(d), "hucre"), ("CU ortanca", float(np.median(d.n_cu)), "cu_ortanca")]:
        g3v = g3.loc[tur, g3s]
        m.ekle(f"{tur} {ad}", benim, cu_yol, f"tur={tur}")
        m.ekle(f"{tur} {ad} (G3 denetim)", float(g3v), g3_yol, f"tur={tur}, {g3s}")
        print(tur, ad, benim, "G3:", g3v)
m.yaz(cikti)
