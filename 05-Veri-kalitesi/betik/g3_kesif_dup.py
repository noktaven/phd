import sys, os, pandas as pd, numpy as np
od = sys.argv[1]
m = pd.read_csv(os.path.join(od, "g3_cu_R.csv"))
d = m[m.duplicated(["hucre", "cu", "soc_nom"], keep=False)]
print(d.groupby("soc_nom").size())
print(d.groupby("cu").size())
print(d[["hucre", "cu", "soc_nom", "ts0", "gecikme_h", "R_1s", "r_ref_1s", "t_avg"]].head(30).to_string())
g = d.groupby(["hucre", "cu", "soc_nom"]).ts0.agg(lambda s: (s.max() - s.min()) / 3600)
print("ayni grupta zaman farki (h):", g.describe().to_dict())
pw = pd.read_csv(os.path.join(od, "pls_genis.csv.gz"), usecols=[f"v{k:02d}" for k in range(0, 10)] + ["is_rt"])
pw = pw[pw.is_rt == 1]
dv = np.diff(pw[[f"v{k:02d}" for k in range(3, 10)]].values, axis=1)
print("monoton degil, adim (3->4 ... 8->9):", (dv < -0.0002).sum(axis=0))
