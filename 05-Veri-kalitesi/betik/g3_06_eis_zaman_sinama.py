"""Veri kalitesi denetimi - adim 6: darbe orneklerinin zaman etiketleri dogru mu? Empedanstan (EIS) bagimsiz sinama.

Kullanim: python g3_06_eis_zaman_sinama.py <eis_klasoru> <cikti_klasoru>

Yontem: Her RT darbe olcumunden hemen once ayni hucre, ayni SOC'de yapilan gecerli RT EIS olcumune
(29 frekans, 0,05 Hz - 14,7 kHz) dogrusal, negatif olmayan bir gevseme zamani dagilimi uydurulur:
  Z(w) = R0 + jwL + sum_k R_k/(1+jw tau_k) + 1/(jw C),  R0,L,R_k,1/C >= 0, tau_k: 1e-6..1e3 s, 10/dekad
  (NNLS, hafif ridge). Akim basamagina gerilim yaniti (L ihmal):
  R_eis(t) = R0 + sum_k R_k (1 - exp(-t/tau_k)) + t/C
Bu tahmin, darbe orneklerinden hesaplanan R(10 ms), R(100 ms), R(1 s), R(10 s) ve kayitli r_ref_1s ile
karsilastirilir. Etiketler dogruysa ham R(1 s) ~ R_eis(1 s); r_ref_1s ise R_eis(0,1 s)'ye yakin olmali.
EIS genligi 0,5 A, darbe 1 A; EIS kalitesi veri sahibine gore dusuk (Luh 2024). Sinama kaba bir
buyukluk sinamasidir: 0,1 s ile 1 s arasindaki ~%10'luk farki ayirt etmeye yeter mi, ona bakilir.
"""
import sys, os, glob, re
import numpy as np
import pandas as pd
from scipy.optimize import nnls

eis_dir, od = sys.argv[1:3]
pls = pd.read_csv(os.path.join(od, "g3_direnc_tablosu.csv"))
pls = pls[pls.soc_nom.isin([10, 50, 90])]
taus = np.logspace(-6, 3, 91)
lam_list = [1e-3, 1e-2]
tq = np.array([0.01, 0.1, 0.3, 1.0, 10.0])
pat = re.compile(r"_P(\d{3})_(\d)_S")
rows = []
for f in sorted(glob.glob(os.path.join(eis_dir, "cell_eisv2_P*.csv"))):
    pid, pnr = (int(x) for x in pat.search(f).groups())
    if pid == 0:
        continue
    h = f"P{pid:03d}-{pnr}"
    sp = pls[pls.hucre == h]
    if sp.empty:
        continue
    e = pd.read_csv(f, sep=";", usecols=["timestamp_s", "cyc_charged", "is_rt", "soc_nom", "valid", "freq_Hz",
                                         "z_re_comp_mOhm", "z_im_comp_mOhm"])
    e = e[(e.is_rt == 1) & (e.valid == 1)]
    starts = e.groupby(["timestamp_s", "soc_nom"]).size().reset_index()[["timestamp_s", "soc_nom"]]
    for _, r in sp.iterrows():
        c = starts[(starts.soc_nom == r.soc_nom) & (starts.timestamp_s < r.ts0) & (starts.timestamp_s > r.ts0 - 6 * 3600)]
        if c.empty:
            continue
        ts = c.timestamp_s.max()
        z = e[(e.timestamp_s == ts) & (e.soc_nom == r.soc_nom)].dropna(subset=["z_re_comp_mOhm", "z_im_comp_mOhm"])
        if len(z) < 20:
            continue
        w = 2 * np.pi * z.freq_Hz.values
        zr = z.z_re_comp_mOhm.values
        zi = -z.z_im_comp_mOhm.values  # Im{Z}
        # sutunlar: R0, L, R_k..., invC
        Ar = np.column_stack([np.ones_like(w), np.zeros_like(w)] + [1 / (1 + (w * t) ** 2) for t in taus] + [np.zeros_like(w)])
        Ai = np.column_stack([np.zeros_like(w), w] + [-(w * t) / (1 + (w * t) ** 2) for t in taus] + [-1 / w])
        A = np.vstack([Ar, Ai]); b = np.r_[zr, zi]
        out = dict(hucre=h, cu=r.cu, soc_nom=r.soc_nom, ts_eis=ts, dt_eis_pls_min=(r.ts0 - ts) / 60,
                   R_10ms=r.R_10ms, R_100ms=r.R_100ms, R_300ms=r.R_300ms, R_1s=r.R_1s, R_10s=r.R_10s,
                   r_ref_1s=r.r_ref_1s, n_frek=len(z))
        for lam in lam_list:
            n = A.shape[1]
            reg = np.zeros((n, n)); idx = np.arange(2, 2 + len(taus))
            reg[idx, idx] = np.sqrt(lam) * 1.0
            x, _ = nnls(np.vstack([A, reg]), np.r_[b, np.zeros(n)])
            R0, L, Rk, invC = x[0], x[1], x[2:2 + len(taus)], x[-1]
            resid = A @ x - b
            for t in tq:
                out[f"Reis_{t:g}s_lam{lam:g}"] = R0 + np.sum(Rk * (1 - np.exp(-t / taus))) + t * invC
            out[f"rms_hata_lam{lam:g}"] = np.sqrt(np.mean(resid ** 2))
        rows.append(out)
res = pd.DataFrame(rows)
res.to_csv(os.path.join(od, "g3_eis_zaman_sinama.csv"), index=False)
lines = [f"eslesen olcum: {len(res)}"]
for lam in lam_list:
    for soc in [10, 50, 90]:
        s = res[res.soc_nom == soc]
        lines.append(f"--- lam={lam:g} SOC{soc} n={len(s)} uydurma rms ortanca={s[f'rms_hata_lam{lam:g}'].median():.3f} mOhm")
        for meas, lab in [("R_10ms", "0.01"), ("R_100ms", "0.1"), ("R_300ms", "0.3"), ("R_1s", "1"), ("R_10s", "10"), ("r_ref_1s", "1")]:
            for tl in ["0.01", "0.1", "0.3", "1", "10"]:
                q = s[meas] / s[f"Reis_{tl}s_lam{lam:g}"]
                lines.append(f"  olcum {meas:9s} / Reis({tl:>4s} s): ortanca={q.median():.3f}  p25={q.quantile(.25):.3f} p75={q.quantile(.75):.3f}")
        # olcumun hangi EIS zamanina en yakin oldugu
        M = np.column_stack([s[f"Reis_{tl}s_lam{lam:g}"] for tl in ["0.01", "0.1", "0.3", "1", "10"]])
        for meas in ["R_100ms", "R_1s", "r_ref_1s"]:
            k = np.argmin(np.abs(np.log(M / s[meas].values[:, None])), axis=1)
            lines.append(f"  {meas}: en yakin EIS zamani dagilimi {pd.Series(np.array(['0.01','0.1','0.3','1','10'])[k]).value_counts().to_dict()}")
        rq = s[f"Reis_0.1s_lam{lam:g}"] / s[f"Reis_1s_lam{lam:g}"]
        rm = s["R_100ms"] / s["R_1s"]
        lines.append(f"  oran R(0.1)/R(1): EIS ortanca={rq.median():.3f}  darbe ortanca={rm.median():.3f}")
with open(os.path.join(od, "g3_eis_zaman_sinama_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
