"""Veri kalitesi denetimi - adim 7: veri kalitesi cozumlemesi (gorev maddesi 4a-4h) ve hucre sayilari (madde 5).

Kullanim: python g3_07_kalite.py <cikti_klasoru> <cell_overview.txt>
Ana olcu: RT (25 C), SOC 50 %, +1 A sarj darbesinin ham 1 s direnci (R_1s). R0 = hucrenin ilk CU'su (cu 0).
CU numaralari kuresel (0..28); tezdeki numara = cu + 1.
"""
import sys, os, re
import numpy as np
import pandas as pd

od, f_ov = sys.argv[1:3]
L = []
def log(s=""):
    L.append(str(s))

R = pd.read_csv(os.path.join(od, "g3_direnc_tablosu.csv"))
cap = pd.read_csv(os.path.join(od, "g3_kapasite.csv"))
cfg = pd.read_csv(os.path.join(od, "g3_cfg_hucre.csv"))
cfg = cfg[cfg.parameter_id > 0].copy()
cfg["tur"] = cfg.age_type.map({1: "takvim", 2: "cevrim", 3: "WLTC"})
kos = cfg[["hucre", "parameter_id", "tur", "age_temp", "age_soc", "age_chg_rate", "age_dischg_rate", "age_profile",
           "V_max_cyc_V", "V_min_cyc_V", "slave_id", "cell_id"]]
R = R.merge(kos[["hucre", "tur", "age_temp"]], on="hucre", how="left")
cap = cap.merge(kos[["hucre", "tur", "age_temp"]], on="hucre", how="left")
c0 = cap[cap.cu == 0].set_index("hucre").cap_meas_Ah
cap["C0"] = cap.hucre.map(c0)
cap["kayip"] = 1 - cap.cap_meas_Ah / cap.C0
R["C0"] = R.hucre.map(c0)
R["kayip"] = 1 - R.cap_meas_Ah / R.C0
M = R[R.soc_nom == 50].copy()
r0 = M[M.cu == 0].set_index("hucre").R_1s
M["R0"] = M.hucre.map(r0)
M["RR0"] = M.R_1s / M.R0

# ---------------- veri sahibinin durum tablosu (Cell Overview) ----------------
txt = open(f_ov, encoding="utf-8").read().splitlines()
st = [i for i, l in enumerate(txt) if l.startswith("S-C ID | fail date")][0]
end = [i for i, l in enumerate(txt) if l.startswith("##### SHEET") and i > st]
end = end[0] if end else len(txt)
recs = []
for l in txt[st + 1:end]:
    tok = [t.strip() for t in l.split("|")]
    for k, t in enumerate(tok):
        if re.fullmatch(r"\d\d - \d\d", t):
            rest = [x for x in tok[k + 1:k + 8] if x != ""]
            # rest: tarih, neden, son CU, man?  (survivor icin tarih '-')
            if len(rest) >= 3:
                recs.append(dict(slave_id=int(t[:2]), cell_id=int(t[-2:]), bitis_tarihi=rest[0], neden=rest[1],
                                 son_cu_tez=rest[2], manuel=rest[3] if len(rest) > 3 else ""))
fail = pd.DataFrame(recs).drop_duplicates(["slave_id", "cell_id"])
fail = fail.merge(kos[["hucre", "slave_id", "cell_id", "tur", "parameter_id"]], on=["slave_id", "cell_id"], how="left")
fail.to_csv(os.path.join(od, "g3_sahip_durum_tablosu.csv"), index=False)
log("== Veri sahibinin hucre durum tablosu (Cycling Experiment Cell Overview, Parameters sayfasi)")
log(f"kayit={len(fail)} hucreyle eslesen={fail.hucre.notna().sum()}")
log(fail.groupby(["tur", "neden"]).size().unstack(fill_value=0).to_string())

# ---------------- (a) kopya tutarliligi ----------------
log("\n== (a) Kopya tutarliligi")
i0 = M[M.cu == 0].copy()
g = i0.groupby("parameter_id")
a0 = pd.DataFrame(dict(n=g.size(), R0_ort=g.R_1s.mean(), R0_cv=100 * g.R_1s.std() / g.R_1s.mean(),
                       R0_aralik_yuzde=100 * (g.R_1s.max() - g.R_1s.min()) / g.R_1s.mean(),
                       C0_cv=100 * g.cap_meas_Ah.std() / g.cap_meas_Ah.mean()))
