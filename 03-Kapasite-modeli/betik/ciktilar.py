"""Modelleri (parametre json'ları) çalıştırıp çıktı tablolarını yazar.
Kullanım: python ciktilar.py <tum.npz> <kit_cu_R.csv> <cikti_klasoru> <sutun_eki> ad=param.json [ad=param.json ...]
  ad: tez | uyd64 | uyd76 | yedek...; 'tez' için dosya yerine 'TEZ' yazılabilir.
Yazılanlar (<cikti>/<sutun_eki> ön ekiyle):
  - kosul_hata.csv: koşul × model RMSE% (tüm / SoH>=70)
  - kestirim.csv: hücre × CU (hucre, parameter_id, cu, gun, efc, cap_olcum_Ah, cap_<ad>_Ah)
  - wltc_egriler.csv: WLTC hücreleri, her alt parça sonu (gün) için kestirim + CU'da ölçüm
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f056_hizli as fh  # noqa: E402

npz, cur_path, outd, ek = sys.argv[1:5]
models = [a.split("=", 1) for a in sys.argv[5:]]
os.makedirs(outd, exist_ok=True)
v = fh.Veri(npz)
caps = {}
for ad, p in models:
    if p == "TEZ":
        par = fh.TEZ
    else:
        j = json.load(open(p, encoding="utf8"))
        par = np.array([j["param"][k] for k in fh.PNAMES])
    caps[ad] = v.kapasite(par).copy()

pids = set(int(x) for x in v.cell_pid)
rows = {}
for ad, cap in caps.items():
    per, tot = fh.rmse_tablosu(v, cap, pids)
    for p, (a, b) in per.items():
        r = rows.setdefault(p, {"parameter_id": p, "tur": "takvim" if p <= 16 else ("cevrim" if p <= 64 else "WLTC")})
        r[f"rmse_{ad}_tum"] = 100 * a
        r[f"rmse_{ad}_70"] = 100 * b
pd.DataFrame(list(rows.values())).sort_values("parameter_id").to_csv(os.path.join(outd, f"{ek}kosul_hata.csv"), index=False)

# hücre × CU
cur = pd.read_csv(cur_path)
recs = []
curves = []
for c in range(len(v.cell_pid)):
    pid, pnr = int(v.cell_pid[c]), int(v.cell_pnr[c])
    h = f"P{pid:03d}-{pnr}"
    g0, g1 = v.cell_seg0[c], v.cell_seg1[c]
    meas = v.seg_cap[g0:g1]
    m = np.flatnonzero(~np.isnan(meas))
    for k, s in enumerate(m):
        r = {"hucre": h, "parameter_id": pid, "cu": k, "gun_log": v.seg_t[g0 + s] / 86400.0,
             "efc_log": v.seg_efc[g0 + s], "cap_log_Ah": meas[s]}
        for ad, cap in caps.items():
            r[f"cap_{ad}_Ah"] = cap[g0 + s]
        recs.append(r)
    if pid >= 65:
        for s in range(g1 - g0):
            r = {"hucre": h, "parameter_id": pid, "gun": v.seg_t[g0 + s] / 86400.0, "efc": v.seg_efc[g0 + s],
                 "cap_olcum_Ah": meas[s]}
            for ad, cap in caps.items():
                r[f"cap_{ad}_Ah"] = cap[g0 + s]
            curves.append(r)
est = pd.DataFrame(recs)
cur2 = cur.drop_duplicates(["hucre", "cu"])[["hucre", "parameter_id", "cu", "gun", "efc", "cap_Ah"]].rename(
    columns={"cap_Ah": "cap_olcum_Ah"})
cur2["parameter_id"] = cur2["parameter_id"].astype(int)
est = est.rename(columns={"gun_log": "gun_v1log", "efc_log": "efc_v1log", "cap_log_Ah": "cap_olcum_v1log_Ah"})
# CU numarası: sıra yerine kit_cu_R'deki en yakın güne göre (en çok 1 gün); kit_cu_R'de atlanan CU'lar için
for h, g in est.groupby("hucre"):
    rr = cur2[cur2.hucre == h]
    for i, row in g.iterrows():
        dd = (rr.gun - row.gun_v1log).abs()
        if len(dd) and dd.min() < 1.0:
            est.loc[i, "cu"] = int(rr.cu.iloc[int(np.argmin(dd.to_numpy()))])
        else:
            est.loc[i, "cu"] = -1
print("en yakın güne göre eşleşmeyen kestirim:", int((est.cu < 0).sum()))
mg = cur2.merge(est.drop(columns=["parameter_id"]), on=["hucre", "cu"], how="left", indicator=True)
n_est = len(est)
n_ok = int((mg["_merge"] == "both").sum())
d = (mg.cap_olcum_Ah - mg.cap_olcum_v1log_Ah)
dg = (mg.gun - mg.gun_v1log).abs()
print("kit_cu_R (hucre,cu) satırı", len(cur2), "; kestirim satırı", n_est, "; birleşen", n_ok,
      "; kestirimi olup birleşmeyen", n_est - n_ok)
print("ölçüm farkı v2 - v1log (Ah): ort %.4f, min %.4f, max %.4f; gün farkı en çok %.3f"
      % (d.mean(), d.min(), d.max(), dg.max()))
mg = mg.drop(columns=["_merge"])
mg.to_csv(os.path.join(outd, f"{ek}kestirim.csv"), index=False)
pd.DataFrame(curves).to_csv(os.path.join(outd, f"{ek}wltc_egriler.csv"), index=False)
