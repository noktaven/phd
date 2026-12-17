# Direnç modeli çalışması eğitim ek sınamaları (SINIF d = sonradan; YALNIZ koşul 1-64, WLTC okunmaz).
# 8. ANA_B2 ve tek eğri: LOCO, LOTO (sıcaklık dışarıda), LOChO (şarj akımı dışarıda; takvim hep eğitimde)
# 9. Terim terim: tek eğri + tek terim; ANA_B2 - tek terim
# 10. Zaman/EFC terimi (ln gün, EFC/1000) ve VIF
# Kullanım: python egitim_ek.py <kit_cu_R.csv> <kit_kosul.csv> <cikti>
import os
import sys
import datetime
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
import ortak as O

F0 = [2.0, np.log(0.07), 0.0]


def tah(th, x, X):
    f = O.f_deger("fED", th[:3], x)
    return f * np.exp(X @ th[3:]) if X.shape[1] else f


def uydur(x, X, z):
    best = None
    for f0 in (F0, [2.2, -2.7, 0.03]):
        th0 = np.r_[f0, np.zeros(X.shape[1])]
        r = least_squares(lambda th: tah(th, x, X) - z, th0, method="trf", x_scale="jac", max_nfev=4000)
        if best is None or r.cost < best.cost:
            best = r
    return best.x


def tasarim(d, cols):
    return np.column_stack([d[c].values for c in cols]) if cols else np.zeros((len(d), 0))


def cv(args):
    ad, cols, P, anahtar = args
    zt = np.full(len(P), np.nan)
    gr = P[anahtar].values
    for v in np.unique(gr[~pd.isna(gr)]):
        te = gr == v
        tr = ~te
        th = uydur(P.x.values[tr], tasarim(P[tr], cols), P.z.values[tr])
        zt[te] = tah(th, P.x.values[te], tasarim(P[te], cols))
    e = P.z.values - zt
    row = dict(model=ad, terimler="+".join(cols) if cols else "(yok)", cv=anahtar, npar=3 + len(cols))
    for lo, hi, dl in O.DILIM:
        i = (P.x.values > lo) & (P.x.values <= hi) & np.isfinite(e)
        row[dl] = O.rmse_pct(e[i]); row[f"n_{dl}"] = int(i.sum())
    row["puan"] = float(np.nanmean([row[d[2]] for d in O.DILIM]))
    ic = (P.tur.values == "cevrim") & np.isfinite(e)
    row["cevrim_x>20"] = O.rmse_pct(e[ic & (P.x.values > 0.2)])
    return row, zt


def main():
    cu, ks, out = sys.argv[1:4]
    t0 = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    m = O.yukle(cu, ks, egitim=True)
    assert m.parameter_id.max() <= 64
    P = O.uydurma_noktalari(m)
    P["lngun"] = np.log(P.gun.values)
    P["efck"] = P.efc.values / 1000.0
    P["T_grup"] = P["T"]
    P["chg_grup"] = np.where(P.tur == "cevrim", P.chg, np.nan)   # takvim hiçbir katta dışarıda değil
    ANA = ["u", "chg_", "h100", "d0"]
    modeller = {
        "TEK": [], "TEK+chg": ["chg_"], "TEK+T": ["u"], "TEK+SOC100": ["h100"],
        "ANA_B2": ANA, "ANA-chg": ["u", "h100", "d0"], "ANA-T": ["chg_", "h100", "d0"], "ANA-SOC100": ["u", "chg_", "d0"], "ANA-d0": ["u", "chg_", "h100"],
        "ANA+lngun": ANA + ["lngun"], "ANA+EFC": ANA + ["efck"], "TEK+lngun": ["lngun"], "TEK+EFC": ["efck"],
    }
    isler = []
    for ad, cols in modeller.items():
        for an in ("parameter_id", "T_grup", "chg_grup"):
            isler.append((ad, cols, P, an))
    with ProcessPoolExecutor(max_workers=14) as ex:
        res = list(ex.map(cv, isler))
    R = pd.DataFrame([r[0] for r in res])
    R["cv"] = R.cv.map({"parameter_id": "LOCO", "T_grup": "LOTO", "chg_grup": "LOChO"})
    R.to_csv(os.path.join(out, "egitim_ek_cv.csv"), index=False)
    # tam uydurma katsayıları (zaman terimleri için)
    kat = []
    for ad in ("ANA_B2", "ANA+lngun", "ANA+EFC"):
        cols = modeller[ad]
        th = uydur(P.x.values, tasarim(P, cols), P.z.values)
        kat.append(dict(model=ad, **{f"f_{i}": th[i] for i in range(3)}, **{f"beta_{c}": v for c, v in zip(cols, th[3:])}))
    Kt = pd.DataFrame(kat); Kt.to_csv(os.path.join(out, "egitim_zaman_katsayi.csv"), index=False)
    # VIF (nokta düzeyi, eğitim)
    V = P[["u", "chg_", "h100", "d0", "lngun", "efck"]].copy()
    vif = {}
    for c in V.columns:
        y = V[c].values; Xo = np.column_stack([np.ones(len(V))] + [V[k].values for k in V.columns if k != c])
        b = np.linalg.lstsq(Xo, y, rcond=None)[0]; r2 = 1 - ((y - Xo @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        vif[c] = 1 / (1 - r2)
    vif2 = {}
    for zc in ("lngun", "efck"):
        cols = ["u", "chg_", "h100", "d0", zc]
        y = V[zc].values; Xo = np.column_stack([np.ones(len(V))] + [V[k].values for k in cols if k != zc])
        b = np.linalg.lstsq(Xo, y, rcond=None)[0]; r2 = 1 - ((y - Xo @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        vif2[zc] = dict(VIF=1 / (1 - r2), R2=r2)
    kor = V.corr().round(3)
    kor.to_csv(os.path.join(out, "egitim_zaman_korelasyon.csv"))
    pd.DataFrame([dict(degisken=k, VIF_hepsi_birlikte=v) for k, v in vif.items()]).to_csv(os.path.join(out, "egitim_vif.csv"), index=False)
    pd.set_option("display.width", 250)
    with open(os.path.join(out, "egitim_ek.log"), "w", encoding="utf-8") as fh:
        def p(*a):
            s = " ".join(str(x) for x in a); print(s); fh.write(s + "\n")
        p("egitim_ek:", t0, "| eğitim noktası", len(P), "| WLTC yok")
        cols = ["model", "terimler", "npar", "<=%10", "%10-20", "%20-30", ">%30", "puan", "cevrim_x>20"]
        for c in ("LOCO", "LOTO", "LOChO"):
            p(f"\n== {c} (dışarıda kalan noktalar; RMSE, R'nin %'si) ==")
            p(R[R.cv == c][cols].round(2).to_string(index=False))
        p("\n== tam uydurma katsayıları ==\n", Kt.round(4).to_string(index=False))
        p("\n== VIF (u, chg, h100, d0, ln gün, EFC birlikte) ==", {k: round(v, 2) for k, v in vif.items()})
        p("== ANA terimleri + tek zaman terimi: zaman teriminin VIF'i ==", {k: {a: round(b, 3) for a, b in v.items()} for k, v in vif2.items()})
        p("== korelasyon ==\n", kor.to_string())
        p("bitti:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
