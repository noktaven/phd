# Uçtan uca sınama T3: zaman ölçeği ayrıştırması (Kararlar 19. nokta). Yalnız eğitim hücreleri (koşul 1-64); WLTC yalnız betimsel ayrı satır.
# Bileşenler (25 °C, %50 SOC, +1 A şarj darbesi): c1 = R_10ms, c2 = R_100ms - R_10ms, c3 = R_1s - R_100ms, c4 = R_10s - R_1s.
# Ölçüler (eşit kayıp x = 0,10/0,20/0,30; iki CU arasında x'te doğrusal ara değer, direnç modeli çalışması seviyeler kuralı):
#   pay  : (c_k(x) - c_k(0)) / R_1s(0)   -> c1+c2+c3 = R_1s/R_1s0 - 1 (toplanabilir); c4 R_10s'e ekler.
#   kendi: ln(c_k(x) / c_k(0))           -> bileşenin kendi göreli büyümesi.
# σw: koşul içi (kopya) birleşik SD; σb: koşul ortalamalarının SD'si (en az 2 kopyalı koşullar; plan denetimi tanımı).
# Koşullar arası varyansın paylaşımı: Cov_b(pay_k, pay_toplam) / Var_b(pay_toplam), k = 1..3 (toplamı 1).
# Yön: koşul ortalamaları ~ u + chg + h100 + d0 (yalnız çevrim), 0→40 °C ve 0,33→1,67 C etkisi.
# Kullanım: python g6_t3_zaman_olcegi.py <kit_cu_R.csv> <kit_kosul.csv> <cikti>
import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O
import g6_yardimci as Y

QS = (0.10, 0.20, 0.30)
B = 5000
BIL = {"c1_10ms": ("R_10ms", None), "c2_10-100ms": ("R_100ms", "R_10ms"), "c3_100ms-1s": ("R_1s", "R_100ms"),
       "c4_1-10s": ("R_10s", "R_1s")}
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)


def hazirla(cu, ks, egitim):
    M = pd.read_csv(cu)
    K = pd.read_csv(ks)
    M = M[(M.parameter_id <= 64) if egitim else (M.parameter_id >= 65)]
    m = M[M.soc == 50].dropna(subset=["R_10ms", "R_100ms", "R_1s", "R_10s", "cap_Ah"]).sort_values(["hucre", "cu"]).merge(K, on="parameter_id")
    g = m.groupby("hucre")
    m["x"] = 1 - m.cap_Ah / g.cap_Ah.transform("first")
    R0 = g.R_1s.transform("first")
    for ad, (a, b) in BIL.items():
        c = m[a] - (m[b] if b else 0.0)
        m[f"v_{ad}"] = c
        m[f"pay_{ad}"] = (c - c.groupby(m.hucre).transform("first")) / R0
        m[f"kendi_{ad}"] = np.log(c / c.groupby(m.hucre).transform("first"))
    m["pay_R1s_toplam"] = m.R_1s / R0 - 1
    m["kendi_R1s_toplam"] = np.log(m.R_1s / R0)                 # D1/G2'nin z'si
    m["pay_R10s_toplam"] = (m.R_10s - g.R_10s.transform("first")) / R0
    return O.kovaryat(m)


def seviye(m, cols):
    out = []
    for hc, d in m.groupby("hucre"):
        xs = np.maximum.accumulate(d.x.values)
        r = d.iloc[0]
        for q in QS:
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            w = (q - xs[j - 1]) / (xs[j] - xs[j - 1])
            row = dict(hucre=hc, parameter_id=int(r.parameter_id), tur=r.tur, T=r["T"], chg=r.chg, soc_min=r.soc_min,
                       soc_max=r.soc_max, u=r.u, chg_=r.chg_, h100=r.h100, d0=r.d0, q=q)
            for c in cols:
                v = d[c].values
                row[c] = v[j - 1] + w * (v[j] - v[j - 1])
            out.append(row)
    return pd.DataFrame(out)


