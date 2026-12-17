"""Veri kalitesi denetimi - adim 8: ek sinamalar.
 1) Sicaklik katsayisi WLTC hucreleri DISARIDA (KURALLAR: WLTC hicbir uydurmada kullanilmaz).
 2) cu 27 (tez CU 28; ortanca 22,7 C) icin sicaklik duzeltmesinin R/R0'a etkisi; esit-kayip ara degerinde
    cu 27'yi kullanan hucre sayisi.
 3) Son aralikta (cu 26 -> cu 28, cu 27 atlanarak) ln R artis hizi; cu 24 -> cu 26 ile karsilastirma.
 4) CU0 cift olcumlerinde (SOC 50) R0 secimi (ilk/son) farki.
 5) R0 = ilk CU vs ilk iki CU ortalamasi vs ilk 3 CU'nun en kucugu: kopya SD'sine etkisi.
 6) Nicemleme: v_raw 0,1 mV -> R'de goreli belirsizlik.
Kullanim: python g3_08_ek.py <cikti_klasoru>
"""
import sys, os
import numpy as np
import pandas as pd

od = sys.argv[1]
L = []
log = L.append
cfg = pd.read_csv(os.path.join(od, "g3_cfg_hucre.csv"))
cfg = cfg[cfg.parameter_id > 0]
tur = dict(zip(cfg.hucre, cfg.age_type.map({1: "takvim", 2: "cevrim", 3: "WLTC"})))
Tyas = dict(zip(cfg.hucre, cfg.age_temp))
R = pd.read_csv(os.path.join(od, "g3_direnc_tablosu.csv"))
R["tur"] = R.hucre.map(tur)
cap = pd.read_csv(os.path.join(od, "g3_kapasite.csv"))
c0 = cap[cap.cu == 0].set_index("hucre").cap_meas_Ah
R["kayip"] = 1 - R.cap_meas_Ah / R.hucre.map(c0)
M = R[R.soc_nom == 50].sort_values(["hucre", "cu"]).copy()
M["R0"] = M.hucre.map(M[M.cu == 0].set_index("hucre").R_1s)
M["RR0"] = M.R_1s / M.R0

# 1) sicaklik katsayisi, WLTC disarida
jr = pd.read_csv(os.path.join(od, "g3_kalite_b_komsu_sapma.csv"))
jr["tur"] = jr.hucre.map(tur)
s = jr[(jr.tur != "WLTC") & (jr.d_T.abs() > 0.3)]
b = np.polyfit(s.d_T, s.d_logR, 1)
# bootstrap (hucre duzeyinde)
rng = np.random.default_rng(1)
hs = s.hucre.unique(); bs = []
for _ in range(500):
    pick = rng.choice(hs, len(hs))
    ss = pd.concat([s[s.hucre == h] for h in pick])
    bs.append(np.polyfit(ss.d_T, ss.d_logR, 1)[0])
log(f"1) Hucre ici komsu-fark katsayisi (WLTC disarida, |dT|>0,3 K, n={len(s)}, hucre={len(hs)}): {100*b[0]:.2f} %/K, "
    f"%95 GA [{100*np.quantile(bs,.025):.2f}, {100*np.quantile(bs,.975):.2f}]")
pair = pd.read_csv(os.path.join(od, "g3_kalite_c_ot_rt_cift.csv"))
pair["tur"] = pair.hucre.map(tur)
p = pair[pair.tur != "WLTC"]
h = p[p.age_temp == 25].dlnR.median()
for T in [40, 10]:
    q = p[p.age_temp == T]
    log(f"1) OT-RT (WLTC disarida) {T} C: {100*((q.dlnR-h)/q.dT).median():.2f} %/K (n={len(q)}; 25 C gecmis duzeltmesi {100*h:.2f} %)")
alpha = b[0]

# 2) cu27 sicaklik duzeltmesi
M["R_1s_Tduz"] = M.R_1s * np.exp(-alpha * (M.t_avg - 25.0))  # 25 C'ye indirgeme: R25 = R(T) * exp(-a (T-25))
M["RR0_Tduz"] = M.R_1s_Tduz / M.hucre.map(M[M.cu == 0].set_index("hucre").R_1s_Tduz)
c27 = M[M.cu == 27]
log(f"2) cu27: n={len(c27)}, t_avg ortanca={c27.t_avg.median():.2f} C; duzeltmeyle R/R0 degisimi ortanca={100*(c27.RR0_Tduz/c27.RR0-1).median():.2f} %, "
    f"en buyuk |{100*(c27.RR0_Tduz/c27.RR0-1).abs().max():.2f}| %")
log(f"2) cu27 tur dagilimi: {c27.tur.value_counts().to_dict()}")
allM = M.copy()
d = 100 * (allM.RR0_Tduz / allM.RR0 - 1)
log(f"2) Butun SOC50 olcumlerinde sicaklik duzeltmesinin R/R0'a etkisi: |etki|>1 % olan olcum={int((d.abs()>1).sum())} / {len(d)}; "
    f">2 %: {int((d.abs()>2).sum())}; cu dagilimi (>2 %): {allM.loc[d.abs()>2,'cu'].value_counts().sort_index().to_dict()}")
# esit-kayip ara degerinde cu27 kullanilan hucreler
use = []
for hh, dd in M.groupby("hucre"):
    k = dd.kayip.values; cu = dd.cu.values
    for x in [0.10, 0.15, 0.20, 0.25, 0.30]:
        for j in range(1, len(k)):
            if k[j - 1] < x <= k[j]:
                use.append(dict(hucre=hh, tur=tur[hh], kayip=x, cu_alt=cu[j - 1], cu_ust=cu[j], cu27=(27 in (cu[j - 1], cu[j]))))
                break
