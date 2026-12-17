"""D yolu (yedek): LOG_AGE olmadan, kontrol testi kapasitelerinden (kit_cu.csv) ve koşul tanımından (cfg) model_f056
için yapay girdi tabloları kurar; f056_hizli.py ile aynı biçimde (tek npz).

Her hücre, her iki CU arası:
- süre = CU zaman farkı; çevrim yükü = 2 * ΔEFC * Cn (şarj + boşaltım), EFC kit_cu.csv'den.
- temsilî çevrim: şarj SOC_min->SOC_max (şarj akımı), boşaltım SOC_max->SOC_min (boşaltım akımı; WLTC'de
  ölçülen ortalama boşaltım akımı dch_olcum). Gerilim = OCV(SOC) ± I*R (R = 0,03 Ω sabit). Sıcaklık = koşul T.
- kalan süre: dinlenme, gerilim OCV(dinlenme SOC'u); takvimde age_soc, çevrimde/WLTC'de SOC_min (çevrimler ara
  vermeden sürdüğü için bu pay küçük).
- takvim hücrelerinde çevrim yükü CU'lardan gelir: 0–100 %, 1 A (1/3 C) tam çevrim olarak temsil edilir.
Kullanım: python yedek_veri.py <kit_cu.csv> <kit_kosul.csv> <cikti.npz> [<son_zaman_unix>]
"""
import sys

import numpy as np
import pandas as pd

CN = 3.0
T0 = 273.15
TREF = T0 + 25.0
R_IC = 0.03
CHUNK = 3 * 24 * 3600
EXP0 = 1665593100
# OCV(SOC): cfg gerilim sınırlarından (10 % 3,300; 50 % 3,736; 90 % 4,089; 100 % 4,200 V), depolama 26,35 % 3,5558 V
SOC_K = np.array([0, 5, 10, 20, 26.35, 30, 40, 50, 60, 70, 80, 90, 100.0])
OCV_K = np.array([2.90, 3.18, 3.30, 3.47, 3.5558, 3.58, 3.655, 3.736, 3.82, 3.91, 4.00, 4.089, 4.20])


def ocv(s):
    return np.interp(s, SOC_K, OCV_K)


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


def cycle(smin, smax, ichg, idch, ns=50):
    """Bir temsilî çevrim: (V, I, dt) satırları; ichg/idch amper (pozitif)."""
    s = np.linspace(smin, smax, ns + 1)
    sm = 0.5 * (s[1:] + s[:-1])
    ds = (smax - smin) / ns / 100.0 * CN * 3600.0  # As
    rows = []
    if ichg > 0:
        vc = np.minimum(ocv(sm) + ichg * R_IC, 4.2)
        rows += [(v, ichg, ds / ichg) for v in vc]
    if idch > 0:
        vd = np.maximum(ocv(sm[::-1]) - idch * R_IC, 2.5)
        rows += [(v, -idch, ds / idch) for v in vd]
    return np.array(rows)


