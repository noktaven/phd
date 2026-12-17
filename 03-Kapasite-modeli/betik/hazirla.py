"""LOG_AGE csv dosyalarını model_f056 için sıkıştırır (hücre başına bir npz).

Kullanım: python hazirla.py <cikti_klasoru> <log_age_csv> [<log_age_csv> ...]
- 2 s çözünürlüklü (WLTC) dosyalar, generate_log_age.py'deki gibi 30 s ortalamaya indirilir (resample('30s').mean()).
- dt = zaman farkı (ilk satır 0). Parça = 8640 satır (3 gün / 30 s), özgün koddaki CHUNK_SIZE.
- Ölçülen kapasite (cap_aged_est_Ah) olan satırlar parçayı alt parçalara böler (CU anında kestirim için).
- Her alt parçada: (V 1 mV, T 0,1 K) kutularında dt ve |I|/Cn*dt toplamı; şarjda (I > Cn/500) ayrıca
  (V 1 mV, T 0,1 K, I/Cn 0,001) kutularında dt toplamı.
"""
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import pyarrow.csv as pacsv

CN = 3.0
T0 = 273.15
TREF = T0 + 25.0
CHUNK_DURATION = 3 * 24 * 60 * 60
RE = re.compile(r"cell_log_age_(\d+)s_P(\d+)_(\d+)_S(\d+)_C(\d+)\.csv")
COLS = ["timestamp_s", "v_raw_V", "i_raw_A", "t_cell_degC", "EFC", "cap_aged_est_Ah"]


def v_anode(v):
    out = np.empty_like(v)
    a1 = v > 4.095
    a2 = (v > 3.83) & (v <= 4.095)
    a3 = (v > 3.65) & (v <= 3.83)
    a4 = (v > 3.5) & (v <= 3.65)
    a5 = v <= 3.5
    out[a1] = 2.5 - 0.59047619 * v[a1]
    out[a2] = 0.082
    out[a3] = 0.890555556 - 0.211111111 * v[a3]
    out[a4] = 0.12
    out[a5] = 2.15 - 0.58 * v[a5]
    return out


def read(path):
    ro = pacsv.ReadOptions(block_size=1 << 26)
    po = pacsv.ParseOptions(delimiter=";")
    co = pacsv.ConvertOptions(include_columns=COLS)
    t = pacsv.read_csv(path, read_options=ro, parse_options=po, convert_options=co)
    return t.to_pandas()