a0.to_csv(os.path.join(od, "g3_kalite_a_baslangic_kopya.csv"))
allR0 = i0.R_1s; allC0 = i0.cap_meas_Ah
log(f"Butun hucreler CU0 (SOC50 R_1s): n={len(allR0)} ortanca={allR0.median():.2f} mOhm, CV={100*allR0.std()/allR0.mean():.2f} %, "
    f"min={allR0.min():.2f} max={allR0.max():.2f}")
log(f"Butun hucreler C0: ortanca={allC0.median():.4f} Ah, CV={100*allC0.std()/allC0.mean():.2f} %, min={allC0.min():.4f} max={allC0.max():.4f}")
log(f"Kosul ici R0 CV (%): ortanca={a0.R0_cv.median():.2f} p90={a0.R0_cv.quantile(.9):.2f} max={a0.R0_cv.max():.2f} (kosul {a0.R0_cv.idxmax()})")
log(f"Kosul ici C0 CV (%): ortanca={a0.C0_cv.median():.3f} p90={a0.C0_cv.quantile(.9):.3f} max={a0.C0_cv.max():.3f}")
# zaman icinde ayrisma: her kosul-CU'da 3 hucre varsa R/R0 ve kayip saçılımı
Mk = M
gg = Mk.groupby(["parameter_id", "cu"])
sp = pd.DataFrame(dict(n=gg.size(), RR0_ort=gg.RR0.mean(), RR0_sd=gg.RR0.std(), RR0_aralik=gg.RR0.max() - gg.RR0.min(),
                       kayip_ort=gg.kayip.mean(), kayip_sd=gg.kayip.std(), kayip_aralik=gg.kayip.max() - gg.kayip.min())).reset_index()
sp = sp[sp.n == 3]
sp["kayip_bin"] = pd.cut(sp.kayip_ort, [-0.05, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.5])
sp.to_csv(os.path.join(od, "g3_kalite_a_kopya_zaman.csv"), index=False)
t = sp.groupby("kayip_bin", observed=True).agg(n_kosul_cu=("n", "size"), RR0_sd_ortanca=("RR0_sd", "median"),
                                               RR0_sd_p90=("RR0_sd", lambda s: s.quantile(.9)),
                                               kayip_sd_ortanca=("kayip_sd", "median"))
log("Ayni kosul-CU'da 3 kopya varken, ortalama kapasite kaybi dilimine gore kopya saçılımı (R/R0 SD, kayip SD):")
log(t.round(4).to_string())
# en cok ayrisan kosullar (son ortak CU'da R/R0 araligi)
last = sp.sort_values("cu").groupby("parameter_id").tail(1).sort_values("RR0_aralik", ascending=False)
log("Son ortak CU'da R/R0 araligi en buyuk 8 kosul:")
log(last.head(8)[["parameter_id", "cu", "RR0_ort", "RR0_aralik", "kayip_ort", "kayip_aralik"]].round(3).to_string(index=False))
# esit kapasite kaybinda (C/C0=0.9) kopya farki: her hucre icin R/R0'in kayip=10 %'daki dogrusal ara degeri
def interp_at(df, x, col="RR0"):
    df = df.sort_values("cu")
    k = df.kayip.values; y = df[col].values
    # ilk kez x'i gectigi aralik
    for j in range(1, len(k)):
        if k[j - 1] < x <= k[j]:
            return y[j - 1] + (y[j] - y[j - 1]) * (x - k[j - 1]) / (k[j] - k[j - 1])
    return np.nan
eq = []
for h, d in Mk.groupby("hucre"):
    for x in [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]:
        eq.append(dict(hucre=h, parameter_id=d.parameter_id.iloc[0], kayip=x, RR0=interp_at(d, x)))
eq = pd.DataFrame(eq).merge(kos[["hucre", "tur"]], on="hucre")
eq.to_csv(os.path.join(od, "g3_kalite_a_esit_kayipta_RR0.csv"), index=False)
ge = eq.dropna().groupby(["parameter_id", "kayip"])
w = ge.RR0.agg(["size", "std", "mean"]).reset_index()
w = w[w["size"] >= 2]
log("Esit kapasite kaybinda (dogrusal ara deger) kosul ici R/R0 SD (en az 2 kopya):")
log(w.groupby("kayip").agg(n_kosul=("size", "size"), sd_ortanca=("std", "median"), sd_p90=("std", lambda s: s.quantile(.9))).round(4).to_string())

