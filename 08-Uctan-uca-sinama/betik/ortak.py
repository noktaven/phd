# G2 ortak işlevler: veri okuma, koşul değişkenleri, model aileleri, uydurma, hata ölçüleri.
# WLTC hücreleri (koşul 65-76) yalnız egitim=False ile ve yalnız sınama betiğinde yüklenir.
import sys
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

TREF = 298.15
RG = 8.314
DILIM = [(-1.0, 0.10, "<=%10"), (0.10, 0.20, "%10-20"), (0.20, 0.30, "%20-30"), (0.30, 9.0, ">%30")]
QS = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30)


# ----------------------------------------------------------------------------------------------------------------- veri
def yukle(cu_csv, kosul_csv, rd="R_1s", soc=50, egitim=True, r0="ilk"):
    """Hücre x kontrol testi tablosu. x = 1 - C/C0 (C0 = ilk test), z = ln(R/R0).
    r0='ilk': R0 = ilk kontrol testi; r0='saglam': ilk 3 testten x <= 0,01 olanların ortancası (ilk test hep dahil)."""
    M = pd.read_csv(cu_csv)
    K = pd.read_csv(kosul_csv)
    if egitim:
        M = M[M.parameter_id <= 64]
        K = K[K.parameter_id <= 64]
    else:
        M = M[M.parameter_id >= 65]
        K = K[K.parameter_id >= 65]
    m = M[M.soc == soc].dropna(subset=[rd, "cap_Ah"]).sort_values(["hucre", "cu"]).merge(K, on="parameter_id")
    g = m.groupby("hucre")
    m["x"] = 1 - m.cap_Ah / g.cap_Ah.transform("first")
    m["ilk"] = g.cumcount() == 0
    if r0 == "ilk":
        R0 = g[rd].transform("first")
    else:
        def sag(d):
            dd = d.head(3)
            dd = dd[(1 - dd.cap_Ah / d.cap_Ah.iloc[0]) <= 0.01]
            return float(np.median(dd[rd].values))
        R0 = m.hucre.map(m.groupby("hucre").apply(sag, include_groups=False))
    m["z"] = np.log(m[rd] / R0)
    m["R0"] = R0
    m["C0"] = g.cap_Ah.transform("first")
    return kovaryat(m)


def kovaryat(m):
    m = m.copy()
    m["u"] = 1000.0 * (1.0 / TREF - 1.0 / (m["T"] + 273.15))      # Arrhenius değişkeni (1000/K); 25 °C'de 0
    m["cal"] = (m.tur == "takvim").astype(float)
    m["chg_"] = np.where(m.tur == "takvim", 0.0, m.chg)
    m["dch_"] = np.where(m.tur == "takvim", 0.0, m.dch)
    m["h100"] = (m.soc_max >= 99.9).astype(float)                 # üst SOC %100'e (4,2 V) ulaşıyor mu
    m["d0"] = ((m.tur != "takvim") & (m.soc_min <= 0.1)).astype(float)  # %0 SOC'a derin boşaltım
    return m


def uydurma_noktalari(m):
    return m[~m.ilk].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------------- temel eğri f(x)
def f_deger(ad, th, x):
    if ad == "fP":
        return np.exp(th[0]) * np.power(np.maximum(x, 0), np.exp(th[1]))
    if ad == "fE":
        s = np.exp(th[1])
        return th[0] * (x - s * (1 - np.exp(-x / s)))
    if ad == "fQ":
        return th[0] * x + th[1] * x ** 2
    if ad == "fC":
        return th[0] * x + th[1] * x ** 2 + th[2] * x ** 3
    if ad == "fS":
        b = [x, x ** 2, x ** 3, np.maximum(x - 0.1, 0) ** 3, np.maximum(x - 0.2, 0) ** 3, np.maximum(x - 0.3, 0) ** 3]
        return sum(t * bb for t, bb in zip(th, b))
    if ad == "fED":
        s = np.exp(th[1])
        return th[0] * (x - s * (1 - np.exp(-x / s))) - th[2] * (1 - np.exp(-x / 0.01))
    raise ValueError(ad)


