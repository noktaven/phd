# Plan denetimi — yalnız eğitim hücreleri: R ölçüm gürültüsünün ne kadarı CU sırasındaki ölçüm sıcaklığından (t_pls) geliyor?
# Kullanım: python d1_sicaklik_gurultu.py <kit_cu_R.csv> <kit_kosul.csv>
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from d1_ortak import tablo, yukle

sys.stdout.reconfigure(encoding="utf-8")
M, K = yukle(sys.argv[1], sys.argv[2])
M = M[M.parameter_id <= 64]; K = K[K.parameter_id <= 64]
m = tablo(M, K)
print("t_pls (°C) dağılımı:", m.t_pls.describe().round(2).to_dict())
for ad, pids in (("yavaş takvim (1,2,5,6)", [1, 2, 5, 6]), ("bütün takvim", list(range(1, 17)))):
    d = m[m.parameter_id.isin(pids)].sort_values(["hucre", "cu"]).copy()
    d["dl"] = d.groupby("hucre").lnR.diff(); d["dt"] = d.groupby("hucre").t_pls.diff()
    e = d.dropna(subset=["dl", "dt"])
    b = np.polyfit(e.dt, e.dl, 1)
    r = np.corrcoef(e.dt, e.dl)[0, 1]
    res = e.dl - np.polyval(b, e.dt)
    print(f"{ad}: n={len(e)} eğim d lnR/dT = {b[0]:.4f} 1/K, r = {r:.3f}, SD(ΔlnR) {e.dl.std():.4f} -> sıcaklık düzeltmesiyle {res.std():.4f}")
# Bütün eğitim noktalarında: z artığının t_pls ile ilişkisi (hücre içi, ortalama sıcaklıktan sapma)
m["dT"] = m.t_pls - m.groupby("hucre").t_pls.transform("mean")
m["zdt"] = m.z - m.groupby("hucre").z.transform(lambda s: s.rolling(3, center=True, min_periods=1).mean())
b = np.polyfit(m.dT, m.zdt, 1)
print("bütün eğitim noktaları, yerel ortalamadan sapma ~ sıcaklık sapması: eğim", round(float(b[0]), 4), "1/K; r =",
      round(float(np.corrcoef(m.dT, m.zdt)[0, 1]), 3))
print("ilk CU sıcaklığı (°C):", m.groupby("hucre").t_pls.first().describe().round(2).to_dict())
