"""WLTC (65-76) ve eğitim koşullarında modellerin koşul başına hatası + farkların önyükleme aralığı.
Kullanım: python degerlendir.py <kosul_hata.csv (ciktilar.py)> <kopya_tabani.csv> <cikti_klasoru> <model1> <model2> ...
Toplam ölçü: koşul RMSE%'lerinin karesel ortalamasının kökü (tezin RMSE%tot tanımı, 12 WLTC koşuluyla).
Farklar: tez - uyd76 (yöntem farkı), uyd76 - uyd64 (aktarım farkı), uyd64 - tez, uyd64 - kopya.
Önyükleme: 12 WLTC koşulu yerine koyarak 20000 kez yeniden örneklenir (tohum 1); yüzdelik %95 aralık.
"""
import os
import sys

import numpy as np
import pandas as pd

kh, kt, outd = sys.argv[1], sys.argv[2], sys.argv[3]
models = sys.argv[4:]
os.makedirs(outd, exist_ok=True)
d = pd.read_csv(kh)
k = pd.read_csv(kt).rename(columns={"rmse_tum_yuzde": "rmse_kopya_tum", "rmse_70_yuzde": "rmse_kopya_70"})
d = d.merge(k[["parameter_id", "rmse_kopya_tum", "rmse_kopya_70"]], on="parameter_id", how="left")
allm = models + ["kopya"]
rng = np.random.default_rng(1)
B = 20000


def tot(x):
    return np.sqrt(np.nanmean(np.asarray(x) ** 2))


rows = []
for grp, sel in [("WLTC", d.parameter_id >= 65), ("takvim", d.parameter_id <= 16),
                 ("cevrim", (d.parameter_id >= 17) & (d.parameter_id <= 64)), ("egitim_1_64", d.parameter_id <= 64),
                 ("hepsi_76", d.parameter_id >= 1)]:
    g = d[sel]
    for olc in ["tum", "70"]:
        r = {"grup": grp, "olcu": olc, "n_kosul": len(g)}
        for m in allm:
            r[m] = tot(g[f"rmse_{m}_{olc}"])
        rows.append(r)
pd.DataFrame(rows).to_csv(os.path.join(outd, "ozet_toplam.csv"), index=False)
print(pd.DataFrame(rows).round(3).to_string(index=False))

w = d[d.parameter_id >= 65].reset_index(drop=True)
pairs = [("tez", "uyd76", "yontem_farki (tez - uyd76)"), ("uyd76", "uyd64", "aktarim_farki (uyd76 - uyd64)"),
         ("uyd64", "tez", "uyd64 - tez"), ("uyd64", "kopya", "uyd64 - kopya")]
out = []
n = len(w)
idx = rng.integers(0, n, size=(B, n))
for olc in ["tum", "70"]:
    for a, b, ad in pairs:
        if a not in allm or b not in allm:
            continue
        xa = w[f"rmse_{a}_{olc}"].to_numpy()
        xb = w[f"rmse_{b}_{olc}"].to_numpy()
        est = tot(xa) - tot(xb)
        bs = np.sqrt(np.nanmean(xa[idx] ** 2, axis=1)) - np.sqrt(np.nanmean(xb[idx] ** 2, axis=1))
        lo, hi = np.percentile(bs, [2.5, 97.5])
        # koşul başına fark (eşleştirilmiş)
        dd = xa - xb
        out.append({"olcu": olc, "fark": ad, "a": a, "b": b, "RMSEtot_a": tot(xa), "RMSEtot_b": tot(xb),
                    "fark_tot": est, "ci95_alt": lo, "ci95_ust": hi,
                    "kosul_fark_ort": np.nanmean(dd), "a_kotu_kosul_sayisi": int(np.sum(dd > 0)), "n": n})
o = pd.DataFrame(out)
o.to_csv(os.path.join(outd, "wltc_fark_onyukleme.csv"), index=False)
print(o.round(3).to_string(index=False))
