"""Doğrulama: özgün model_f056_get_delta_age çekirdeğinin (optimize_models_manual.py, satır 15534–15730)
pandas ile birebir aktarımı; tek hücrede hızlı sürümle karşılaştırılır.
Kullanım: python ref_f056.py <log_age_30s_csv> <hucre_npz>
"""
import math
import sys

import numpy as np
import pandas as pd
import pyarrow.csv as pacsv

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
import f056_hizli as fh  # noqa: E402

CHUNK_DURATION = 3 * 24 * 60 * 60
T0 = 273.15


def v4(v):
    return pd.Series(fh.v_anode(v.to_numpy(np.float64)), index=v.index)


def ref(log_df, var):
    s0, s1, s2, s3, w0, w1, w2, w3, p0, p1, p2, p3, p4, p5, p6, c0, c1, c2, c3 = var
    Vm, Ci = 3.73, 3.09
    df_length = log_df.shape[0]
    t_func = log_df["timestamp_s"].diff().fillna(0)
    CHUNK_SIZE = int(CHUNK_DURATION / 30)
    V_ref, T_ref = Vm, T0 + 25.0
    t_storage = 18 + T0
    v_storage = 3.5558
    steps = int(math.floor((1665593100 - 1606392000) / CHUNK_DURATION))
    sp = s0 * np.exp(s1 * (1.0 / t_storage - 1.0 / T_ref)) * np.exp(s2 * (v_storage - V_ref))
    qs = 0
    for _ in range(steps):
        d = sp - s3 * qs
        if d < 0:
            continue
        qs = qs + d * CHUNK_DURATION
    c_ths = 3.0 / 500.0
    cond_chg = log_df["i_raw_A"] > c_ths
    c_rate_rel = log_df["i_raw_A"].astype(np.float64) / 3.0
    chg = pd.Series(0.0, index=range(df_length))
    chg.loc[cond_chg] = c_rate_rel
    T = log_df["t_cell_degC"].astype(np.float64) + T0
    V = log_df["v_raw_V"].astype(np.float64)
    sei_pot = s0 * np.exp(s1 * (1.0 / T - 1.0 / T_ref)) * np.exp(s2 * (V - V_ref))
    cyc_pot = w0 * (V - V_ref).abs()
    cor_pot = c0 * np.exp(c1 * (1.0 / T - 1.0 / T_ref)) * (c2 - V)
    cor_pot[cor_pot < 0] = 0
    qsei, qcyc, qcor, qpl, qtot = qs, 0, 0, 0, 0
    dq = pd.Series(0.0, index=range(df_length))
    dT = p2 - T
    dT[dT < 0] = 0
    p0t = p0 + (p1 * dT) ** p3
    p5t = p5 * t_func
    va = v4(V)
    i0 = 0
    while i0 < df_length - 1:
        i1 = min(i0 + CHUNK_SIZE, df_length)
        cr = c_rate_rel.iloc[i0:i1] / (1 - qtot)
        ch = chg.iloc[i0:i1] / (1 - qtot)
        da = sei_pot.iloc[i0:i1] - s3 * qsei
        da[da < 0] = 0
        db = cyc_pot.iloc[i0:i1] * np.exp(w1 * max(qtot - w2, 0)) - w3 * qcyc
        db[db < 0] = 0
        dc = cor_pot.iloc[i0:i1] - c3 * qcor
        dc[dc < 0] = 0
        vp = va.iloc[i0:i1] - p0t.iloc[i0:i1] * np.exp(p4 * qtot) * ch
        vp[vp > 0] = 0
        qa = da * t_func.iloc[i0:i1]
        qb = db * t_func.iloc[i0:i1] * cr.abs()
        qc = dc * t_func.iloc[i0:i1] * cr.abs()
        qd = vp.abs() * p5t.iloc[i0:i1] * ch.abs() ** p6
        qsei = min(qsei + qa.sum(), 1.0)
        qcyc = min(qcyc + qb.sum(), 1.0)
        qcor = min(qcor + qc.sum(), 1.0)
        qpl = min(qpl + qd.sum(), 1.0)
        qtot = min(qsei + qcyc + qcor + qpl, 1.0)
        dq.iloc[i0:i1] = (qa + qb + qc + qd).to_numpy()
        i0 = i0 + CHUNK_SIZE
    dq.loc[0] = dq[0] + qs
    cap = Ci - (dq * 3.0).cumsum()
    cap[cap < 0] = 0
    return cap


if __name__ == "__main__":
    t = pacsv.read_csv(sys.argv[1], parse_options=pacsv.ParseOptions(delimiter=";")).to_pandas()
    cap = ref(t, fh.TEZ)
    m = ~t["cap_aged_est_Ah"].isna()
    print("özgün aktarım, CU anlarında:", np.round(cap[m].to_numpy(), 5))
    import os
    import tempfile
    d = tempfile.mkdtemp()
    import shutil
    shutil.copy(sys.argv[2], os.path.join(d, "x.npz"))
    import subprocess
    subprocess.run([sys.executable, "-E", os.path.join(os.path.dirname(fh.__file__), "birlestir.py"), d,
                    os.path.join(d, "all.npz")], check=True)
    v = fh.Veri(os.path.join(d, "all.npz"))
    c = v.kapasite(fh.TEZ)
    mm = ~np.isnan(v.seg_cap)
    print("hızlı sürüm, CU anlarında:  ", np.round(c[mm], 5))
    print("ölçülen:                    ", np.round(v.seg_cap[mm], 5))
    print("en büyük fark (Ah):", np.max(np.abs(c[mm] - cap[m].to_numpy())))
