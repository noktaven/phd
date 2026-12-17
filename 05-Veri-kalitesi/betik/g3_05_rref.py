"""Veri kalitesi denetimi - adim 5: kayitli r_ref_1s_mOhm ve r_ref_10ms_mOhm sutunlari ham ornekler icinde hangi zamana karsilik geliyor?

Kullanim: python g3_05_rref.py <cikti_klasoru>
Butun olcumler (RT + OT) ve yalniz RT. Her kayitli sutun icin, ham orneklerden hesaplanan R(t_k) ile
fark (ortanca, %95, en buyuk), korelasyon, oran; ve her olcum icin kayitli degere en yakin ornek zamani.
Nicemleme: v_raw 0,1 mV cozunurlukle yazilmis -> 1 A'de R'de +-0,1 mOhm civari belirsizlik.
"""
import sys, os
import numpy as np
import pandas as pd

od = sys.argv[1]
p = pd.read_csv(os.path.join(od, "g3_pls_direnc_tum.csv.gz"))
w = pd.read_csv(os.path.join(od, "pls_genis.csv.gz"), usecols=[f"v{k:02d}" for k in range(10)] + [f"i{k:02d}" for k in range(10)])
times = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10]
Rk = np.column_stack([1000 * (w[f"v{k:02d}"] - w["v00"]) / (w[f"i{k:02d}"] - w["i00"]) for k in range(1, 10)])
# nominal 1 A ile
Rk_nom = np.column_stack([1000 * (w[f"v{k:02d}"] - w["v00"]) / 1.0 for k in range(1, 10)])
lines, rows = [], []
for nm, sub in [("tum", np.ones(len(p), bool)), ("RT", (p.is_rt == 1).values), ("OT", (p.is_rt == 0).values),
                ("RT_SOC50", ((p.is_rt == 1) & (p.soc_nom == 50)).values)]:
    for col in ["r_ref_10ms", "r_ref_1s"]:
        y = p[col].values[sub]
        for j, t in enumerate(times):
            for lab, M in [("dI", Rk), ("1A", Rk_nom)]:
                x = M[sub, j]
                ok = np.isfinite(x) & np.isfinite(y)
                d = y[ok] - x[ok]
                rows.append(dict(alt_kume=nm, kayitli=col, ornek_t_s=t, akim=lab, n=int(ok.sum()),
                                 kor=np.corrcoef(x[ok], y[ok])[0, 1], oran_ortanca=np.median(y[ok] / x[ok]),
                                 fark_ortanca=np.median(d), mutlak_fark_ortanca=np.median(np.abs(d)),
                                 mutlak_fark_p95=np.quantile(np.abs(d), .95), mutlak_fark_max=np.abs(d).max(),
                                 pay_fark_le_0_15=np.mean(np.abs(d) <= 0.15)))
res = pd.DataFrame(rows)
res.to_csv(os.path.join(od, "g3_rref_eslesme.csv"), index=False)
best = res[res.akim == "dI"].sort_values("mutlak_fark_ortanca").groupby(["alt_kume", "kayitli"]).head(2)
lines.append("Kayitli sutun ile en iyi eslesen ham ornek zamani (ilk iki):")
lines.append(best.round(4).to_string())
# her olcum icin en yakin ornek
for col in ["r_ref_10ms", "r_ref_1s"]:
    y = p[col].values[:, None]
    idx = np.nanargmin(np.abs(Rk[:, 2:8] - y), axis=1)  # 10 ms .. 1 s arasi
    tt = np.array(times[2:8])[idx]
    vc = pd.Series(tt).value_counts().sort_index()
    lines.append(f"{col}: olcum basina en yakin ornek zamani dagilimi (10 ms-1 s arasi): {vc.to_dict()}")
# gercek 1 s / 100 ms oranlari (RT SOC50)
s = (p.is_rt == 1) & (p.soc_nom == 50)
r = p.loc[s, "r_ref_1s"] / p.loc[s, "R_1s"]
lines.append(f"RT SOC50: r_ref_1s / R_1s(ham): ortanca={r.median():.4f} p5={r.quantile(.05):.4f} p95={r.quantile(.95):.4f} n={r.notna().sum()}")
r2 = p.loc[s, "R_100ms"] / p.loc[s, "R_1s"]
lines.append(f"RT SOC50: R_100ms / R_1s (ham): ortanca={r2.median():.4f} p5={r2.quantile(.05):.4f} p95={r2.quantile(.95):.4f}")
for soc in [10, 30, 50, 70, 90]:
    s = (p.is_rt == 1) & (p.soc_nom == soc)
    r = p.loc[s, "r_ref_1s"] / p.loc[s, "R_1s"]
    c = np.corrcoef(p.loc[s, "r_ref_1s"], p.loc[s, "R_100ms"])[0, 1]
    c1 = np.corrcoef(p.loc[s, "r_ref_1s"], p.loc[s, "R_1s"])[0, 1]
    lines.append(f"RT SOC{soc}: oran r_ref_1s/R_1s ortanca={r.median():.4f}; kor(r_ref_1s,R_100ms)={c:.5f}; kor(r_ref_1s,R_1s)={c1:.5f}")
with open(os.path.join(od, "g3_rref_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
