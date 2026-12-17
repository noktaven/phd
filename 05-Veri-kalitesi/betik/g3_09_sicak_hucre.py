"""Veri kalitesi denetimi - adim 9: RT darbesinde 25 C'den >1,5 K sapan olcumler hangi hucre/slave/havuzda? Kullanim: python g3_09_sicak_hucre.py <cikti_klasoru>"""
import sys, os, pandas as pd
od = sys.argv[1]
R = pd.read_csv(os.path.join(od, "g3_direnc_tablosu.csv"))
cfg = pd.read_csv(os.path.join(od, "g3_cfg_hucre.csv"))[["hucre", "age_temp", "age_type"]]
M = R[R.soc_nom == 50].merge(cfg, on="hucre")
w = M[(M.t_avg - 25).abs() > 1.5]
lines = [f"|t-25|>1,5 K SOC50 olcum: {len(w)}",
         "cu haric 27: " + str(w[w.cu != 27].groupby(["age_temp", "slave"]).size().to_dict()),
         "cu27: " + str(w[w.cu == 27].groupby(["age_temp"]).size().to_dict()),
         "sicak (>26,5 C) olcum hucre listesi: " + str(sorted(w[w.t_avg > 26.5].hucre.unique().tolist())),
         "ilgili hucrelerin yaslanma sicakligi: " + str(w[w.t_avg > 26.5].drop_duplicates('hucre').age_temp.value_counts().to_dict()),
         "cu27'de yaslanma sicakligina gore t_avg ortancasi: " + str(M[M.cu == 27].groupby('age_temp').t_avg.median().to_dict())]
open(os.path.join(od, "g3_sicak_hucre_log.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