def sigma(e, col):
    """D1 tanımı: en az 2 kopyalı koşullar; σw birleşik koşul içi SD, σb koşul ortalamalarının SD'si."""
    e = e[e.groupby("parameter_id")[col].transform("size") >= 2]
    if e.parameter_id.nunique() < 3:
        return np.nan, np.nan, 0
    mu = e.groupby("parameter_id")[col].transform("mean")
    sw = np.sqrt(((e[col] - mu) ** 2).sum() / (len(e) - e.parameter_id.nunique()))
    sb = e.groupby("parameter_id")[col].mean().std()
    return float(sw), float(sb), int(e.parameter_id.nunique())


def kosul_ort(e, cols):
    e = e[e.groupby("parameter_id").hucre.transform("size") >= 2]
    return e.groupby("parameter_id").agg({**{c: "mean" for c in cols}, "u": "first", "chg_": "first", "h100": "first", "d0": "first",
                                          "T": "first", "chg": "first", "tur": "first"})


def yon(km, col):
    """Koşul ortalaması ~ 1 + u + chg_ + h100 + d0 (çevrim). 0→40 °C ve 0,33→1,67 C etkileri."""
    X = np.column_stack([np.ones(len(km)), km.u, km.chg_, km.h100, km.d0])
    b = np.linalg.lstsq(X, km[col].values, rcond=None)[0]
    u0, u40 = 1000 * (1 / 298.15 - 1 / 273.15), 1000 * (1 / 298.15 - 1 / 313.15)
    return dict(b_u=b[1], b_chg=b[2], b_h100=b[3], etki_T_0_40=b[1] * (u40 - u0), etki_chg_033_167=b[2] * (1.67 - 0.33))