# ---------------- (b) aykiri hucre ve olcumler ----------------
log("\n== (b) Aykiri hucreler ve olcumler")
med, mad = allR0.median(), 1.4826 * (allR0 - allR0.median()).abs().median()
z = (i0.set_index("hucre").R_1s - med) / mad
log(f"R0 (CU0, SOC50, R_1s) saglam z>3.5 olan hucre: {list(z[z.abs()>3.5].round(2).items())}")
zc = (i0.set_index("hucre").cap_meas_Ah - allC0.median()) / (1.4826 * (allC0 - allC0.median()).abs().median())
log(f"C0 saglam z>3.5 olan hucre: {list(zc[zc.abs()>3.5].round(2).items())}")
# kosul ici: hucrenin R0'i kosul ortancasindan %5'ten fazla sapiyor mu
i0["kosul_ort"] = i0.groupby("parameter_id").R_1s.transform("median")
i0["sapma_yuzde"] = 100 * (i0.R_1s / i0.kosul_ort - 1)
log(f"Kosul ortancasindan R0 sapmasi >5 % olan hucre: {list(i0.loc[i0.sapma_yuzde.abs()>5, ['hucre','sapma_yuzde']].round(1).itertuples(index=False, name=None))}")
# hucre ici sicrama: log R'nin komsu CU ortalamasindan farki (ilk ve son CU haric)
jr = []
for h, d in M.sort_values("cu").groupby("hucre"):
    lr = np.log(d.R_1s.values); cu = d.cu.values; t = d.t_avg.values
    for j in range(1, len(d) - 1):
        jr.append(dict(hucre=h, cu=cu[j], d_logR=lr[j] - 0.5 * (lr[j - 1] + lr[j + 1]),
                       d_T=t[j] - 0.5 * (t[j - 1] + t[j + 1]), RR0=d.RR0.values[j], kayip=d.kayip.values[j]))
jr = pd.DataFrame(jr)
s_rob = 1.4826 * (jr.d_logR - jr.d_logR.median()).abs().median()
jr["z"] = (jr.d_logR - jr.d_logR.median()) / s_rob
jr.to_csv(os.path.join(od, "g3_kalite_b_komsu_sapma.csv"), index=False)
log(f"Hucre ici komsu-CU sapmasi (log R_1s): saglam SD={100*s_rob:.2f} %; |z|>5 olan olcum: {(jr.z.abs()>5).sum()} / {len(jr)}")
log(jr[jr.z.abs() > 5].sort_values("z", key=np.abs, ascending=False).head(15).round(3).to_string(index=False))
# akim bayragi
fl = R[R.bayrak_akim]
log(f"Akim bayragi (|I-1 A|>0,02 A ya da |I0|>0,01 A) RT olcum: {len(fl)}; SOC50: {(fl.soc_nom==50).sum()}")
log(fl[["hucre", "cu", "soc_nom", "I_sapma_max", "I0", "R_1s"]].to_string(index=False))
# 1 s < 100 ms (fiziksel olmayan)
bad = R[R.R_1s < R.R_100ms]
log(f"R_1s < R_100ms olan RT olcum: {len(bad)} (SOC50: {(bad.soc_nom==50).sum()})")
# yan deney ve asiri sarj hucreleri
yan = ["P002-3", "P003-3", "P004-3", "P006-1", "P007-3", "P008-2", "P010-2", "P011-3", "P012-1", "P014-2", "P015-3", "P016-1"]
log(f"Yan deney (CU24 tez = cu 23 oncesi 2,5 gun SOC10'da bekletilen) hucreler: {yan}")

# ---------------- (c) sicaklik ----------------
log("\n== (c) Kontrol testi sicakligi")
ct = M.groupby("cu").agg(n=("hucre", "size"), t_pls_ort=("t_avg", "mean"), t_pls_min=("t_avg", "min"), t_pls_max=("t_avg", "max"),
                         t_cap_bas_ort=("t_cap_bas", "mean"))
ct.to_csv(os.path.join(od, "g3_kalite_c_cu_sicaklik.csv"))
log(ct.round(2).to_string())
log(f"SOC50 RT darbe t_avg: ortanca={M.t_avg.median():.2f} C; |t-25|>1 K olan olcum={(M.t_avg.sub(25).abs()>1).sum()} / {len(M)}; "
    f">2 K: {(M.t_avg.sub(25).abs()>2).sum()}")
