# Uçtan uca sınama: ham EOC (cell_eocv2_*.csv; veri kalitesi denetiminin açtığı kopya, salt okunur) okuyucu. Hiçbir uydurma yok.
# Çıktılar (kendi veri\ klasörüme):
#   eoc_cu.csv          : CU kapasite boşaltımları (cyc_condition=2, cyc_charged=0, 4,2->2,5 V, -1 A) + hemen önceki CU şarjı
#   eoc_lut.csv         : OCV–SOC noktaları (ocv_est_*, soc_est_*), seyreltilmiş; veri sahibinin SoC[OCV] tablosunun izi
#   eoc_duzenli.csv.gz  : düzenli işletim (cyc_condition=1) satırları, çevrim (17-64) ve WLTC (65-76) hücreleri
# Kullanım: python g6_eoc_oku.py <eoc_klasoru> <veri_cikti_klasoru>
import os
import sys
import glob
import datetime

import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

COLS = ["timestamp_s", "cyc_condition", "cyc_charged", "age_type", "age_temp", "age_soc", "age_chg_rate", "age_dischg_rate",
        "age_profile", "v_max_target_V", "v_min_target_V", "i_chg_max_A", "i_dischg_min_A", "i_chg_cutoff_A",
        "i_dischg_cutoff_A", "cap_aged_est_Ah", "delta_q_Ah", "delta_q_chg_Ah", "delta_q_dischg_Ah", "delta_e_Wh",
        "delta_e_dischg_Wh", "ocv_est_start_V", "ocv_est_end_V", "soc_est_start", "soc_est_end", "t_start_degC",
        "t_end_degC", "cyc_duration_s", "num_cycles_op", "num_cycles_checkup"]


def main():
    kl, out = sys.argv[1], sys.argv[2]
    print("başlangıç:", datetime.datetime.now().strftime("%H:%M:%S"))
    cu_rows, lut, duz = [], [], []
    files = sorted(glob.glob(os.path.join(kl, "cell_eocv2_P*.csv")))
    for fn in files:
        p = os.path.basename(fn).replace(".csv", "").split("_")
        pid, nr = int(p[2][1:]), int(p[3])
        if pid == 0:
            continue
        hucre = f"P{pid:03d}-{nr}"
        d = pd.read_csv(fn, sep=";", usecols=COLS)
        d = d.sort_values("timestamp_s").reset_index(drop=True)
        cap = d[(d.cyc_condition == 2) & (d.cyc_charged == 0) & (d.v_min_target_V.round(3) == 2.5)
                & (d.v_max_target_V.round(3) == 4.2) & (d.i_dischg_min_A.round(3) == -1.0)]
        for i, r in cap.iterrows():
            onceki = d.iloc[:i]
            ch = onceki[(onceki.cyc_condition == 2) & (onceki.cyc_charged == 1)]
            row = dict(hucre=hucre, parameter_id=pid, **{c: r[c] for c in COLS})
            if len(ch):
                c = ch.iloc[-1]
                row.update(chg_ts=c.timestamp_s, chg_v_max=c.v_max_target_V, chg_i_max=c.i_chg_max_A, chg_i_cut=c.i_chg_cutoff_A,
                           chg_q=c.delta_q_chg_Ah, chg_sure=c.cyc_duration_s, chg_ocv_end=c.ocv_est_end_V, chg_soc_end=c.soc_est_end,
                           chg_ocv_start=c.ocv_est_start_V, chg_soc_start=c.soc_est_start)
            cu_rows.append(row)
        ok = d[np.isfinite(d.ocv_est_end_V) & np.isfinite(d.soc_est_end)]
        lut.append(pd.DataFrame({"ocv": np.r_[ok.ocv_est_end_V.values, ok.ocv_est_start_V.values],
                                 "soc": np.r_[ok.soc_est_end.values, ok.soc_est_start.values]}).round({"ocv": 4, "soc": 4}).drop_duplicates())
        if pid >= 17:
            r1 = d[d.cyc_condition == 1].copy()
            r1["hucre"] = hucre
            r1["parameter_id"] = pid
            duz.append(r1)
    C = pd.DataFrame(cu_rows)
    C.to_csv(os.path.join(out, "eoc_cu.csv"), index=False)
    L = pd.concat(lut, ignore_index=True).drop_duplicates()
    L.to_csv(os.path.join(out, "eoc_lut.csv"), index=False)
    U = pd.concat(duz, ignore_index=True)
    U.to_csv(os.path.join(out, "eoc_duzenli.csv.gz"), index=False, compression="gzip")
    print("dosya:", len(files), "| CU kapasite satırı:", len(C), "| LUT noktası:", len(L), "| düzenli satır:", len(U))
    print("bitiş:", datetime.datetime.now().strftime("%H:%M:%S"))


if __name__ == "__main__":
    main()
