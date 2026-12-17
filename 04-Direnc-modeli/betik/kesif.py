# Direnç modeli çalışması keşif: YALNIZ eğitim hücreleri (koşul 1-64). WLTC satırları okunduktan hemen sonra atılır.
# Kullanım: python kesif.py <kit_cu_R.csv> <kit_kosul.csv>
import sys
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
M = pd.read_csv(sys.argv[1]); K = pd.read_csv(sys.argv[2])
M = M[M.parameter_id <= 64]
m = M[M.soc == 50].dropna(subset=["R_1s", "cap_Ah"]).sort_values(["hucre", "cu"]).merge(K, on="parameter_id")
g = m.groupby("hucre")
m["x"] = 1 - m.cap_Ah / g.cap_Ah.transform("first")
m["z"] = np.log(m.R_1s / g.R_1s.transform("first"))
print("nokta:", len(m), "hücre:", m.hucre.nunique())
print("hücre başına kontrol testi (tür):", m.groupby(["tur", "hucre"]).size().groupby("tur").describe().round(1).to_string())
print("ilk test gün/efc dağılımı:", m.groupby("hucre").gun.first().describe().round(2).to_dict())
# x negatifleri, ilk düşüş
print("x<0 nokta:", (m.x < 0).sum(), " z<0 nokta:", (m.z < 0).sum(), " x<0.05 ve z<-0.02:", ((m.x < 0.05) & (m.z < -0.02)).sum())
# koşul başına: max x, x=0.1,0.2,0.3'te z (düz enterpolasyon, kopya ortalaması)
rows = []
for hc, d in m.groupby("hucre"):
    xs = np.maximum.accumulate(d.x.values); zs = d.z.values; r = d.iloc[0]
    row = dict(hucre=hc, pid=int(r.parameter_id), tur=r.tur, T=r["T"], smin=r.soc_min, smax=r.soc_max, chg=r.chg, dch=r.dch,
               xmax=xs.max(), ncu=len(d), gun=d.gun.max())
    for q in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35):
        row[f"z{int(q*100)}"] = np.interp(q, xs, zs) if xs.max() >= q else np.nan
    rows.append(row)
H = pd.DataFrame(rows)
C = H.groupby("pid").agg({**{c: "first" for c in ["tur", "T", "smin", "smax", "chg", "dch"]}, "xmax": "min", "ncu": "mean", "gun": "max",
                          **{f"z{q}": "mean" for q in (5, 10, 15, 20, 25, 30, 35)}})
print(C.round(3).to_string())
# z/x oranı
for q in (10, 20, 30):
    C[f"r{q}"] = C[f"z{q}"] / (q / 100)
print("\nOrtalama z düzeyleri (eğitim):", C[[f"z{q}" for q in (5, 10, 15, 20, 25, 30, 35)]].mean().round(3).to_dict())
print("\nÇevrim, z20 ve z30 sıcaklık × chg:")
cv = C[C.tur == "cevrim"]
for q in ("z20", "z30"):
    print(q); print(cv.pivot_table(index="T", columns="chg", values=q).round(3).to_string())
    print(cv.pivot_table(index="T", columns=["smin", "smax"], values=q).round(3).to_string())
    print(cv[cv.chg == 0.33].pivot_table(index="T", columns="dch", values=q).round(3).to_string())
tk = C[C.tur == "takvim"]
print("\nTakvim z10, xmax:"); print(tk.pivot_table(index="T", columns="smin", values=["z10", "xmax"]).round(3).to_string())