# sicaklik duyarliligi 1: hucre ici komsu farki
ok = jr.d_T.abs() > 0.3
b1 = np.polyfit(jr.loc[ok, "d_T"], jr.loc[ok, "d_logR"], 1) if ok.sum() > 20 else [np.nan, np.nan]
log(f"Hucre ici komsu fark regresyonu d(lnR)/dT (|dT|>0,3 K, n={ok.sum()}): {100*b1[0]:.2f} %/K")
# sicaklik duyarliligi 2: OT - RT ayni CU (25 C hucreleri gecmis etkisini verir)
allp = pd.read_csv(os.path.join(od, "g3_pls_direnc_tum.csv.gz"))
ot = allp[(allp.is_rt == 0) & (allp.soc_nom == 50)].sort_values("ts0")
rt = allp[(allp.is_rt == 1) & (allp.soc_nom == 50)].sort_values("ts0")
pair = pd.merge_asof(ot, rt[["hucre", "ts0", "R_1s", "R_10ms", "t_avg"]], on="ts0", by="hucre", direction="backward",
                     suffixes=("_ot", "_rt"), tolerance=4 * 86400)
pair = pair.dropna(subset=["R_1s_rt"]).merge(kos[["hucre", "age_temp"]], on="hucre")
pair["dlnR"] = np.log(pair.R_1s_ot / pair.R_1s_rt); pair["dT"] = pair.t_avg_ot - pair.t_avg_rt
h25 = pair[pair.age_temp == 25]
log(f"25 C hucreleri: OT(desarj sonrasi)-RT(sarj sonrasi) ln R_1s farki ortanca={100*h25.dlnR.median():.2f} % (gecmis etkisi), n={len(h25)}")
for T in [40, 10]:
    s = pair[pair.age_temp == T]
    k = (s.dlnR - h25.dlnR.median()) / s.dT
    log(f"{T} C hucreleri: (ln R_OT/R_RT - gecmis)/dT ortanca={100*k.median():.2f} %/K (dT ortanca={s.dT.median():.1f} K, n={len(s)})")
pair.to_csv(os.path.join(od, "g3_kalite_c_ot_rt_cift.csv"), index=False)
# CU27 (tez CU28) ve CU28 (tez CU29) icin beklenen sicaklik etkisi
for c in [26, 27, 28]:
    s = M[M.cu == c]
    log(f"cu {c}: t_avg ortanca={s.t_avg.median():.2f} C, 25 C'den sapma ortanca={s.t_avg.median()-25:.2f} K")
# CU27'de komsuya gore R sapmasi
for c in [26, 27]:
    s = jr[jr.cu == c]
    log(f"cu {c}: komsu-CU log R sapmasi ortanca={100*s.d_logR.median():.2f} %, komsu dT ortanca={s.d_T.median():.2f} K, n={len(s)}")

# ---------------- (d) duzenek / kanal ----------------
log("\n== (d) Duzenek (slave) ve kanal")
i0 = i0.merge(kos[["hucre", "age_temp", "tur", "slave_id", "cell_id"]].rename(columns={"age_temp": "T_yas"}), on="hucre", suffixes=("", "_c"))
from scipy import stats
grp = [d.R_1s.values for _, d in i0.groupby("slave_id")]
F, pv = stats.f_oneway(*grp)
kw = stats.kruskal(*grp)
log(f"CU0 R0 (butun hucreler yeni, hepsi 25 C'de olculdu) slave'e gore tek yonlu ANOVA: F={F:.2f} p={pv:.3g}; Kruskal p={kw.pvalue:.3g}")
grp = [d.R_1s.values for _, d in i0.groupby("cell_id")]
F2, pv2 = stats.f_oneway(*grp)
log(f"CU0 R0 kanala (0-11) gore ANOVA: F={F2:.2f} p={pv2:.3g}")
sl = i0.groupby("slave_id").R_1s.agg(["size", "median"]).round(2)
log("slave basina R0 ortancasi: " + ", ".join(f"S{int(k)}:{v['median']} (n={int(v['size'])})" for k, v in sl.iterrows()))
# slave - sicaklik karisikligi
ct2 = pd.crosstab(i0.slave_id, i0.T_yas)
log("slave x yaslanma sicakligi (hucre sayisi):")
log(ct2.to_string())
# kosul ici: kopyalar ayni slave'de mi?
same = kos.groupby("parameter_id").slave_id.nunique()
log(f"Kopyalari 3 farkli slave'de olan kosul: {(same==3).sum()} / {len(same)}; 2 slave: {(same==2).sum()}; 1 slave: {(same==1).sum()}")
# slave etkisi gecikmeli: R/R0 egimi yerine CU0 farki yeterli; ayrica parameter_nr ile R0
grp = [d.R_1s.values for _, d in i0.groupby("parameter_nr")]
log(f"CU0 R0 kopya numarasina (1/2/3) gore ANOVA p={stats.f_oneway(*grp)[1]:.3g}")

