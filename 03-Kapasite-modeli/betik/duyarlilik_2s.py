"""WLTC girdisi duyarlılığı: 30 s ortalama (tezdeki) ile 2 s ham LOG_AGE arasında koşul RMSE% farkı.
Kullanım: python duyarlilik_2s.py <wltc2s_npy> <tum30_npy> <cikti.csv> ad=json|TEZ ...
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f056_hizli as fh  # noqa: E402

v2 = fh.Veri(sys.argv[1])
v30 = fh.Veri(sys.argv[2])
c30 = np.array([c for c in range(len(v30.cell_pid)) if v30.cell_pid[c] >= 65])
rows = {}
for a in sys.argv[4:]:
    ad, p = a.split("=", 1)
    par = fh.TEZ if p == "TEZ" else np.array([json.load(open(p, encoding="utf8"))["param"][k] for k in fh.PNAMES])
    for lab, v, cells in [("2s", v2, None), ("30s", v30, c30)]:
        cap = v.kapasite(par, cells).copy()
        per, tot = fh.rmse_tablosu(v, cap, set(range(65, 77)), cells)
        for pid, (x, y) in per.items():
            r = rows.setdefault(pid, {"parameter_id": pid})
            r[f"{ad}_{lab}_tum"] = 100 * x
            r[f"{ad}_{lab}_70"] = 100 * y
        print(ad, lab, f"WLTC RMSE%tot {100 * tot[0]:.3f} / {100 * tot[1]:.3f}")
pd.DataFrame(list(rows.values())).sort_values("parameter_id").to_csv(sys.argv[3], index=False)
