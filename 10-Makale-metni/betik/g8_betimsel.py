"""Faz 2a icin betimsel sayilar (yazım çalışması). Girdi: kit_cu_R.csv, kit_kosul.csv (direnç modeli çalışması veri kopyasi), ikiz_yaslanma_hizi.csv (direnç modeli çalışması).
A) Ture gore esit kayipta kosul ortalamasi R/R0 (betimsel; WLTC dahil, model uydurma yok).
B) Cevrim kosullarinda kosullar arasi SD / sigma_w (plan denetimi egitim_R0_sigma.csv tanimiyla ayni) + kosul yeniden orneklemeli %95 GA.
   Yalniz kosul 1-64 (assert).
C) WLTC ve ikiz: gun basina EFC orani (q = 0.10).
Plan denetiminin tablo()/seviyeler() tanimlari (dogrusal ara deger, R0 = ilk CU) yeniden yazildi."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, pandas as pd
QS = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30)
M = pd.read_csv(sys.argv[1]); K = pd.read_csv(sys.argv[2]); Y = pd.read_csv(sys.argv[3])
m = M[M.soc == 50].dropna(subset=["R_1s", "cap_Ah"]).sort_values(["hucre", "cu"]).merge(K, on="parameter_id")
g = m.groupby("hucre")
m["x"] = 1 - m.cap_Ah / g.cap_Ah.transform("first")
m["z"] = np.log(m.R_1s) - np.log(g.R_1s.transform("first"))
C0med = g.cap_Ah.first().median()
rows = []
for hc, d in m.groupby("hucre"):
    xs = np.maximum.accumulate(d.x.values); zs = d.z.values; r = d.iloc[0]
    for q in QS:
        if not (xs >= q).any(): continue
        j = int(np.argmax(xs >= q))
        if j == 0 or xs[j] <= xs[j-1]: continue
        w = (q - xs[j-1]) / (xs[j] - xs[j-1])
        rows.append(dict(hucre=hc, pid=r.parameter_id, tur=r.tur, q=q, z=zs[j-1] + w*(zs[j]-zs[j-1])))
L = pd.DataFrame(rows)
print("== A) Esit kayipta kosul ortalamasi R/R0 (kosulda >=2 kopya), ture gore: ortanca [en az, en cok] (n kosul)")
for q in (0.05, 0.10, 0.20, 0.30):
    e = L[L.q == q]; e = e[e.groupby("pid").z.transform("size") >= 2]
    cm = e.groupby(["tur", "pid"]).z.mean().reset_index()
    s = []
    for t in ("takvim", "cevrim", "WLTC"):
        c = np.exp(cm[cm.tur == t].z)
        s.append(f"{t}: {c.median():.3f} [{c.min():.3f}, {c.max():.3f}] (n={len(c)})" if len(c) else f"{t}: -")
    luh = (0.05 + 0.1*(1 - C0med*(1-q)/3)) / (0.05 + 0.1*(1 - C0med/3))
    print(f"q={q:.2f} | " + " | ".join(s) + f" | Luh kurali (C0 ortanca {C0med:.4f} Ah): {luh:.3f}")
print("\n== B) Cevrim kosullari, kosullar arasi SD / sigma_w; %95 GA (kosul yeniden orneklemesi, B=2000, tohum 1)")
assert L[L.tur == "cevrim"].pid.max() <= 64
rng = np.random.default_rng(1)
for q in QS:
    e = L[(L.q == q) & (L.tur == "cevrim")]; e = e[e.groupby("pid").z.transform("size") >= 2].copy()
    def oran(ee):
        sw = np.sqrt(((ee.z - ee.groupby("pid").z.transform("mean"))**2).sum() / (len(ee) - ee.pid.nunique()))
        return ee.groupby("pid").z.mean().std() / sw, sw
    o, sw = oran(e)
    pids = e.pid.unique(); gr = {p: e[e.pid == p] for p in pids}; bs = []
    for _ in range(2000):
        sec = rng.choice(pids, len(pids), replace=True)
        ee = pd.concat([gr[p].assign(pid=i) for i, p in enumerate(sec)])
        bs.append(oran(ee)[0])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    print(f"q={q:.2f} n_kosul={len(pids)} sigma_w(ln)={sw:.4f} oran={o:.2f} GA95=[{lo:.2f}, {hi:.2f}]")
print("  (kosul etkisi yoksa beklenen oran ~ 1/sqrt(3) = 0.58, 3 kopya)")
print("\n== C) WLTC / ikiz, q=0.10: gun basina EFC orani")
y = Y[Y.q == 0.1].copy()
y["efc_gun_oran"] = (y.efc_wltc/y.gun_wltc) / (y.efc_ikiz/y.gun_ikiz)
print(y[["parameter_id", "ikiz_pid", "chg", "gun_orani_wltc_ikiz", "efc_orani_wltc_ikiz", "efc_gun_oran"]].round(2).to_string(index=False))
print(f"EFC orani ortanca={y.efc_orani_wltc_ikiz.median():.2f}; <1 olan {int((y.efc_orani_wltc_ikiz<1).sum())}/{len(y)}")
print(f"gun basina EFC orani ortanca={y.efc_gun_oran.median():.2f}, aralik {y.efc_gun_oran.min():.2f}-{y.efc_gun_oran.max():.2f}")
s = y[y.chg < 1]; f = y[y.chg > 1]
print(f"gun orani: yavas sarj {s.gun_orani_wltc_ikiz.min():.2f}-{s.gun_orani_wltc_ikiz.max():.2f} (n={len(s)}); hizli sarj {f.gun_orani_wltc_ikiz.min():.2f}-{f.gun_orani_wltc_ikiz.max():.2f} (n={len(f)})")