# ---------------- (e) ilk CU'larda dusus, R0 secimi ----------------
log("\n== (e) Ilk kontrol testlerinde direnc dususu ve R0 secimi")
piv = M.pivot_table(index="hucre", columns="cu", values="R_1s")
for c in [1, 2, 3]:
    q = piv[c] / piv[0]
    log(f"R_1s(cu{c})/R_1s(cu0): ortanca={q.median():.4f}; <1 olan hucre={int((q<1).sum())}/{int(q.notna().sum())}; <0,98: {int((q<0.98).sum())}")
first3 = piv[[0, 1, 2]].min(axis=1)
M["R0_min3"] = M.hucre.map(first3)
M["RR0_min3"] = M.R_1s / M.R0_min3
d = (M.RR0 - M.RR0_min3)
log(f"R0 = ilk CU yerine ilk 3 CU'nun en kucugu: R0 orani (min3/cu0) ortanca={np.nanmedian(first3/piv[0]):.4f}, min={np.nanmin(first3/piv[0]):.4f}")
lastrow = M.sort_values("cu").groupby("hucre").tail(1)
log(f"Son olcumde R/R0 farki (cu0 tabanli - min3 tabanli): ortanca={np.nanmedian(lastrow.RR0-lastrow.RR0_min3):.4f}, p95={np.nanquantile(lastrow.RR0-lastrow.RR0_min3,.95):.4f}, max={np.nanmax(lastrow.RR0-lastrow.RR0_min3):.4f}")
# turlere gore ilk dusus
for tur in ["takvim", "cevrim", "WLTC"]:
    hs = kos[kos.tur == tur].hucre
    q = (piv[1] / piv[0]).reindex(hs)
    log(f"  {tur}: R(cu1)/R(cu0) ortanca={q.median():.4f}, <1 olan {int((q<1).sum())}/{int(q.notna().sum())}")
# CU0 cift olcum
rep = pd.read_csv(os.path.join(od, "g3_tekrar_olcum_cu0.csv"))
r50 = rep[rep.soc_nom == 50]
log(f"CU0 cift olcum (ayni gun, saatler arayla): butun SOC n={len(rep)}, SOC50 n={len(r50)}; R_1s son/ilk-1 ortanca={rep.R_1s_fark_yuzde.median():.2f} %, |fark| p95={rep.R_1s_fark_yuzde.abs().quantile(.95):.2f} %")
M[["hucre", "cu", "R_1s", "R0", "RR0", "R0_min3", "RR0_min3", "kayip", "t_avg"]].to_csv(os.path.join(od, "g3_kalite_e_R0_secimi.csv"), index=False)

# ---------------- (f) kapasite sicramalari ----------------
log("\n== (f) Ardisik iki CU arasinda kapasite sicramasi")
cap = cap.sort_values(["hucre", "cu"])
cap["dkayip"] = cap.groupby("hucre").kayip.diff()
cap["dgun"] = cap.groupby("hucre").gun.diff()
cap["dcu"] = cap.groupby("hucre").cu.diff()
big = cap[cap.dkayip > 0.05]
log(f"Ardisik CU'lar arasinda kayip artisi >5 puan (C0'a gore): {len(big)} aralik, {big.hucre.nunique()} hucre, {big.parameter_id.nunique()} kosul")
log(big.groupby("tur").agg(aralik=("hucre", "size"), hucre=("hucre", "nunique"), kosul=("parameter_id", "nunique")).to_string())
bk = big.groupby("parameter_id").agg(aralik=("hucre", "size"), hucre=("hucre", "nunique"), en_buyuk=("dkayip", "max"))
bk.to_csv(os.path.join(od, "g3_kalite_f_kapasite_sicrama_kosul.csv"))
log("Kosul basina (>5 puan sicrama): " + ", ".join(f"P{int(k)}:{int(v.aralik)}" for k, v in bk.iterrows()))
up = cap[cap.dkayip < -0.01]
log(f"Kapasite ARTISI >1 puan (geri kazanim/olcum): {len(up)} aralik; cu dagilimi {up.cu.value_counts().sort_index().to_dict()}")
cap.to_csv(os.path.join(od, "g3_kalite_f_kapasite_adim.csv"), index=False)
log(f"CU atlayan hucre-aralik (dcu>1): {int((cap.dcu>1).sum())} ; hucreler: {sorted(cap.loc[cap.dcu>1,'hucre'].unique().tolist())}")

