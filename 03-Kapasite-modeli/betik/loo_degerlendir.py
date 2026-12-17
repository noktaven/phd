"""Bir-koşul-dışarıda sonuçları: dışarıda bırakılan koşulun RMSE%'si (LOO) ile aynı koşulun donmuş 64 uydurmasındaki
(örneklem içi) RMSE%'si. Kullanım: python loo_degerlendir.py <tum_npy> <loo_klasoru> <param_uyd64.json> <cikti.csv>
"""
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f056_hizli as fh  # noqa: E402

v = fh.Veri(sys.argv[1])
base = np.array([json.load(open(sys.argv[3], encoding="utf8"))["param"][k] for k in fh.PNAMES])
cap0 = v.kapasite(base).copy()
per0, _ = fh.rmse_tablosu(v, cap0, set(range(1, 77)))
rows = []
for f in sorted(glob.glob(os.path.join(sys.argv[2], "loo*.json"))):
    p = int(re.search(r"loo(\d+)\.json", f).group(1))
    j = json.load(open(f, encoding="utf8"))
    par = np.array([j["param"][k] for k in fh.PNAMES])
    cells = np.array([c for c in range(len(v.cell_pid)) if v.cell_pid[c] == p])
    cap = v.kapasite(par, cells).copy()
    per, _ = fh.rmse_tablosu(v, cap, {p}, cells)
    rows.append({"parameter_id": p, "rmse_loo_tum": 100 * per[p][0], "rmse_loo_70": 100 * per[p][1],
                 "rmse_ic_tum": 100 * per0[p][0], "rmse_ic_70": 100 * per0[p][1],
                 "egitim63_rmse": 100 * j["rmse_egitim_tum"], "nfev": j["nfev"]})
d = pd.DataFrame(rows)
d.to_csv(sys.argv[4], index=False)
q = lambda x: np.sqrt(np.mean(np.asarray(x) ** 2))  # noqa: E731
print(len(d), "koşul; RMSE%tot (karesel ort.) LOO", round(q(d.rmse_loo_tum), 3), "/", round(q(d.rmse_loo_70), 3),
      "; örneklem içi", round(q(d.rmse_ic_tum), 3), "/", round(q(d.rmse_ic_70), 3))