F_NPAR = {"fP": 2, "fE": 2, "fQ": 2, "fC": 3, "fS": 6, "fED": 3}
F_INIT = {"fP": [np.log(4.0), np.log(1.7)], "fE": [2.0, np.log(0.07)], "fQ": [0.5, 4.0], "fC": [0.0, 6.0, -5.0],
          "fS": [0.3, 3.0, 0.0, 0.0, 0.0, 0.0], "fED": [2.0, np.log(0.07), 0.0]}


def sig(t):
    return 1.0 / (1.0 + np.exp(-t))


# ------------------------------------------------------------------------------------------------------------ modeller
class Model:
    """z = F(x; koşul). aile: A (tek eğri), B (çarpımsal), C (ileri yaşlanma ek terimi), D (iki yollu pay)."""

    def __init__(self, ad, aile, f="fE", g=(), k=(), opt=None, aciklama=""):
        self.ad, self.aile, self.f, self.g, self.k = ad, aile, f, list(g), list(k)
        self.opt = opt or {}
        self.aciklama = aciklama
        self.nf = F_NPAR[f]
        if aile == "A":
            self.nc = 0
        elif aile == "B":
            self.nc = len(self.g)
        elif aile == "C":
            self.nc = len(self.k) + 2           # k katsayıları + x0 + p
        elif aile == "D":
            # w_B, E, kappa_B [, n] [, w_C, kappa_C] + dış çarpan katsayıları g
            self.nc = 3 + (1 if self.opt.get("n") else 0) + (2 if self.opt.get("derin") else 0) + len(self.g)
        self.npar = self.nf + self.nc

    def baslangiclar(self):
        f0 = list(F_INIT[self.f])
        if self.aile == "A":
            return [f0]
        if self.aile == "B":
            return [f0 + [0.0] * self.nc]
        if self.aile == "C":
            out = []
            for x0t in (-1.0, 0.0, 1.0):
                out.append(f0 + [0.0] * len(self.k) + [x0t, np.log(1.5)])
            return out
        if self.aile == "D":
            out = []
            ss = ((0.0, 0.7, 0.0), (1.0, 1.6, -1.0), (-1.0, -0.7, 1.0), (0.0, 2.3, 0.0)) if self.opt.get("fiz") else \
                ((0.0, 2.0, -1.0), (1.0, 5.0, -2.0), (-1.0, 0.5, 0.0), (0.0, 0.0, 1.0))
            for wb, E, kb in ss:
                th = f0 + [wb, E, kb]
                if self.opt.get("n"):
                    th += [0.0]
                if self.opt.get("derin"):
                    th += [-1.0, -1.0]
                th += [0.0] * len(self.g)
                out.append(th)
            return out

    def tahmin(self, th, d):
        th = np.asarray(th, float)
        x = d["x"].values if isinstance(d, pd.DataFrame) else d["x"]
        f = f_deger(self.f, th[:self.nf], x)
        c = th[self.nf:]
        if self.aile == "A":
            return f
        if self.aile == "B":
            gg = sum(ci * np.asarray(kov(d, n)) for ci, n in zip(c, self.g))
            return f * np.exp(gg)
        if self.aile == "C":
            kk = sum(ci * np.asarray(kov(d, n)) for ci, n in zip(c[:len(self.k)], self.k))
            x0 = 0.05 + 0.25 * sig(c[len(self.k)])
            p = np.exp(c[len(self.k) + 1])
            return f + kk * np.maximum(x - x0, 0) ** p
        if self.aile == "D":
            i = 0
            if self.opt.get("fiz"):
                wB, E, kB = np.exp(c[0]), np.exp(c[1]), sig(c[2])
            else:
                wB, E, kB = np.exp(c[0]), c[1], 2 * sig(c[2])
            i = 3
            n = 1.0
            if self.opt.get("n"):
                n = np.exp(c[i]); i += 1
            chg = np.asarray(kov(d, "chg_"))
            u = np.asarray(kov(d, "u"))
            rB = wB * np.power(chg, n) * np.exp(-E * u)
            rC = 0.0; kC = 1.0
            if self.opt.get("derin"):
                rC = np.exp(c[i]) * np.asarray(kov(d, "d0")); kC = 2 * sig(c[i + 1]); i += 2
            pay = (1.0 + kB * rB + kC * rC) / (1.0 + rB + rC)
            gg = sum(ci * np.asarray(kov(d, n_)) for ci, n_ in zip(c[i:], self.g))
            return f * pay * np.exp(gg)

    def yorum(self, th):
        """Parametreleri okunur hâle çevir."""
        th = np.asarray(th, float)
        out = {}
        fth = th[:self.nf]
        if self.f == "fP":
            out.update(f_a=float(np.exp(fth[0])), f_b=float(np.exp(fth[1])))
        elif self.f == "fE":
            out.update(f_a=float(fth[0]), f_s=float(np.exp(fth[1])))
        else:
            out.update({f"f_{i}": float(v) for i, v in enumerate(fth)})
        c = th[self.nf:]
        if self.aile == "B":
            out.update({f"beta_{n}": float(v) for n, v in zip(self.g, c)})
        if self.aile == "C":
            out.update({f"k_{n}": float(v) for n, v in zip(self.k, c[:len(self.k)])})
            out.update(x0=float(0.05 + 0.25 * sig(c[len(self.k)])), p=float(np.exp(c[len(self.k) + 1])))
        if self.aile == "D":
            E = float(np.exp(c[1])) if self.opt.get("fiz") else float(c[1])
            kB = float(sig(c[2])) if self.opt.get("fiz") else float(2 * sig(c[2]))
            out.update(w_B=float(np.exp(c[0])), E_eff_1000K=E, Ea_kJmol=E * 1000 * RG / 1000, kappa_B=kB)
            i = 3
            if self.opt.get("n"):
                out["n"] = float(np.exp(c[i])); i += 1
            if self.opt.get("derin"):
                out.update(w_C=float(np.exp(c[i])), kappa_C=float(2 * sig(c[i + 1]))); i += 2
            out.update({f"gamma_{n}": float(v) for n, v in zip(self.g, c[i:])})
        return out


