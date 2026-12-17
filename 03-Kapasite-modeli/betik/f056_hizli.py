"""Luh 2024 tez modeli model_f056'nın (bat-age-model-optimization/optimize_models_manual.py) hızlı yeniden yazımı.

Özgün kodla aynı adımlar (model_f056_get_delta_age, satır 15534-15730):
- 3 günlük parçalar (satır sayısıyla: CHUNK_DURATION / dt satır); parça içinde kayıp durumu donuk, parça sonunda güncellenir.
- SEI: max(s0*exp(s1*(1/T-1/Tref))*exp(s2*(V-Vm)) - s3*q_sei, 0) * dt
- çevrim I: max(w0*|V-Vm|*exp(w1*max(q_tot-w2,0)) - w3*q_cyc, 0) * dt * |I/Cn|/(1-q_tot)
- çevrim II (korozyon): max(max(c0*exp(c1*(1/T-1/Tref))*(c2-V),0) - c3*q_cor, 0) * dt * |I/Cn|/(1-q_tot)
- kaplama: v = Va(V) - (p0+(p1*max(p2-T,0))^p3)*exp(p4*q_tot)*Ichg/(1-q_tot); v<0 ise |v|*p5*dt*(Ichg/(1-q_tot))^p6
- üretimden deneye kadar depolama (18 °C, 3,5558 V) yalnız SEI, 3 günlük adımlarla.
- kapasite = Ci - cumsum(dq) (Ci = 3,09 Ah, use_cap_nom = 1), alt sınır 0.
Özgün koddaki bir ayrıntı korunur: |I| (çevrim I/II) için akım eşiği uygulanmaz; kaplamada yalnız I > Cn/500.

Veri: hücre başına sıkıştırılmış tablolar; satırlar tamsayı kutu indisleri taşır:
  a_iv: V (mV), a_it: T (0,1 K), a_dt: Σdt, a_idt: Σ|I|/Cn·dt; b_iv, b_it, b_ic: Ichg/Cn (0,001), b_dt: Σdt.
Her çağrıda V, T, I ızgaraları üzerinde arama tabloları kurulur; satır başına yalnız çarpma/toplama kalır.
"""
import numpy as np
from numba import njit, prange

CN = 3.0
T0 = 273.15
TREF = T0 + 25.0
CHUNK_DURATION = 3 * 24 * 60 * 60
CELL_PRODUCTION_TIMESTAMP = 1606392000
EXPERIMENT_START_TIMESTAMP = 1665593100
T_STORAGE = 18.0 + T0
V_STORAGE = 3.5558
PNAMES = ["s0", "s1", "s2", "s3", "w0", "w1", "w2", "w3", "p0", "p1", "p2", "p3", "p4", "p5", "p6",
          "c0", "c1", "c2", "c3"]
TEZ = np.array([1.49e-9, -2375, 1.2, 1.78e-8, 2.67e-7, 2.25, 0.14, 9.5e-7, 0.07, 0.029, 314.65, 3.5, 0.33,
                5.3e-8, 2.15, 3.60e-5, 1050, 3.2, 2.47e-4])
VM = 3.73
CI = 3.09
NV, NT, NI = 4600, 3600, 4000  # ızgara boyları (mV, 0,1 K, 0,001 C)


def v_anode(v):
    v = np.asarray(v, dtype=np.float64)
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


VG = np.arange(NV) / 1000.0
TG = np.maximum(np.arange(NT) / 10.0, 1.0)
IG = np.arange(NI) / 1000.0
VA_G = v_anode(VG)
X1_G = 1.0 / TG - 1.0 / TREF


def tablolar(par):
    s0, s1, s2, s3, w0, w1, w2, w3, p0, p1, p2, p3, p4, p5, p6, c0, c1, c2, c3 = par
    with np.errstate(over="ignore", invalid="ignore"):
        sei_v = np.exp(s2 * (VG - VM))
        sei_t = s0 * np.exp(s1 * X1_G)
        cyc_v = w0 * np.abs(VG - VM)
        cor_t = c0 * np.exp(c1 * X1_G)
        cor_v = c2 - VG
        dT = np.maximum(p2 - TG, 0.0)
        p0t = p0 + (p1 * dT) ** p3
        ch6 = IG ** p6
    return sei_v, sei_t, cyc_v, cor_t, cor_v, p0t, ch6


