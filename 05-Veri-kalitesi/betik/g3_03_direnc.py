"""Veri kalitesi denetimi - adim 3: darbe direncleri (kendi tanimimla) + CU kapasitesiyle esleme.

Kullanim: python g3_03_direnc.py <cikti_klasoru>   (pls_genis.csv.gz ve g3_kapasite.csv ayni klasorde)

Tanimlar (seq numaralari veri yapisi belgesindeki pulse_seq_nr tablosundan):
  seq 0  : t = 0 s, I = 0 A, darbe oncesi gerilim V0 (EIS'ten hemen sonra; EIS ortalamasi sifir akim).
  seq 1-9: +1 A sarj darbesi, t = 1, 3, 10, 30, 100, 300 ms, 1, 3, 10 s.
  seq 10-18: -1 A bosaltim darbesi, sarj darbesinin hemen ardindan (t = 10,001 ... 20 s).
  R_ch(t) = (V(seq_k) - V0) / (I(seq_k) - I(seq0)), k = 3 (10 ms), 5 (100 ms), 6 (300 ms), 7 (1 s), 9 (10 s)
  Rd_1s   = (V(seq16) - V(seq9)) / (I(seq16) - I(seq9))   [adim +1 A -> -1 A; dinlenmis gerilim yok]
  Rd_1s_uzun = (V(seq45) - V(seq38)) / (I(seq45) - I(seq38))  [60 s sarjin ardindan bosaltim]
  Rch_1s_uzun = (V(seq34) - V(seq27)) / (I(seq34) - I(seq27)) [10 s dinlenme sonrasi ikinci sarj darbesi]
  Birim mOhm. Ornekleme: kayitli noktalar tek orneklerdir (10 kHz, ortalama yok; veri yapisi belgesi).
Esleme: her RT olcumu (is_rt=1) ayni hucrenin, olcumden once biten en son kapasite olcumune baglanir
(en cok 72 saat). gecikme_h = darbe baslangici - kapasite olcumu bitisi.
"""
import sys, os
import numpy as np
import pandas as pd

od = sys.argv[1]
p = pd.read_csv(os.path.join(od, "pls_genis.csv.gz"))
cap = pd.read_csv(os.path.join(od, "g3_kapasite.csv"))

def R(a, b):
    return 1000 * (p[f"v{a:02d}"] - p[f"v{b:02d}"]) / (p[f"i{a:02d}"] - p[f"i{b:02d}"])

out = p[["hucre", "parameter_id", "parameter_nr", "slave", "kanal", "ts0", "cyc_charged", "is_rt",
         "soc_nom", "t_avg", "r_ref_10ms", "r_ref_1s", "n_nokta"]].copy()
for k, nm in [(3, "10ms"), (5, "100ms"), (6, "300ms"), (7, "1s"), (9, "10s")]:
    out[f"R_{nm}"] = R(k, 0)
    out[f"R_{nm}_nomI"] = 1000 * (p[f"v{k:02d}"] - p["v00"]) / 1.0
out["Rd_1s"] = R(16, 9)
out["Rd_100ms"] = R(14, 9)
out["Rd_1s_uzun"] = R(45, 38)
out["Rch_1s_uzun"] = R(34, 27)
out["V0"] = p["v00"]; out["I0"] = p["i00"]
out["I_1s"] = p["i07"]; out["I_10ms"] = p["i03"]
ich = p[[f"i{k:02d}" for k in range(3, 10)]]
idc = p[[f"i{k:02d}" for k in range(12, 19)]]
out["I_sapma_max"] = np.maximum((ich - 1).abs().max(axis=1), (idc + 1).abs().max(axis=1))
vch = p[[f"v{k:02d}" for k in range(3, 10)]].values
out["V_monoton_degil"] = (np.diff(vch, axis=1) < -0.0002).sum(axis=1)
out["bayrak_akim"] = (out.I_sapma_max > 0.02) | (out.I0.abs() > 0.01)
out.to_csv(os.path.join(od, "g3_pls_direnc_tum.csv.gz"), index=False, compression="gzip")

rt = out[out.is_rt == 1].copy().sort_values("ts0")
cap = cap.sort_values("ts_cap_son")
m = pd.merge_asof(rt, cap[["hucre", "cu", "ts_cap_son", "cap_meas_Ah", "cap_est_Ah", "cap_chg_Ah",
                           "efc", "gun", "t_cap_bas", "t_cap_son"]],
                  left_on="ts0", right_on="ts_cap_son", by="hucre", direction="backward")
m["gecikme_h"] = (m.ts0 - m.ts_cap_son) / 3600
m.loc[m.gecikme_h > 72, ["cu", "cap_meas_Ah", "cap_est_Ah"]] = np.nan
n_eslesmez = int(m.cu.isna().sum())
# ayni hucre-CU-SOC icin birden cok RT olcumu?
dup = m.dropna(subset=["cu"]).duplicated(["hucre", "cu", "soc_nom"], keep=False)
m = m.sort_values(["hucre", "cu", "soc_nom", "ts0"])
m.to_csv(os.path.join(od, "g3_cu_R.csv"), index=False)
with open(os.path.join(od, "g3_direnc_log.txt"), "w", encoding="utf-8") as fh:
    fh.write(f"butun olcum={len(out)} RT={len(rt)} OT={len(out)-len(rt)}\n")
    fh.write(f"RT olcumu, 72 saat icinde kapasite olcumune baglanamayan: {n_eslesmez}\n")
    fh.write(f"ayni hucre-CU-SOC icin birden fazla RT olcumu (satir): {int(dup.sum())}\n")
    fh.write(f"akim bayragi (|I-1|>0.02 A ya da |I0|>0.01 A): RT {int(rt.bayrak_akim.sum())}, tum {int(out.bayrak_akim.sum())}\n")
    fh.write(f"sarj darbesinde gerilim dususu (>0.2 mV) olan RT olcum: {int((rt.V_monoton_degil>0).sum())}\n")
    fh.write(f"gecikme_h ozet (RT, eslesen):\n{m.groupby('soc_nom').gecikme_h.describe().to_string()}\n")
    fh.write(f"I0 ozet: {out.I0.describe().to_dict()}\n")
    fh.write(f"I(1s) ozet: {out.I_1s.describe().to_dict()}\n")
print(len(m), n_eslesmez)