def main():
    cu = pd.read_csv(sys.argv[1])
    ko = pd.read_csv(sys.argv[2]).set_index("parameter_id")
    out = sys.argv[3]
    tmax = float(sys.argv[4]) if len(sys.argv) > 4 else np.inf
    cu = cu[cu.timestamp_s < tmax].sort_values(["hucre", "cu"])
    acc = {k: [] for k in ["seg_end_chunk", "seg_cap", "seg_t", "seg_efc", "seg_a0", "seg_a1", "seg_b0", "seg_b1",
                           "a_iv", "a_it", "a_dt", "a_idt", "b_iv", "b_it", "b_ic", "b_dt"]}
    cell_pid, cell_pnr, cell_seg0, cell_seg1, a_off, b_off, names = [], [], [], [], [0], [0], []
    gs = 0
    na = nb = 0
    for h, d in cu.groupby("hucre", sort=True):
        pid = int(d.parameter_id.iloc[0])
        k = ko.loc[float(pid)]
        T = float(k["T"]) + T0
        if k.tur == "takvim":
            cyc = cycle(0, 100, 1.0, 1.0)
            s_rest = float(k.age_soc)
        else:
            idch = (float(k.dch_olcum) if k.tur == "WLTC" else float(k.dch)) * CN
            cyc = cycle(float(k.soc_min), float(k.soc_max), float(k.chg) * CN, idch)
            s_rest = float(k.soc_min)
        q_cyc = np.sum(np.abs(cyc[:, 1]) * cyc[:, 2]) / CN / 3600.0 / 2.0  # EFC / temsilî çevrim
        t_cyc = cyc[:, 2].sum()
        ts = d.timestamp_s.to_numpy() - EXP0
        efc = d.efc.to_numpy()
        cap = d.cap_Ah.to_numpy()
        # zaman ızgarası: 0'dan son CU'ya, 3 günlük parçalar; parça sınırları ve CU anları alt parça sonları
        bounds = sorted(set(list(np.arange(0, ts[-1], CHUNK)[1:]) + list(ts)))
        bounds = [b for b in bounds if b > 0]
        prev_t, prev_e = 0.0, 0.0
        names.append(h)
        cell_pid.append(pid)
        cell_pnr.append(int(d.parameter_nr.iloc[0]))
        cell_seg0.append(gs)
        for b in bounds:
            # EFC'yi zamanla doğrusal enterpolle (CU'lar arası)
            e_b = np.interp(b, np.r_[0.0, ts], np.r_[0.0, efc])
            dt_seg = b - prev_t
            n_cyc = max(e_b - prev_e, 0.0) / q_cyc
            t_c = min(n_cyc * t_cyc, dt_seg)
            scale = t_c / t_cyc if t_cyc > 0 else 0.0
            rows_v = list(cyc[:, 0])
            rows_i = list(cyc[:, 1])
            rows_dt = list(cyc[:, 2] * scale)
            rows_v.append(ocv(s_rest))
            rows_i.append(0.0)
            rows_dt.append(dt_seg - t_c)
            rv, ri, rd = np.array(rows_v), np.array(rows_i), np.array(rows_dt)
            acc["a_it"].append(np.full(len(rv), int(round(T * 10))))
            acc["a_iv"].append(np.rint(rv * 1000).astype(np.int64))
            acc["a_dt"].append(rd)
            acc["a_idt"].append(np.abs(ri) / CN * rd)
            m = ri > CN / 500
            acc["b_iv"].append(np.rint(rv[m] * 1000).astype(np.int64))
            acc["b_it"].append(np.full(m.sum(), int(round(T * 10))))
            acc["b_ic"].append(np.rint(ri[m] / CN * 1000).astype(np.int64))
            acc["b_dt"].append(rd[m])
            acc["seg_a0"].append(na)
            acc["seg_a1"].append(na + len(rv))
            acc["seg_b0"].append(nb)
            acc["seg_b1"].append(nb + int(m.sum()))
            na += len(rv)
            nb += int(m.sum())
            is_cu = b in set(ts)
            acc["seg_cap"].append(cap[list(ts).index(b)] if is_cu else np.nan)
            acc["seg_t"].append(b)
            acc["seg_efc"].append(e_b)
            # parça sonu: bir sonraki sınır yeni bir 3 günlük parçaya geçiyorsa
            acc["seg_end_chunk"].append(True)
            prev_t, prev_e = b, e_b
            gs += 1
        # aynı parçadaki CU alt parçaları için durum güncellemesini parça sonuna ertele
        s0 = cell_seg0[-1]
        tt = np.array(acc["seg_t"][s0:gs])
        ch = np.floor((tt - 1e-6) / CHUNK)
        for j in range(len(tt) - 1):
            acc["seg_end_chunk"][s0 + j] = bool(ch[j + 1] != ch[j])
        cell_seg1.append(gs)
        a_off.append(na)
        b_off.append(nb)
    res = {}
    for kk, vv in acc.items():
        if kk.startswith("seg_"):
            res[kk] = np.array(vv)
        else:
            res[kk] = np.concatenate(vv) if len(vv) else np.zeros(0)
    for kk in ["seg_a0", "seg_a1", "seg_b0", "seg_b1"]:
        res[kk] = res[kk].astype(np.int64)
    res["seg_end_chunk"] = res["seg_end_chunk"].astype(np.bool_)
    res.update(cell_pid=np.array(cell_pid), cell_pnr=np.array(cell_pnr),
               cell_seg0=np.array(cell_seg0, dtype=np.int64), cell_seg1=np.array(cell_seg1, dtype=np.int64),
               cell_a_off=np.array(a_off, dtype=np.int64), cell_b_off=np.array(b_off, dtype=np.int64),
               cell_res=np.zeros(len(cell_pid), dtype=np.int64), cell_n=np.zeros(len(cell_pid), dtype=np.int64),
               cell_name=np.array(names))
    np.savez(out, **res)
    print(len(cell_pid), "hücre", gs, "alt parça", na, "A", nb, "B")


if __name__ == "__main__":
    main()