@njit(cache=True)
def _cell(s3, w1, w2, w3, c3, p4, p5, p6, sei_v, sei_t, cyc_v, cor_t, cor_v, p0t, ch6,
          seg_end_chunk, seg_a0, seg_a1, seg_b0, seg_b1,
          a_iv, a_it, a_dt, a_idt, va_g, b_iv, b_it, b_ic, b_dt, q_storage, cum_out, g0):
    nseg = seg_end_chunk.shape[0]
    q_sei = q_storage
    q_cyc = 0.0
    q_cor = 0.0
    q_pl = 0.0
    q_tot = 0.0
    cum = q_storage
    da = 0.0
    db = 0.0
    dc = 0.0
    dd = 0.0
    for s in range(nseg):
        inv = 1.0 / max(1.0 - q_tot, 1e-9)  # özgünde q_tot=1 -> sonsuz; kapasite zaten 0
        ecyc = np.exp(w1 * max(q_tot - w2, 0.0))
        thr_a = s3 * q_sei
        thr_b = w3 * q_cyc
        thr_c = c3 * q_cor
        sa = 0.0
        sb = 0.0
        sc = 0.0
        for k in range(seg_a0[s], seg_a1[s]):
            iv = a_iv[k]
            it = a_it[k]
            ta = sei_t[it] * sei_v[iv] - thr_a
            if ta > 0.0:
                sa += ta * a_dt[k]
            tb = cyc_v[iv] * ecyc - thr_b
            if tb > 0.0:
                sb += tb * a_idt[k]
            cp = cor_t[it] * cor_v[iv]
            if cp < 0.0:
                cp = 0.0
            tc = cp - thr_c
            if tc > 0.0:
                sc += tc * a_idt[k]
        sb *= inv
        sc *= inv
        sd = 0.0
        if seg_b1[s] > seg_b0[s]:
            e4 = np.exp(p4 * q_tot) * inv
            inv6 = inv ** p6
            for k in range(seg_b0[s], seg_b1[s]):
                ic = b_ic[k]
                vp = va_g[b_iv[k]] - p0t[b_it[k]] * e4 * (ic * 0.001)
                if vp < 0.0:
                    sd += -vp * b_dt[k] * ch6[ic]
            sd *= p5 * inv6
        da += sa
        db += sb
        dc += sc
        dd += sd
        cum += sa + sb + sc + sd
        cum_out[g0 + s] = cum
        if seg_end_chunk[s]:
            q_sei = min(q_sei + da, 1.0)
            q_cyc = min(q_cyc + db, 1.0)
            q_cor = min(q_cor + dc, 1.0)
            q_pl = min(q_pl + dd, 1.0)
            q_tot = min(q_sei + q_cyc + q_cor + q_pl, 1.0)
            da = 0.0
            db = 0.0
            dc = 0.0
            dd = 0.0


@njit(cache=True, parallel=True)
def _all(s3, w1, w2, w3, c3, p4, p5, p6, sei_v, sei_t, cyc_v, cor_t, cor_v, p0t, ch6,
         cells_idx, cell_seg0, cell_seg1,
         seg_end_chunk, seg_a0, seg_a1, seg_b0, seg_b1,
         a_iv, a_it, a_dt, a_idt, va_g, b_iv, b_it, b_ic, b_dt, q_storage, out):
    for j in prange(cells_idx.shape[0]):
        c = cells_idx[j]
        g0 = cell_seg0[c]
        g1 = cell_seg1[c]
        _cell(s3, w1, w2, w3, c3, p4, p5, p6, sei_v, sei_t, cyc_v, cor_t, cor_v, p0t, ch6,
              seg_end_chunk[g0:g1], seg_a0[g0:g1], seg_a1[g0:g1], seg_b0[g0:g1], seg_b1[g0:g1],
              a_iv, a_it, a_dt, a_idt, va_g, b_iv, b_it, b_ic, b_dt, q_storage, out, g0)