def isle(args):
    path, outdir = args
    name = os.path.basename(path)
    m = RE.fullmatch(name)
    res, pid, pnr, sl, ce = map(int, m.groups())
    out = os.path.join(outdir, f"P{pid:03d}-{pnr}.npz")
    if os.path.exists(out):
        return out, "var"
    df = read(path)
    n_raw = len(df)
    ham2 = os.environ.get("HAM2", "0") == "1"  # 1: 2 s veriyi ortalamadan kullan (duyarlılık)
    res_use = res if ham2 else 30
    if res != 30 and not ham2:
        # generate_log_age.py: resample(30 s).mean(); kapasite: kutudaki ölçüm
        ts = pd.to_datetime(df["timestamp_s"] + 1665593100, unit="s")
        g = df.set_index(ts)
        cap = g["cap_aged_est_Ah"].resample("30s").max()
        g = g.drop(columns=["cap_aged_est_Ah"]).resample("30s").mean()
        g[["v_raw_V", "i_raw_A", "t_cell_degC", "EFC"]] = g[["v_raw_V", "i_raw_A", "t_cell_degC", "EFC"]].interpolate("linear")
        g["cap_aged_est_Ah"] = cap
        g["timestamp_s"] = ((g.index - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")).astype(np.float64) - 1665593100
        df = g.reset_index(drop=True)
    t = df["timestamp_s"].to_numpy(np.float64)
    dt = np.diff(t, prepend=t[0])
    dt[0] = 0.0
    v = df["v_raw_V"].to_numpy(np.float64)
    i = df["i_raw_A"].to_numpy(np.float64)
    T = df["t_cell_degC"].to_numpy(np.float64) + T0
    efc = df["EFC"].to_numpy(np.float64)
    cap = df["cap_aged_est_Ah"].to_numpy(np.float64)
    n = len(t)
    ok = ~(np.isnan(v) | np.isnan(i) | np.isnan(T))
    # parça ve alt parça kimlikleri
    chunk = np.arange(n) // int(CHUNK_DURATION / res_use)
    cu_rows = np.flatnonzero(~np.isnan(cap))
    # alt parça: CU satırı dahil biter -> satır r'nin alt parça sırası = (r'den önceki, r hariç, CU sayısı)
    cu_before = np.searchsorted(cu_rows, np.arange(n), "left").astype(np.int64)  # r'den küçük CU satırı sayısı
    seg_key = chunk * 1000 + cu_before  # parça içinde artan
    useg, seg_id = np.unique(seg_key, return_inverse=True)
    nseg = len(useg)
    seg_chunk = useg // 1000
    seg_end_chunk = np.ones(nseg, dtype=np.bool_)
    seg_end_chunk[:-1] = seg_chunk[1:] != seg_chunk[:-1]
    # her alt parçanın son satırı
    last_row = np.zeros(nseg, dtype=np.int64)
    last_row[seg_id] = np.arange(n)  # en büyük indeks kalır (artan sırada yazıldığı için)
    seg_cap = cap[last_row]
    seg_t = t[last_row]
    seg_efc = efc[last_row]
    # A tablosu
    VB = float(os.environ.get("VB", "1"))  # mV
    TB = float(os.environ.get("TB", "1"))  # 0,1 K birimi
    IB = float(os.environ.get("IB", "1"))  # 0,001 C birimi
    vb = np.clip((np.rint(v * 1000.0 / VB) * VB).astype(np.int64), 0, 4599)
    tb = np.clip((np.rint(T * 10.0 / TB) * TB).astype(np.int64), 10, 3599)
    idt = np.abs(i) / CN * dt
    sel = ok
    keyA = (seg_id[sel].astype(np.int64) << 32) | (vb[sel] << 14) | tb[sel]
    uA, invA = np.unique(keyA, return_inverse=True)
    a_dt = np.bincount(invA, weights=dt[sel])
    a_idt = np.bincount(invA, weights=idt[sel])
    a_seg = (uA >> 32).astype(np.int64)
    a_iv = ((uA >> 14) & ((1 << 18) - 1)).astype(np.int32)
    a_it = (uA & ((1 << 14) - 1)).astype(np.int32)
    # B tablosu (şarj)
    selb = ok & (i > CN / 500.0)
    cb = np.clip((np.rint(i[selb] / CN * 1000.0 / IB) * IB).astype(np.int64), 0, 3999)
    keyB = (seg_id[selb].astype(np.int64) << 44) | (vb[selb] << 26) | (tb[selb] << 12) | cb
    uB, invB = np.unique(keyB, return_inverse=True)
    b_dt = np.bincount(invB, weights=dt[selb])
    b_seg = (uB >> 44).astype(np.int64)
    b_iv = ((uB >> 26) & ((1 << 18) - 1)).astype(np.int32)
    b_it = ((uB >> 12) & ((1 << 14) - 1)).astype(np.int32)
    b_ic = (uB & ((1 << 12) - 1)).astype(np.int32)
    a0 = np.searchsorted(a_seg, np.arange(nseg), "left")
    a1 = np.searchsorted(a_seg, np.arange(nseg), "right")
    b0 = np.searchsorted(b_seg, np.arange(nseg), "left")
    b1 = np.searchsorted(b_seg, np.arange(nseg), "right")
    np.savez(out, pid=pid, pnr=pnr, res=res_use, n_raw=n_raw, n=n, n_nan=int((~ok).sum()), dt_max=dt.max(),
             seg_end_chunk=seg_end_chunk, seg_cap=seg_cap, seg_t=seg_t, seg_efc=seg_efc,
             seg_a0=a0, seg_a1=a1, seg_b0=b0, seg_b1=b1,
             a_iv=a_iv, a_it=a_it, a_dt=a_dt, a_idt=a_idt,
             b_iv=b_iv, b_it=b_it, b_ic=b_ic, b_dt=b_dt,
             tot_dt=dt[ok].sum(), tot_idt=idt[ok].sum())
    return out, f"n={n} seg={nseg} A={len(a_dt)} B={len(b_dt)} cu={len(cu_rows)}"


if __name__ == "__main__":
    outdir = sys.argv[1]
    files = sys.argv[2:]
    if len(files) == 1 and os.path.isdir(files[0]):
        d = files[0]
        files = sorted(os.path.join(d, f) for f in os.listdir(d) if RE.fullmatch(f))
    os.makedirs(outdir, exist_ok=True)
    nw = int(os.environ.get("NW", "12"))
    with ProcessPoolExecutor(nw) as ex:
        for out, msg in ex.map(isle, [(f, outdir) for f in files]):
            print(os.path.basename(out), msg, flush=True)
