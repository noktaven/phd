# Direnç modeli çalışması ikiz uyumu: sıcaklık ve şarj akımı alt grupları (SINIF d = sonradan; keşif amaçlı alt grup çözümlemesi).
# CU noktaları, bütün x birlikte; ikiz ve kopyanın ikisinin de tanımlı olduğu noktalar (ikiz.py ile aynı ortak alt küme).
# Kullanım: python ikiz_sicaklik.py <cikti>
import os
import sys
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
SW = 2.73        # ±σw sınırı, bütün noktalar (ana_tablo_wltc_dilim.csv; rapor §0.0'da önceden yazılı)
P = pd.read_csv(os.path.join(out, "wltc_nokta_ek_kestirim.csv"))
pe = {m: (np.exp(P.z.values - P[f"z_{m}"].values) - 1) * 100 for m in ("IKIZ", "KOPYA")}
ok = np.isfinite(pe["IKIZ"]) & np.isfinite(pe["KOPYA"])
P = P[ok].reset_index(drop=True)
pi, pk = pe["IKIZ"][ok], pe["KOPYA"][ok]
P["sarj"] = np.where(P.chg > 1, "hızlı (1,67 C)", "yavaş (0,33 C)")
gruplar = [("T", f"{int(t)} °C", P["T"].values == t) for t in (0, 10, 25, 40)] + \
          [("şarj", s, P.sarj.values == s) for s in ("yavaş (0,33 C)", "hızlı (1,67 C)")] + [("hepsi", "hepsi", np.ones(len(P), bool))]
rng = np.random.default_rng(43)
rows = []
for tur, ad, m in gruplar:
    d = P[m]; ii = np.where(m)[0]
    pids = np.array(sorted(d.parameter_id.unique()))
    idx = {q: ii[d.parameter_id.values == q] for q in pids}
    bs = []
    for _ in range(2000):
        sec = rng.choice(pids, len(pids), replace=True)
        j = np.concatenate([idx[q] for q in sec])
        bs.append(pi[j].mean())
    lo, hi = np.percentile(bs, [2.5, 97.5])
    rows.append(dict(grup_turu=tur, grup=ad, n_kosul=len(pids), kosullar=",".join(str(int(q)) for q in pids), n_nokta=int(m.sum()),
                     ikiz_sapma=float(pi[ii].mean()), sapma_GA_alt=float(lo), sapma_GA_ust=float(hi),
                     ikiz_rmse=float(np.sqrt(np.mean(pi[ii] ** 2))), kopya_rmse=float(np.sqrt(np.mean(pk[ii] ** 2))),
                     sigmaw_sinir=SW, GA_sinir_icinde=bool(-SW <= lo and hi <= SW),
                     not_="3 koşulla aralık zayıf (yeniden örneklemede yalnız 10 farklı bileşim)" if len(pids) <= 3 else ""))
R = pd.DataFrame(rows)
R.to_csv(os.path.join(out, "ikiz_sicaklik.csv"), index=False)
pd.set_option("display.width", 250)
print(R.round(2).to_string(index=False))
