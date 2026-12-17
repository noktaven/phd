"""Veri kalitesi denetimi - adim 10: kapasite olcumlerini zaman damgasiyla eslestir; onceki tablonun hucre ici sirali CU numarasi ile
kuresel CU numarasi arasindaki farki listele. Kullanim: python g3_10_cu_numara.py <cikti_klasoru> <kit_cu.csv>"""
import sys, os, pandas as pd
od, f = sys.argv[1:3]
a = pd.read_csv(os.path.join(od, "g3_kapasite.csv"))
b = pd.read_csv(f)
m = a.merge(b, left_on=["hucre", "ts_cap_son"], right_on=["hucre", "timestamp_s"], how="outer", suffixes=("", "_eski"), indicator=True)
lines = [f"zaman damgasiyla eslesme: {m._merge.value_counts().to_dict()}",
         f"kapasite birebir esit: {int(((m.cap_meas_Ah - m.cap_Ah).abs() < 1e-9).sum())} / {int((m._merge=='both').sum())}"]
d = m[(m._merge == "both") & (m.cu != m.cu_eski)][["hucre", "cu", "cu_eski", "gun", "cap_meas_Ah"]]
lines.append(f"CU numarasi farkli satir: {len(d)} ; hucre: {d.hucre.nunique()} ; fark dagilimi {(d.cu - d.cu_eski).value_counts().to_dict()}")
first = d.groupby("hucre").cu.min()
lines.append("hucre basina ilk farkli kuresel CU: " + ", ".join(f"{h}:{c}" for h, c in first.items()))
d.to_csv(os.path.join(od, "g3_cu_numara_farki.csv"), index=False)
open(os.path.join(od, "g3_cu_numara_log.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
