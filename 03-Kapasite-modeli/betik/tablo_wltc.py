"""WLTC koşul tablosu (csv + markdown): koşul tanımı + modellerin RMSE%'si + kopya tabanı.
Kullanım: python tablo_wltc.py <kosul_hata.csv> <kopya_tabani.csv> <kit_kosul.csv> <cikti.csv> model1 model2 ...
"""
import sys

import pandas as pd

kh, kt, kk, out = sys.argv[1:5]
models = sys.argv[5:]
d = pd.read_csv(kh)
k = pd.read_csv(kt).rename(columns={"rmse_tum_yuzde": "rmse_kopya_tum", "rmse_70_yuzde": "rmse_kopya_70"})
c = pd.read_csv(kk)
c["parameter_id"] = c.parameter_id.astype(int)
d = d.merge(k[["parameter_id", "rmse_kopya_tum", "rmse_kopya_70"]], on="parameter_id").merge(
    c[["parameter_id", "T", "soc_min", "soc_max", "chg", "dch_olcum"]], on="parameter_id")
w = d[d.parameter_id >= 65].copy()
cols = ["parameter_id", "T", "soc_min", "soc_max", "chg", "dch_olcum"]
for olc in ["tum", "70"]:
    cols += [f"rmse_{m}_{olc}" for m in models + ["kopya"]]
w[cols].to_csv(out, index=False)
for olc in ["tum", "70"]:
    hdr = ["koşul", "T °C", "SOC", "şarj C"] + [m for m in models + ["kopya"]]
    print("| " + " | ".join(hdr) + " |")
    print("|" + "---|" * len(hdr))
    for _, r in w.iterrows():
        vals = [str(int(r.parameter_id)), f"{r['T']:.0f}", f"{r.soc_min:.0f}–{r.soc_max:.0f}", f"{r.chg:.2f}"]
        vals += [f"{r[f'rmse_{m}_{olc}']:.2f}".replace(".", ",") for m in models + ["kopya"]]
        print("| " + " | ".join(vals) + " |")
    print()
