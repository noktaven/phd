"""Veri kalitesi denetimi - adim 4b: tek tarafli satirlarin nedeni. Eski tabloda olup bende olmayan satirlarin degerleri;
olcum degeriyle (hucre, SOC, R_1s) eslestirince CU numarasi farki mi yoksa farkli esleme mi?
Kullanim: python g3_04b_tek_tarafli.py <cikti_klasoru> <kit_cu_R.csv>
"""
import sys, os
import numpy as np
import pandas as pd

od, f_old = sys.argv[1:3]
mine = pd.read_csv(os.path.join(od, "g3_direnc_tablosu.csv"))
allrt = pd.read_csv(os.path.join(od, "g3_cu_R.csv"))
old = pd.read_csv(f_old)
tt = pd.read_csv(os.path.join(od, "g3_karsilastirma_tek_tarafli.csv"))
ro = tt[tt._merge == "right_only"].merge(old, left_on=["hucre", "cu", "soc"], right_on=["hucre", "cu", "soc"])
print("eski-tek satir:", len(ro), " R_1s NaN olan:", int(ro.R_1s.isna().sum()))
# deger eslestirme: eski satirin R_1s'i benim butun RT olcumlerimde (ayni hucre, SOC) var mi?
allrt["key"] = allrt.hucre + "_" + allrt.soc_nom.astype(int).astype(str) + "_" + allrt.R_1s.round(6).astype(str)
ro["key"] = ro.hucre + "_" + ro.soc.astype(int).astype(str) + "_" + ro.R_1s.round(6).astype(str)
k = ro.merge(allrt[["key", "cu", "ts0", "gecikme_h", "ts_cap_son"]], on="key", how="left", suffixes=("_eski", "_benim"))
k["dt_eski_gecikme"] = k.gecikme_h_eski if "gecikme_h_eski" in k else np.nan
print(k[["hucre", "soc", "cu_eski", "cu_benim", "gecikme_h_eski", "gecikme_h_benim", "cap_Ah", "R_1s"]].to_string())
k.to_csv(os.path.join(od, "g3_tek_tarafli_neden.csv"), index=False)
# eski tablo: ayni olcum iki CU'ya birden baglanmis mi?
old["key"] = old.hucre + "_" + old.soc.astype(int).astype(str) + "_" + old.R_1s.round(6).astype(str)
d = old[old.duplicated("key", keep=False) & old.R_1s.notna()].sort_values(["key", "cu"])
print("eski tabloda ayni darbe olcumu birden cok satirda:", len(d))
print(d[["hucre", "cu", "soc", "cap_Ah", "gecikme_h", "R_1s"]].head(40).to_string())
d.to_csv(os.path.join(od, "g3_eski_tabloda_tekrarlanan_olcum.csv"), index=False)
print("eski tabloda gecikme_h dagilimi:", old.gecikme_h.describe().to_dict())
print("eski tabloda gecikme_h > 48:", int((old.gecikme_h > 48).sum()))
print(old[old.gecikme_h > 48][["hucre", "cu", "soc", "gecikme_h", "cap_Ah", "R_1s"]].to_string())
