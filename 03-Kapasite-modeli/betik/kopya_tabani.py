"""Kopya tabanı: her hücrenin CU kapasitesini aynı koşulun öbür iki hücresinin ortalamasıyla kestirir
(öbür hücrelerin ölçümleri zamana göre doğrusal enterpole edilir; ortak zaman aralığı dışı atlanır).
Hata tanımı tezinki: hücre RMSE% -> koşul (karesel ortalama) -> toplam. Ayrıca SoH>=70 % sürümü.
Kullanım: python kopya_tabani.py <kit_cu.csv> <cikti.csv> [<son_zaman_unix>]
"""
import sys

import numpy as np
import pandas as pd

CN = 3.0
cu = pd.read_csv(sys.argv[1])
tmax = float(sys.argv[3]) if len(sys.argv) > 3 else np.inf
cu = cu[cu.timestamp_s < tmax]
rows = []
for pid, d in cu.groupby("parameter_id"):
    cells = {h: g.sort_values("timestamp_s") for h, g in d.groupby("hucre")}
    mse_all, mse_70 = [], []
    for h, g in cells.items():
        others = [o for o in cells if o != h]
        preds = []
        for o in others:
            go = cells[o]
            p = np.interp(g.timestamp_s, go.timestamp_s, go.cap_Ah, left=np.nan, right=np.nan)
            preds.append(p)
        pr = np.nanmean(np.vstack(preds), axis=0) if preds else np.full(len(g), np.nan)
        m = ~np.isnan(pr)
        e = (g.cap_Ah.to_numpy()[m] - pr[m]) / CN
        if len(e) == 0:
            continue
        mse_all.append(np.mean(e ** 2))
        f = g.cap_Ah.to_numpy()[m] >= 0.7 * CN
        mse_70.append(np.mean(e[f] ** 2) if f.sum() else np.nan)
    rows.append({"parameter_id": int(pid), "rmse_tum_yuzde": 100 * np.sqrt(np.mean(mse_all)),
                 "rmse_70_yuzde": 100 * np.sqrt(np.nanmean(mse_70)), "n_hucre": len(mse_all)})
df = pd.DataFrame(rows)
df.to_csv(sys.argv[2], index=False)
for ad, sel in [("hepsi", df.parameter_id > 0), ("egitim 1-64", df.parameter_id <= 64), ("WLTC", df.parameter_id >= 65)]:
    d = df[sel]
    print(ad, len(d), f"RMSE%tot {np.sqrt((d.rmse_tum_yuzde ** 2).mean()):.3f} / {np.sqrt((d.rmse_70_yuzde ** 2).mean()):.3f}",
          f"aralık {d.rmse_tum_yuzde.min():.2f}–{d.rmse_tum_yuzde.max():.2f}")