def kov(d, n):
    """Koşul değişkeni ya da çarpımı ('u*chg_' gibi; 'u2' = u^2; '1' = sabit)."""
    if n == "1":
        return np.ones(len(d["x"]))
    if n == "u2":
        return np.asarray(d["u"]) ** 2
    if "*" in n:
        a, b = n.split("*")
        return np.asarray(d[a]) * np.asarray(d[b])
    return np.asarray(d[n])


def uydur(model, d, baslangic=None):
    """En küçük kareler (z uzayında), çok başlangıçlı. d: uydurma noktaları (ilk test hariç)."""
    dd = {c: d[c].values for c in ("x", "u", "chg_", "dch_", "h100", "d0", "cal")}
    z = d["z"].values
    best = None
    starts = model.baslangiclar() if baslangic is None else [baslangic] + model.baslangiclar()
    for th0 in starts:
        try:
            r = least_squares(lambda th: model.tahmin(th, dd) - z, th0, method="trf", x_scale="jac", max_nfev=4000)
        except Exception:
            continue
        if not np.all(np.isfinite(r.fun)):
            continue
        if best is None or r.cost < best.cost:
            best = r
    return best.x, best


def tahmin_df(model, th, d):
    dd = {c: np.asarray(d[c].values if isinstance(d, pd.DataFrame) else d[c], float) for c in ("x", "u", "chg_", "dch_", "h100", "d0", "cal")}
    return model.tahmin(th, dd)


# ------------------------------------------------------------------------------------------------------------- ölçüler
def rmse_pct(err):
    err = np.asarray(err, float)
    err = err[np.isfinite(err)]
    if len(err) == 0:
        return np.nan
    return float(np.sqrt(np.mean((np.exp(err) - 1) ** 2)) * 100)


def yanlilik_pct(err):
    err = np.asarray(err, float)
    err = err[np.isfinite(err)]
    return float(np.mean(np.exp(err) - 1) * 100)


def dilim_ad(x):
    for lo, hi, ad in DILIM:
        if lo < x <= hi:
            return ad
    return None


