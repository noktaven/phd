"""Veri kalitesi denetimi - adim 4: kendi tablom (g3_cu_R.csv) ile onceki tablo (kit_cu_R.csv) karsilastirmasi.

Kullanim: python g3_04_karsilastir.py <cikti_klasoru> <kit_cu_R.csv> <kit_cu.csv>
CU 0'da ayni SOC icin iki RT olcumu olan hucrelerde ana tabloda SON olcum tutulur (tam 10-90 dizisinin
parcasi); ilk olcum tekrarlanabilirlik icin ayrica yazilir.
"""
import sys, os
import numpy as np
import pandas as pd

od, f_old, f_cu_old = sys.argv[1:4]
m = pd.read_csv(os.path.join(od, "g3_cu_R.csv"))
m = m.sort_values(["hucre", "cu", "soc_nom", "ts0"])
first = m[m.duplicated(["hucre", "cu", "soc_nom"], keep="last")]
mine = m.drop_duplicates(["hucre", "cu", "soc_nom"], keep="last").copy()
mine["cu"] = mine.cu.astype(int)
mine.to_csv(os.path.join(od, "g3_direnc_tablosu.csv"), index=False)

# tekrar olcum (ayni CU, ayni SOC, saatler arayla)
rep = first.merge(mine, on=["hucre", "cu", "soc_nom"], suffixes=("_ilk", "_son"))
rep["dt_h"] = (rep.ts0_son - rep.ts0_ilk) / 3600
for c in ["R_10ms", "R_100ms", "R_1s", "R_10s", "Rd_1s"]:
    rep[f"{c}_fark_yuzde"] = 100 * (rep[f"{c}_son"] / rep[f"{c}_ilk"] - 1)
rep.to_csv(os.path.join(od, "g3_tekrar_olcum_cu0.csv"), index=False)

old = pd.read_csv(f_old)
old["cu"] = old.cu.astype(int)
j = mine.merge(old, left_on=["hucre", "cu", "soc_nom"], right_on=["hucre", "cu", "soc"],
               how="outer", suffixes=("", "_eski"), indicator=True)
lines = []
lines.append(f"benim satir={len(mine)} eski satir={len(old)}")
lines.append(f"birlesim: {j['_merge'].value_counts().to_dict()}")
b = j[j._merge == "both"].copy()
pairs = [("R_10ms", "R_10ms_eski"), ("R_100ms", "R_100ms_eski"), ("R_1s", "R_1s_eski"),
         ("R_10s", "R_10s_eski"), ("Rd_1s", "Rd_1s_eski"), ("r_ref_1s", "r_ref_1s_kayit"),
         ("r_ref_10ms", "r_ref_10ms_eski"), ("cap_meas_Ah", "cap_Ah"), ("gecikme_h", "gecikme_h_eski"),
         ("t_avg", "t_pls")]
rows = []
for a, o in pairs:
    if o not in b.columns:
        lines.append(f"sutun yok: {o}")
        continue
    d = b[a] - b[o]
    rel = 100 * d / b[o]
    ad = d.abs()
    rows.append(dict(benim=a, eski=o, n=int(d.notna().sum()), fark_ortalama=d.mean(), fark_ortanca=d.median(),
                     mutlak_fark_ortanca=ad.median(), mutlak_fark_p95=ad.quantile(0.95), mutlak_fark_max=ad.max(),
                     goreli_yuzde_p95=rel.abs().quantile(0.95), goreli_yuzde_max=rel.abs().max(),
                     birebir_esit_1e9=int((ad < 1e-9).sum()), n_fark_gt_0_01=int((ad > 0.01).sum())))
cmp = pd.DataFrame(rows)
cmp.to_csv(os.path.join(od, "g3_karsilastirma_ozet.csv"), index=False)
lines.append(cmp.to_string())
# farkli satirlari yaz
diffmask = np.zeros(len(b), bool)
for a, o in pairs:
    if o in b.columns:
        diffmask |= ((b[a] - b[o]).abs() > 1e-6).fillna(True).values
cols = ["hucre", "cu", "soc_nom", "ts0", "gecikme_h", "gecikme_h_eski"] + [c for p in pairs for c in p if c in b.columns]
b.loc[diffmask, list(dict.fromkeys(cols))].to_csv(os.path.join(od, "g3_karsilastirma_farkli_satirlar.csv"), index=False)
lines.append(f"herhangi bir sutunda >1e-6 farkli satir: {int(diffmask.sum())}")
only = j[j._merge != "both"][["hucre", "cu", "soc_nom", "soc", "_merge"]]
only.to_csv(os.path.join(od, "g3_karsilastirma_tek_tarafli.csv"), index=False)
# CU 0 tekrar: eski tablo hangi olcumu almis?
if len(rep):
    k = rep.merge(old, left_on=["hucre", "cu", "soc_nom"], right_on=["hucre", "cu", "soc"])
    ilk = int(((k.R_1s_ilk - k.R_1s).abs() < 1e-9).sum()); son = int(((k.R_1s_son - k.R_1s).abs() < 1e-9).sum())
    lines.append(f"CU0 cift olcum: {len(rep)} cift; eski tablo ilkini {ilk}, sonuncusunu {son} kez almis")
    lines.append("tekrar olcum goreli fark (son/ilk-1, %): " + rep[[c for c in rep.columns if c.endswith('_fark_yuzde')]]
                 .describe(percentiles=[.05, .5, .95]).round(2).to_string())
# kapasite tablosu karsilastirmasi (kit_cu.csv)
cu_old = pd.read_csv(f_cu_old)
cap = pd.read_csv(os.path.join(od, "g3_kapasite.csv"))
c2 = cap.merge(cu_old, on=["hucre", "cu"], how="outer", suffixes=("", "_eski"), indicator=True)
lines.append(f"kapasite birlesim: {c2['_merge'].value_counts().to_dict()}")
cb = c2[c2._merge == "both"]
for a in ["cap_meas_Ah", "cap_est_Ah"]:
    d = (cb[a] - cb.cap_Ah).abs()
    lines.append(f"{a} - kit_cu.cap_Ah: mutlak fark ortanca={d.median():.6g} max={d.max():.6g} esit(<1e-6)={int((d<1e-6).sum())}/{len(cb)}")
lines.append(f"efc fark max={(cb.efc-cb.efc_eski).abs().max():.4g}; gun fark max={(cb.gun-cb.gun_eski).abs().max():.4g}")
with open(os.path.join(od, "g3_karsilastirma_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
