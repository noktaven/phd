"""Veri kalitesi denetimi - adim 2: ham EOC kayitlarindan her kontrol testinin (CU) kapasitesini al.

Kullanim: python g3_02_kapasite.py <eoc_klasoru> <cfg_klasoru> <cikti_klasoru>

Tanim: kapasite olcumu = EOC satiri, cyc_condition==2 (CHECKUP_RT), cyc_charged==0 (bosaltim),
v_max_target_V==4.2, v_min_target_V==2.5, i_dischg_min_A==-1 (1 A = C/3, CC-CV, kesme 0,15 A).
cap_meas_Ah = |delta_q_dischg_Ah| (olculen bosaltim yuku); cap_est_Ah = cap_aged_est_Ah (veri sahibinin
0 A kesmeye uzatilmis tahmini) ayrica tutulur. Ayni CU'da birden cok aday varsa en buyuk |dQ| alinir.
Kuresel CU numarasi: butun hucrelerin kapasite olcum zamanlari siralanir, 4 gunden buyuk bosluklarla
kumelenir (CU 0, 1, 2, ...).
"""
import sys, os, glob, re
import numpy as np
import pandas as pd

eoc_dir, cfg_dir, out_dir = sys.argv[1:4]
pat = re.compile(r"_P(\d{3})_(\d)_S(\d{2})_C(\d{2})\.csv")
caps, ops, logs = [], [], []
for f in sorted(glob.glob(os.path.join(eoc_dir, "cell_eocv2_P*.csv"))):
    pid, pnr, slave, chan = (int(x) for x in pat.search(f).groups())
    if pid == 0:
        continue  # S20 yan deney kanallari (P000) ayri; hucre kimligi yok
    hucre = f"P{pid:03d}-{pnr}"
    d = pd.read_csv(f, sep=";")
    d["efc"] = (d["total_q_chg_sum_Ah"] + d["total_q_dischg_sum_Ah"].abs()) / 2 / 3.0
    sel = d[(d.cyc_condition == 2) & (d.cyc_charged == 0) & (d.v_min_target_V.round(3) == 2.5)
            & (d.v_max_target_V.round(3) == 4.2) & (d.i_dischg_min_A.round(3) == -1.0)].copy()
    chg = d[(d.cyc_condition == 2) & (d.cyc_charged == 1)].copy()
    for _, r in sel.iterrows():
        # ayni CU'nun sarj kapasitesi: bu bosaltimdan once en yakin CHECKUP_RT sarji (24 saat icinde)
        c = chg[(chg.timestamp_s < r.timestamp_s) & (chg.timestamp_s > r.timestamp_s - 86400)]
        caps.append(dict(hucre=hucre, parameter_id=pid, parameter_nr=pnr, slave=slave, kanal=chan,
                         ts_cap_son=r.timestamp_s, ts_cap_bas=r.timestamp_s - r.cyc_duration_s,
                         cap_meas_Ah=abs(r.delta_q_dischg_Ah), cap_est_Ah=r.cap_aged_est_Ah,
                         cap_chg_Ah=(c.delta_q_chg_Ah.iloc[-1] if len(c) else np.nan),
                         t_cap_bas=r.t_start_degC, t_cap_son=r.t_end_degC,
                         sure_cap_s=r.cyc_duration_s, num_cu_sayac=r.num_cycles_checkup,
                         efc=r.efc, total_q_dch=abs(r.total_q_dischg_sum_Ah),
                         ocv_son=r.ocv_est_end_V, timestamp_origin=r.timestamp_origin))
    # duzenli isletim (cyc_condition==1) EOC satirlari: CU oncesi son islem zamani icin
    reg = d[d.cyc_condition == 1][["timestamp_s", "cyc_duration_s", "t_end_degC"]].copy()
    reg["hucre"] = hucre
    ops.append(reg)
    logs.append(f"{hucre}: eoc_satir={len(d)} kapasite_aday={len(sel)}")
cap = pd.DataFrame(caps).sort_values(["ts_cap_son"]).reset_index(drop=True)
# kuresel CU kumeleme
t = np.sort(cap.ts_cap_son.values)
edges = np.where(np.diff(t) > 4 * 86400)[0]
starts = np.r_[t[0], t[edges + 1]]
cap["cu"] = np.searchsorted(starts, cap.ts_cap_son.values, side="right") - 1
# ayni hucre ayni CU icinde birden cok aday: en buyuk olcum
cap = cap.sort_values(["hucre", "cu", "cap_meas_Ah"]).copy()
dup = cap.duplicated(["hucre", "cu"], keep=False)
logs.append(f"ayni hucre-CU icinde birden cok kapasite adayi olan satir: {dup.sum()}")
if dup.any():
    logs.append(cap[dup][["hucre", "cu", "ts_cap_son", "cap_meas_Ah", "sure_cap_s"]].to_string())
cap = cap.drop_duplicates(["hucre", "cu"], keep="last").sort_values(["hucre", "cu"]).reset_index(drop=True)
t_exp0 = cap.ts_cap_bas.min()
cap["gun"] = (cap.ts_cap_son - t_exp0) / 86400
# CU tarihleri
cu_tab = cap.groupby("cu").agg(n_hucre=("hucre", "size"), ts_min=("ts_cap_son", "min"),
                               ts_max=("ts_cap_son", "max"),
                               t_cap_bas_ort=("t_cap_bas", "mean"), t_cap_son_ort=("t_cap_son", "mean"))
cu_tab["tarih_min"] = pd.to_datetime(cu_tab.ts_min, unit="s").dt.strftime("%Y-%m-%d %H:%M")
cu_tab["tarih_max"] = pd.to_datetime(cu_tab.ts_max, unit="s").dt.strftime("%Y-%m-%d %H:%M")
cap.to_csv(os.path.join(out_dir, "g3_kapasite.csv"), index=False)
cu_tab.to_csv(os.path.join(out_dir, "g3_cu_tarihleri.csv"))
pd.concat(ops).to_csv(os.path.join(out_dir, "g3_duzenli_eoc.csv.gz"), index=False, compression="gzip")
# CFG: hucre kosulu
cfgs = []
for f in sorted(glob.glob(os.path.join(cfg_dir, "cell_cfg_P*.csv"))):
    pid, pnr, slave, chan = (int(x) for x in pat.search(f).groups())
    c = pd.read_csv(f, sep=";").iloc[0].to_dict()
    c.update(hucre=f"P{pid:03d}-{pnr}", dosya_slave=slave, dosya_kanal=chan)
    cfgs.append(c)
pd.DataFrame(cfgs).to_csv(os.path.join(out_dir, "g3_cfg_hucre.csv"), index=False)
with open(os.path.join(out_dir, "g3_kapasite_log.txt"), "w", encoding="utf-8") as fh:
    fh.write(f"kapasite satiri={len(cap)} hucre={cap.hucre.nunique()} cu_sayisi={cap.cu.nunique()}\n")
    fh.write(f"cu - num_cycles_checkup farki dagilimi: {(cap.cu - cap.num_cu_sayac).value_counts().to_dict()}\n")
    fh.write(cu_tab.to_string() + "\n")
    fh.write("\n".join(logs) + "\n")
print(len(cap))