# ---------------- (g) kapasite - direnc gecikmesi ----------------
log("\n== (g) Kapasite olcumu bitisi ile RT darbe arasindaki gecikme")
gd = R.groupby("soc_nom").gecikme_h.describe(percentiles=[.5, .95])
log(gd.round(2).to_string())
log(f"SOC50 gecikme >12 h olan olcum: {(M.gecikme_h>12).sum()} ; cu dagilimi {M.loc[M.gecikme_h>12,'cu'].value_counts().sort_index().to_dict()}")

# ---------------- (h) CU araliklari ve dinlenme ----------------
log("\n== (h) Kontrol testleri arasi sure, dinlenme ve geri donen etkiler")
cu_t = cap.groupby("cu").ts_cap_son.median()
log("CU'lar arasi gun (ortanca zaman): " + ", ".join(f"{int(k)}:{v:.1f}" for k, v in (cu_t.diff() / 86400).dropna().items()))
# yan deney hucreleri cu23'te: R ve kapasite komsu CU'lara gore
yr = []
for h, d in M.groupby("hucre"):
    d = d.set_index("cu")
    if all(c in d.index for c in [22, 23, 24]):
        yr.append(dict(hucre=h, yan=h in yan, dlnR_23=np.log(d.R_1s[23]) - 0.5 * (np.log(d.R_1s[22]) + np.log(d.R_1s[24])),
                       dlnR_23_24=np.log(d.R_1s[24]) - np.log(d.R_1s[23])))
yr = pd.DataFrame(yr).merge(kos[["hucre", "tur", "parameter_id"]], on="hucre")
tk = yr[yr.tur == "takvim"]
log(f"Takvim hucreleri cu23 (tez CU24): log R_1s'nin komsu ortalamadan sapmasi - yan deney n={tk.yan.sum()} ortanca={100*tk[tk.yan].dlnR_23.median():.2f} %; "
    f"digerleri n={(~tk.yan).sum()} ortanca={100*tk[~tk.yan].dlnR_23.median():.2f} %")
cy = cap[(cap.cu.isin([22, 23, 24]))].pivot_table(index="hucre", columns="cu", values="kayip")
cy["yan"] = cy.index.isin(yan)
cy["d23"] = cy[23] - 0.5 * (cy[22] + cy[24])
log(f"Yan deney hucreleri cu23 kayip sapmasi (komsuya gore, puan) ortanca={100*cy[cy.yan].d23.median():.2f}; diger takvim: "
    f"{100*cy[(~cy.yan) & cy.index.isin(kos[kos.tur=='takvim'].hucre)].d23.median():.2f}")
yr.to_csv(os.path.join(od, "g3_kalite_h_yan_deney.csv"), index=False)
# uzun aralik (cu27 -> cu28, ~6 hafta, son CU hava sogutmali): gunluk R artis hizi
rate = []
for h, d in M.sort_values("cu").groupby("hucre"):
    d = d.set_index("cu")
    if all(c in d.index for c in [25, 26, 27, 28]):
        g1 = (np.log(d.R_1s[27]) - np.log(d.R_1s[25])) / (d.gun[27] - d.gun[25])
        g2 = (np.log(d.R_1s[28]) - np.log(d.R_1s[27])) / (d.gun[28] - d.gun[27])
        rate.append(dict(hucre=h, hiz_25_27=g1, hiz_27_28=g2, t27=d.t_avg[27], t28=d.t_avg[28]))
rate = pd.DataFrame(rate).merge(kos[["hucre", "tur"]], on="hucre")
for tur in ["takvim", "cevrim", "WLTC"]:
    s = rate[rate.tur == tur]
    if len(s):
        log(f"{tur}: ln R_1s artis hizi (%/gun) cu25-27 ortanca={100*s.hiz_25_27.median():.3f}, cu27-28 ortanca={100*s.hiz_27_28.median():.3f}, n={len(s)}")