use = pd.DataFrame(use)
log("2) Esit-kayip ara degerinde komsu CU'lardan biri cu27 olan hucre sayisi (kayip esigi x tur):")
log(use[use.cu27].groupby(["kayip", "tur"]).size().unstack(fill_value=0).to_string())
M[["hucre", "cu", "t_avg", "R_1s", "R_1s_Tduz", "RR0", "RR0_Tduz", "kayip"]].to_csv(os.path.join(od, "g3_sicaklik_duzeltmeli_R.csv"), index=False)

# 3) son aralik: ln R artis hizi
rows = []
for hh, dd in M.groupby("hucre"):
    dd = dd.set_index("cu")
    if all(c in dd.index for c in [24, 26, 28]):
        rows.append(dict(hucre=hh, tur=tur[hh], h24_26=(np.log(dd.R_1s[26]) - np.log(dd.R_1s[24])) / (dd.gun[26] - dd.gun[24]),
                         h26_28=(np.log(dd.R_1s[28]) - np.log(dd.R_1s[26])) / (dd.gun[28] - dd.gun[26]),
                         dk24_26=(dd.kayip[26] - dd.kayip[24]) / (dd.gun[26] - dd.gun[24]),
                         dk26_28=(dd.kayip[28] - dd.kayip[26]) / (dd.gun[28] - dd.gun[26])))
rr = pd.DataFrame(rows)
for t_, s_ in rr.groupby("tur"):
    log(f"3) {t_}: ln R_1s artis hizi %/gun cu24-26 ortanca={100*s_.h24_26.median():.3f}, cu26-28 ortanca={100*s_.h26_28.median():.3f}; "
        f"kayip hizi puan/gun {100*s_.dk24_26.median():.4f} -> {100*s_.dk26_28.median():.4f}; "
        f"hizi dusen hucre {int((s_.h26_28 < s_.h24_26).sum())}/{len(s_)}")
rr.to_csv(os.path.join(od, "g3_son_aralik_hiz.csv"), index=False)
ct = cap.groupby("cu").ts_cap_son.median()
log("3) cu 26/27/28 kapasite olcum tarihleri (ortanca): " + ", ".join(f"{c}: {pd.to_datetime(ct[c], unit='s'):%Y-%m-%d}" for c in [26, 27, 28]))

# 4) CU0 cift olcum, SOC50
rep = pd.read_csv(os.path.join(od, "g3_tekrar_olcum_cu0.csv"))
r5 = rep[rep.soc_nom == 50]
log(f"4) CU0 SOC50 cift olcumlu hucre: {r5.hucre.tolist()}; R_1s son/ilk-1 (%): {r5.R_1s_fark_yuzde.round(2).tolist()}")
log(f"4) Butun SOC: R_1s fark SD={rep.R_1s_fark_yuzde.std():.2f} % (tek olcum tekrarlanabilirligi ~ SD/sqrt2 = {rep.R_1s_fark_yuzde.std()/np.sqrt(2):.2f} %)")

# 5) R0 secimi ve kopya saçılımı
piv = M.pivot_table(index="hucre", columns="cu", values="R_1s")
r0s = {"cu0": piv[0], "ort01": piv[[0, 1]].mean(axis=1), "min012": piv[[0, 1, 2]].min(axis=1)}
pid = dict(zip(cfg.hucre, cfg.parameter_id))
out = []
for nm, r0 in r0s.items():
    M["rr"] = M.R_1s / M.hucre.map(r0)
    M["pid"] = M.hucre.map(pid)
    for x in [0.10, 0.20, 0.30]:
        vals = []
        for hh, dd in M[M.tur != "WLTC"].groupby("hucre"):
            k = dd.kayip.values; y = dd.rr.values
            for j in range(1, len(k)):
                if k[j - 1] < x <= k[j]:
                    vals.append(dict(hucre=hh, pid=pid[hh], v=y[j - 1] + (y[j] - y[j - 1]) * (x - k[j - 1]) / (k[j] - k[j - 1])))
                    break
        v = pd.DataFrame(vals)
        g = v.groupby("pid").v.agg(["size", "std", "mean"])
        g = g[g["size"] >= 2]
        out.append(dict(R0=nm, kayip=x, n_kosul=len(g), kopya_sd_ortanca=g["std"].median(), ort_RR0_ortanca=g["mean"].median()))
o = pd.DataFrame(out)
log("5) R0 tanimina gore esit kayipta kopya R/R0 SD'si (WLTC disarida):")
log(o.round(4).to_string(index=False))
o.to_csv(os.path.join(od, "g3_R0_secimi_kopya_sd.csv"), index=False)

# 6) nicemleme
log(f"6) v_raw cozunurlugu 0,1 mV; 1 A'de R'de +-0,1 mOhm (iki ornek farki: en cok 0,1 mOhm yuvarlama). SOC50 CU0 R_10ms ortanca="
    f"{M[M.cu==0].R_10ms.median():.2f} mOhm -> %{100*0.1/M[M.cu==0].R_10ms.median():.2f}; R_1s ortanca {M[M.cu==0].R_1s.median():.2f} -> %{100*0.1/M[M.cu==0].R_1s.median():.2f}")
with open(os.path.join(od, "g3_ek_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
print("\n".join(L))
