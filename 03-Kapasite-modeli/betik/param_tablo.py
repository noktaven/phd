"""Parametre tablosu: tez + verilen json'lar. Kullanım: python param_tablo.py <cikti.csv> ad=json ..."""
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f056_hizli as fh  # noqa: E402

rows = {"tez": dict(zip(fh.PNAMES, fh.TEZ))}
meta = {"tez": {}}
for a in sys.argv[2:]:
    ad, p = a.split("=", 1)
    j = json.load(open(p, encoding="utf8"))
    rows[ad] = j["param"]
    meta[ad] = {"rmse_egitim_tum": j.get("rmse_egitim_tum"), "rmse_egitim_70": j.get("rmse_egitim_70"),
                "egitim": j.get("egitim"), "baslangic": j.get("baslangic"), "nfev": j.get("nfev")}
df = pd.DataFrame(rows)
df.index.name = "degisken"
m = pd.DataFrame(meta)
pd.concat([df, m]).to_csv(sys.argv[1])
print(pd.concat([df, m]).to_string())