rate.to_csv(os.path.join(od, "g3_kalite_h_son_aralik.csv"), index=False)
# CU oncesi dinlenme: son duzenli islem EOC'si ile kapasite olcumu baslangici arasi
reg = pd.read_csv(os.path.join(od, "g3_duzenli_eoc.csv.gz")).sort_values("timestamp_s")
cc = cap.sort_values("ts_cap_bas")
mm = pd.merge_asof(cc, reg[["hucre", "timestamp_s"]], left_on="ts_cap_bas", right_on="timestamp_s", by="hucre", direction="backward")
mm["dinlenme_h"] = (mm.ts_cap_bas - mm.timestamp_s) / 3600
for tur in ["cevrim", "WLTC"]:
    s = mm[(mm.tur == tur) & (mm.cu > 0)]
    log(f"{tur}: son duzenli islem sonu -> kapasite olcumu baslangici (h): ortanca={s.dinlenme_h.median():.1f}, p5={s.dinlenme_h.quantile(.05):.1f}, p95={s.dinlenme_h.quantile(.95):.1f}")

# ---------------- (5) hucre sayilari ----------------
log("\n== (5) Hucre sayilari ve ulasilan kapasite kaybi")
hc = cap.groupby("hucre").agg(cu_sayisi=("cu", "size"), son_cu=("cu", "max"), son_gun=("gun", "max"), son_efc=("efc", "max"),
                               C0=("C0", "first"), kayip_son=("kayip", "last"), kayip_max=("kayip", "max")).reset_index()
nr = M.groupby("hucre").agg(R_olcum_sayisi=("R_1s", "count"), RR0_son=("RR0", "last")).reset_index()
hc = hc.merge(nr, on="hucre", how="left").merge(kos, on="hucre").merge(fail[["hucre", "neden", "son_cu_tez", "manuel"]], on="hucre", how="left")
# her esik icin, R olcumu olan bir CU'da kayip esigi gecti mi
for x in [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40]:
    reached = M[M.kayip >= x].hucre.unique()
    hc[f"R_ile_kayip_ge_{int(100*x)}"] = hc.hucre.isin(reached)
hc.to_csv(os.path.join(od, "g3_hucre_ozet.csv"), index=False)
tab = hc.groupby("tur").agg(hucre=("hucre", "size"), kosul=("parameter_id", "nunique"),
                            gun_ortanca=("son_gun", "median"), gun_max=("son_gun", "max"),
                            efc_ortanca=("son_efc", "median"), cu_ortanca=("cu_sayisi", "median"),
                            cu_min=("cu_sayisi", "min"), cu_max=("cu_sayisi", "max"),
                            **{f"kayip_ge_{p}": (f"R_ile_kayip_ge_{p}", "sum") for p in [5, 10, 15, 20, 25, 30, 40]})
log(tab.round(1).to_string())
tab.to_csv(os.path.join(od, "g3_hucre_sayilari_tur.csv"))
kt = hc.groupby("parameter_id").agg(tur=("tur", "first"), T=("age_temp", "first"), soc=("age_soc", "first"),
                                    chg=("age_chg_rate", "first"), dch=("age_dischg_rate", "first"), prof=("age_profile", "first"),
                                    Vmin=("V_min_cyc_V", "first"), Vmax=("V_max_cyc_V", "first"),
                                    n=("hucre", "size"), cu_ort=("cu_sayisi", "mean"), gun_max=("son_gun", "max"), efc_max=("son_efc", "max"),
                                    kayip_max_min=("kayip_max", "min"), kayip_max_max=("kayip_max", "max"),
                                    n10=("R_ile_kayip_ge_10", "sum"), n20=("R_ile_kayip_ge_20", "sum"), n30=("R_ile_kayip_ge_30", "sum"),
                                    bitis=("neden", lambda s: "; ".join(sorted(s.dropna().astype(str)))))
kt.to_csv(os.path.join(od, "g3_hucre_sayilari_kosul.csv"))
log(f"Toplam hucre {len(hc)}, toplam CU kapasite olcumu {int(hc.cu_sayisi.sum())}, SOC50 R olcumu {int(hc.R_olcum_sayisi.sum())}")
log("Bitis nedeni x tur:")
log(pd.crosstab(hc.neden.fillna("?"), hc.tur).to_string())
with open(os.path.join(od, "g3_kalite_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
print("\n".join(L))