def q_depolama(par):
    s0, s1, s2, s3 = par[0], par[1], par[2], par[3]
    n = int(np.floor((EXPERIMENT_START_TIMESTAMP - CELL_PRODUCTION_TIMESTAMP) / CHUNK_DURATION))
    sp = s0 * np.exp(s1 * (1.0 / T_STORAGE - 1.0 / TREF)) * np.exp(s2 * (V_STORAGE - VM))
    q = 0.0
    for _ in range(n):
        d = sp - s3 * q
        if d < 0.0:
            continue
        q = q + d * CHUNK_DURATION
    return q


class Veri:
    """Bütün hücrelerin sıkıştırılmış tabloları (tek npz)."""

    def __init__(self, path):
        import os
        if os.path.isdir(path):  # .npy klasörü: bellek eşlemeli (paralel süreçler aynı sayfaları paylaşır)
            for f in os.listdir(path):
                if f.endswith(".npy"):
                    a = np.load(os.path.join(path, f), mmap_mode="r", allow_pickle=False)
                    setattr(self, f[:-4], np.ndarray(a.shape, a.dtype, buffer=a) if a.ndim else a)
        else:
            z = np.load(path, allow_pickle=False)
            for k in z.files:
                setattr(self, k, z[k])
        for k in ["a_iv", "a_it", "b_iv", "b_it", "b_ic"]:
            if getattr(self, k).dtype != np.int32:
                setattr(self, k, getattr(self, k).astype(np.int32))
        self.out = np.zeros(self.seg_end_chunk.shape[0])

    def kapasite(self, par, cells_idx=None):
        par = np.asarray(par, dtype=np.float64)
        if cells_idx is None:
            cells_idx = np.arange(self.cell_pid.shape[0])
        sei_v, sei_t, cyc_v, cor_t, cor_v, p0t, ch6 = tablolar(par)
        s0, s1, s2, s3, w0, w1, w2, w3, p0, p1, p2, p3, p4, p5, p6, c0, c1, c2, c3 = par
        self.out[:] = np.nan
        _all(s3, w1, w2, w3, c3, p4, p5, p6, sei_v, sei_t, cyc_v, cor_t, cor_v, p0t, ch6,
             np.asarray(cells_idx, dtype=np.int64), self.cell_seg0, self.cell_seg1,
             self.seg_end_chunk, self.seg_a0, self.seg_a1, self.seg_b0, self.seg_b1,
             self.a_iv, self.a_it, self.a_dt, self.a_idt, VA_G, self.b_iv, self.b_it, self.b_ic, self.b_dt,
             q_depolama(par), self.out)
        cap = CI - self.out * CN
        return np.maximum(cap, 0.0)


def rmse_tablosu(veri, cap_mdl, pids, cells_idx=None, esik=0.7 * CN):
    """Tezin tanımı (7.11–7.13): hücre RMSE% -> koşul RMSE% (kopyaların karesel ortalaması) -> toplam.
    Döndürür: dict pid -> (rmse_all, rmse_70), toplam (all, 70)."""
    if cells_idx is None:
        cells_idx = np.arange(veri.cell_pid.shape[0])
    per_pid = {}
    for c in cells_idx:
        g0, g1 = veri.cell_seg0[c], veri.cell_seg1[c]
        meas = veri.seg_cap[g0:g1]
        m = ~np.isnan(meas)
        if m.sum() == 0:
            continue
        d = (meas[m] - cap_mdl[g0:g1][m]) / CN
        mse_all = np.mean(d ** 2)
        f = meas[m] >= esik
        mse_70 = np.mean(d[f] ** 2) if f.sum() > 0 else np.nan
        per_pid.setdefault(int(veri.cell_pid[c]), []).append((mse_all, mse_70))
    out = {}
    for p in sorted(per_pid):
        if p not in pids:
            continue
        a = np.array(per_pid[p])
        out[p] = (np.sqrt(np.mean(a[:, 0])), np.sqrt(np.nanmean(a[:, 1])))
    arr = np.array([out[p] for p in out])
    tot = (np.sqrt(np.mean(arr[:, 0] ** 2)), np.sqrt(np.mean(arr[:, 1] ** 2)))
    return out, tot