def seviyeler(m):
    """Raporlama için: her hücrede x = %5...%30'a ulaşıldığı andaki z (düz enterpolasyon; x için koşan en büyük)."""
    out = []
    for hc, d in m.groupby("hucre"):
        xs = np.maximum.accumulate(d.x.values)
        zs = d.z.values
        r = d.iloc[0]
        for q in QS:
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            w = (q - xs[j - 1]) / (xs[j] - xs[j - 1])
            row = {c: r[c] for c in ("parameter_id", "tur", "T", "soc_min", "soc_max", "chg", "dch", "u", "cal", "chg_", "dch_", "h100", "d0", "R0", "C0")}
            row.update(hucre=hc, q=q, x=q, z=zs[j - 1] + w * (zs[j] - zs[j - 1]))
            out.append(row)
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------ katalog
KOS = ["u", "chg_", "h100", "d0"]


def katalog(base="fE"):
    L = []
    for f in ("fP", "fE", "fQ", "fC", "fS", "fED"):
        L.append(Model(f"A_{f}", "A", f=f, aciklama=f"tek eğri, f={f}"))
    b = base
    L += [
        Model("B1_T", "B", b, g=["u"], aciklama="f·exp(b_u·u)"),
        Model("B2_lin", "B", b, g=KOS, aciklama="f·exp(b·[u, chg, h100, d0])"),
        Model("B3_lin+uc", "B", b, g=KOS + ["u*chg_"], aciklama="B2 + u·chg"),
        Model("B4_+dch", "B", b, g=KOS + ["u*chg_", "dch_"], aciklama="B3 + dch"),
        Model("B5_+u2", "B", b, g=KOS + ["u*chg_", "u2"], aciklama="B3 + u² (sıcaklıkta tepe/çukur)"),
        Model("B6_+cal", "B", b, g=KOS + ["u*chg_", "cal"], aciklama="B3 + takvim göstergesi"),
        Model("B7_u,chg,uc", "B", b, g=["u", "chg_", "u*chg_"], aciklama="yalnız sıcaklık, şarj, etkileşim"),
        Model("C1_lin", "C", b, k=["1"] + KOS, aciklama="f + k(koşul)·(x-x0)+^p; k doğrusal"),
        Model("C2_lin+uc", "C", b, k=["1"] + KOS + ["u*chg_"], aciklama="C1 + u·chg"),
        Model("C3_+dch", "C", b, k=["1"] + KOS + ["u*chg_", "dch_"], aciklama="C2 + dch"),
        Model("D1_pay", "D", b, aciklama="f·pay; pay = (1+kB·rB)/(1+rB), rB = wB·chg·exp(-E·u)"),
        Model("D2_pay+h", "D", b, g=["h100"], aciklama="D1·exp(g_h·h100)"),
        Model("D3_pay+h+u", "D", b, g=["h100", "u"], aciklama="D2·exp(g_u·u)"),
        Model("D4_pay+h+u+derin", "D", b, g=["h100", "u"], opt={"derin": True}, aciklama="D3 + derin boşaltım yolu (wC·d0, kC)"),
        Model("D5_pay+h+u+n", "D", b, g=["h100", "u"], opt={"n": True}, aciklama="D3, chg^n"),
        Model("D6_pay+h+u+derin+dch", "D", b, g=["h100", "u", "dch_"], opt={"derin": True}, aciklama="D4 + dch"),
        Model("D7_pay+h+u+d0", "D", b, g=["h100", "u", "d0"], aciklama="D3 + d0 dış çarpanda"),
        Model("D1f_pay", "D", b, opt={"fiz": True}, aciklama="D1, fiziksel kısıt E>0 (kaplama soğukta), 0<kB<1"),
        Model("D2f_pay+h", "D", b, g=["h100"], opt={"fiz": True}, aciklama="D2, fiziksel kısıt"),
        Model("D3f_pay+h+u", "D", b, g=["h100", "u"], opt={"fiz": True}, aciklama="D3, fiziksel kısıt"),
        Model("D5f_pay+h+u+n", "D", b, g=["h100", "u"], opt={"n": True, "fiz": True}, aciklama="D5, fiziksel kısıt"),
    ]
    return L
