"""B adımı: tezin parametreleriyle model_f056 hata tablosu (tezin tanımı).
Kullanım: python yeniden_uret.py <tum.npz> <cikti_klasoru>
"""
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f056_hizli as fh  # noqa: E402

v = fh.Veri(sys.argv[1])
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
t0 = time.time()
cap = v.kapasite(fh.TEZ)
t1 = time.time()
cap = v.kapasite(fh.TEZ)
t2 = time.time()
print(f"ilk çağrı (derleme dahil) {t1 - t0:.1f} s, ikinci {t2 - t1:.3f} s")
pids = set(int(p) for p in v.cell_pid)
per, tot = fh.rmse_tablosu(v, cap, pids)
rows = []
for p, (a, b) in per.items():
    rows.append({"parameter_id": p, "tur": "takvim" if p <= 16 else ("cevrim" if p <= 64 else "WLTC"),
                 "rmse_tum_yuzde": 100 * a, "rmse_70_yuzde": 100 * b})
df = pd.DataFrame(rows)
df.to_csv(os.path.join(out, "B_tez_param_kosul_hata.csv"), index=False)
print(f"RMSE%tot (76 koşul) = {100 * tot[0]:.3f} %  /  SoH>=70 %: {100 * tot[1]:.3f} %")
for tur in ["takvim", "cevrim", "WLTC"]:
    d = df[df.tur == tur]
    print(tur, len(d), "koşul; RMSE%param aralığı (tüm) "
          f"{d.rmse_tum_yuzde.min():.2f}–{d.rmse_tum_yuzde.max():.2f}; (>=70) {d.rmse_70_yuzde.min():.2f}–"
          f"{d.rmse_70_yuzde.max():.2f}; karesel ort. {np.sqrt((d.rmse_tum_yuzde ** 2).mean()):.3f} / "
          f"{np.sqrt((d.rmse_70_yuzde ** 2).mean()):.3f}")
print("hücre sayısı", len(v.cell_pid), "CU noktası", int((~np.isnan(v.seg_cap)).sum()))
