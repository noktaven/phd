# Uçtan uca sınama yardımcıları: veri, dondurulmuş model kestirimi, eşik kesişmesi, koşul bootstrap'ı.
# Model işlevleri direnç modeli çalışmasının ortak.py'sinden (betik\ortak.py, değiştirilmeden kopyalandı) gelir.
# WLTC hücreleri (koşul 65-76) hiçbir uydurmaya girmez: uydurma yapan her işlev assert ile eğitim kümesini denetler.
import os
import sys
import json
import hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T_KATSAYI = 0.0196          # Veri kalitesi denetimi: d lnR / dT = -0,0196 1/K (WLTC dışından); ln R25 = ln R + 0,0196·(T - 25)
CU27 = 27                    # Veri kalitesi denetiminin küresel CU numarası 27 = tezde CU 28 (ortanca 22,7 °C)
MODELLER = ["ANA_B2", "D2f_iki_yol", "B3_uc", "TEK_EGRI_fED", "US_YASASI", "LUH_FORMUL"]
JSON_MODELLER = ["ANA_B2", "D2f_iki_yol", "B3_uc", "TEK_EGRI_fED"]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def model_kur(rec):
    return O.Model(rec["model"], rec["aile"], f=rec["f"], g=rec["g"], k=rec["k"], opt=rec["opt"])


def us_yasasi(P):
    """Direnç modeli dondur.py'deki us_yasasi işlevinin birebir kopyası: R/R0 - 1 = a·x^b."""
    best = None
    y = np.exp(P.z.values) - 1
    for b in np.arange(0.5, 3.0001, 0.005):
        xb = P.x.values ** b
        a = (xb * y).sum() / (xb ** 2).sum()
        sse = ((y - a * xb) ** 2).sum()
        if best is None or sse < best[0]:
            best = (sse, a, b)
    return float(best[1]), float(best[2])


def tahmin_z(ad, D, d, theta=None):
    """ln(R/R0) kestirimi. d: x, u, chg_, dch_, h100, d0, cal, C0 sütunlu tablo. theta verilirse JSON yerine o kullanılır (LOCO)."""
    x = np.asarray(d["x"], float)
    if ad == "US_YASASI":
        a, b = (D["us_yasasi"]["a"], D["us_yasasi"]["b"]) if theta is None else theta
        return np.log(1 + a * np.maximum(x, 0) ** b)
    if ad == "LUH_FORMUL":
        C0 = np.asarray(d["C0"], float)
        C = C0 * (1 - x)
        return np.log((0.05 + 0.1 * (1 - C / 3)) / (0.05 + 0.1 * (1 - C0 / 3)))
    rec = D["modeller"][ad]
    th = rec["theta"] if theta is None else theta
    return O.tahmin_df(model_kur(rec), th, d)


def kuresel_cu(m, g3_kap_csv):
    """kit_cu_R satırlarına veri kalitesi denetiminin küresel CU numarasını ekler (hücre + kapasite birebir eşleşmesi)."""
    G = pd.read_csv(g3_kap_csv, usecols=["hucre", "cap_meas_Ah", "cu"]).rename(columns={"cu": "cu_kuresel"})
    G["_k"] = G.cap_meas_Ah.round(6)
    m = m.copy()
    m["_k"] = m.cap_Ah.round(6)
    m = m.merge(G[["hucre", "_k", "cu_kuresel"]].drop_duplicates(["hucre", "_k"]), on=["hucre", "_k"], how="left")
    return m.drop(columns="_k")


def sicaklik_duz(m, rd="R_1s"):
    """E3: ln R25 = ln R + 0,0196·(T_ölçülen - 25); R0 de düzeltilir. z_T sütunu."""
    m = m.copy()
    lnR = np.log(m[rd].values) + T_KATSAYI * (m["t_pls"].values - 25.0)
    m["lnR_T"] = lnR
    m["z_T"] = m.lnR_T - m.groupby("hucre").lnR_T.transform("first")
    return m


def kesisme(z, esik_ln):
    """İlk kesişme (z >= eşik). (j, w) döner: kesişme j-1 ile j arasında, ağırlık w. Ulaşılmadıysa None.
    Plan denetiminin d1_direnc_eol.py kuralıyla aynı: koşan en büyük z."""
    z = np.asarray(z, float)
    zs = np.maximum.accumulate(z)
    hit = np.where(zs >= esik_ln)[0]
    if len(hit) == 0:
        return None
    j = int(hit[0])
    if j == 0:
        return (0, 1.0)
    dz = zs[j] - zs[j - 1]
    w = (esik_ln - zs[j - 1]) / dz if dz > 0 else 1.0
    return (j, float(w))


def ara(v, j, w):
    v = np.asarray(v, float)
    if j == 0:
        return float(v[0])
    return float(v[j - 1] + w * (v[j] - v[j - 1]))


def x_ters(ad, D, satir, esik_ln, theta=None, xmax=0.9, adim=0.0005):
    """Modelin eşik kesişme kaybı x̂*: ẑ(x; koşul) = ln(eşik) çözümü (ince ızgara + doğrusal ara değer)."""
    xs = np.arange(0.0, xmax + 1e-12, adim)
    d = {c: np.full(len(xs), float(satir[c])) for c in ("u", "chg_", "dch_", "h100", "d0", "cal", "C0")}
    d["x"] = xs
    zz = tahmin_z(ad, D, d, theta=theta)
    r = kesisme(zz, esik_ln)
    if r is None:
        return np.nan
    j, w = r
    return ara(xs, j, w)


def boot_idx(n, B, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, n, size=(B, n))


def ga(v, a=2.5, b=97.5):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return (np.nan, np.nan)
    return (float(np.percentile(v, a)), float(np.percentile(v, b)))