def main():
    cu, ks, out = sys.argv[1:4]
    print("G6 T3 başlangıç:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    mT = hazirla(cu, ks, True)
    mW = hazirla(cu, ks, False)
    assert mT.parameter_id.max() <= 64 and mW.parameter_id.min() >= 65
    bil = list(BIL)
    cols = [f"pay_{b}" for b in bil] + [f"kendi_{b}" for b in bil] + ["pay_R1s_toplam", "kendi_R1s_toplam", "pay_R10s_toplam"] + \
           [f"v_{b}" for b in bil] + ["R_1s"]
    LT = seviye(mT, cols)
    LW = seviye(mW, cols)
    LT.to_csv(os.path.join(out, "zaman_olcegi_hucre_egitim.csv"), index=False)
    # BOL değerleri (mΩ), çevrim
    ilk = mT[mT.tur == "cevrim"].groupby("hucre").first()
    print("BOL bileşenler (çevrim hücreleri, ortanca mΩ):", {b: round(float(ilk[f"v_{b}"].median()), 3) for b in bil},
          "| R_1s:", round(float(ilk.R_1s.median()), 3), "| R_10s:", round(float(ilk.R_10s.median()), 3))
    rng_seed = 19
    rows = []
    for kume, L in (("cevrim", LT[LT.tur == "cevrim"]), ("egitim_tum", LT), ("WLTC_betimsel", LW)):
        for q in QS:
            e = L[L.q == q]
            km = kosul_ort(e, cols)
            pids = np.array(sorted(km.index))
            idx = Y.boot_idx(len(pids), B, rng_seed)
            ep = {p: e[e.parameter_id == p] for p in pids}
            # bootstrap için koşul blokları
            for c in cols:
                if c in ("R_1s",):
                    continue
                sw, sb, nk = sigma(e, c)
                if not np.isfinite(sw):
                    continue
                # bootstrap: koşul ortalaması ve koşul içi kareler toplamı koşul başına önceden
                g = e[e.groupby("parameter_id")[c].transform("size") >= 2].groupby("parameter_id")[c]
                mu = g.mean().reindex(pids).values
                ss = g.apply(lambda v: ((v - v.mean()) ** 2).sum()).reindex(pids).values
                nn = g.size().reindex(pids).values
                M_ = mu[idx]
                with np.errstate(invalid="ignore", divide="ignore"):
                    swb = np.sqrt(ss[idx].sum(1) / (nn[idx].sum(1) - idx.shape[1]))
                    sbb = M_.std(1, ddof=1)
                    rb = sbb / swb
                row = dict(kume=kume, q=q, olcu=c, n_kosul=nk, n_hucre=int(nn.sum()), ort=float(e[c].mean()),
                           kosul_ort_min=float(np.nanmin(mu)), kosul_ort_max=float(np.nanmax(mu)),
                           sigma_w=sw, sigma_b=sb, oran=sb / sw, oran_GA="%.2f–%.2f" % Y.ga(rb))
                if kume == "cevrim" and len(km) >= 8:
                    yy = yon(km, c)
                    row.update(yy)
                    bs = []
                    for b in range(min(B, 2000)):
                        kk = km.iloc[idx[b]]
                        if kk.chg_.nunique() < 2 or kk.u.nunique() < 2 or kk.h100.nunique() < 2 or kk.d0.nunique() < 2:
                            continue
                        bs.append(yon(kk, c))
                    bs = pd.DataFrame(bs)
                    row["etki_T_0_40_GA"] = "%.3g–%.3g" % Y.ga(bs.etki_T_0_40)
                    row["etki_chg_033_167_GA"] = "%.3g–%.3g" % Y.ga(bs.etki_chg_033_167)
                rows.append(row)
            # koşullar arası varyans paylaşımı (R_1s'nin üç bileşeni) ve ortalama payı
            tot = km["pay_R1s_toplam"].values
            for b_ in bil[:3]:
                v = km[f"pay_{b_}"].values
                cv = np.cov(v, tot, ddof=1)[0, 1] / np.var(tot, ddof=1)
                Vb = km[f"pay_{b_}"].values[idx]
                Tb = tot[idx]
                with np.errstate(invalid="ignore", divide="ignore"):
                    cvb = (((Vb - Vb.mean(1, keepdims=True)) * (Tb - Tb.mean(1, keepdims=True))).sum(1) /
                           ((Tb - Tb.mean(1, keepdims=True)) ** 2).sum(1))
                    ortp = Vb.mean(1) / Tb.mean(1)
                rows.append(dict(kume=kume, q=q, olcu=f"varyans_payi_{b_}", n_kosul=len(km), ort=float(cv),
                                 oran_GA="%.2f–%.2f" % Y.ga(cvb)))
                rows.append(dict(kume=kume, q=q, olcu=f"ortalama_payi_{b_}", n_kosul=len(km), ort=float(v.mean() / tot.mean()),
                                 oran_GA="%.2f–%.2f" % Y.ga(ortp)))
            # c4'ün R_10s artışındaki payı (ek)
            t10 = km["pay_R10s_toplam"].values
            v4 = km["pay_c4_1-10s"].values
            rows.append(dict(kume=kume, q=q, olcu="varyans_payi_c4_R10s_icinde", n_kosul=len(km),
                             ort=float(np.cov(v4, t10, ddof=1)[0, 1] / np.var(t10, ddof=1))))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(out, "zaman_olcegi.csv"), index=False)
    # ------------------------------------------------------------------------------------------------ log
    for kume in ("cevrim", "egitim_tum", "WLTC_betimsel"):
        s = S[S.kume == kume]
        print(f"\n######## {kume} ########")
        a = s[s.olcu.str.startswith("pay_") | s.olcu.str.startswith("kendi_")]
        print(a[["q", "olcu", "n_kosul", "n_hucre", "ort", "kosul_ort_min", "kosul_ort_max", "sigma_w", "sigma_b", "oran", "oran_GA"]
                + ([c for c in ("etki_T_0_40", "etki_T_0_40_GA", "etki_chg_033_167", "etki_chg_033_167_GA") if c in a.columns])].round(4).to_string(index=False))
        b = s[s.olcu.str.startswith("varyans_payi") | s.olcu.str.startswith("ortalama_payi")]
        print(b[["q", "olcu", "n_kosul", "ort", "oran_GA"]].round(3).to_string(index=False))
    print("\nD1 ile tutarlılık (çevrim, kendi_R1s_toplam = ln(R_1s/R0), σb/σw): D1 egitim_R0_sigma.csv 'ilk' 1,22 / 1,84 / 3,59 (q=0,10/0,20/0,30)")
    print(S[(S.kume == "cevrim") & (S.olcu == "kendi_R1s_toplam")][["q", "n_kosul", "sigma_w", "sigma_b", "oran"]].round(4).to_string(index=False))
    print("\nbitiş:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
