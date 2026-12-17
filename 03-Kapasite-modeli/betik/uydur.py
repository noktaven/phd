"""C adımı: model_f056'yı otomatik eniyileyiciyle yeniden uydurur (tek başlangıç noktası; süreç başına bir koşu).
Kullanım: python uydur.py <tum.npz> <cikti.json> <egitim: 64|76|loo:<pid>> <baslangic: tez|r<k>> <maxfev> [<tohum>]
Amaç işlevi: tezin RMSE%tot'u (bütün CU'lar), yalnız eğitim koşullarında. WLTC (65-76) 64'lü eğitimde hiç çağrılmaz.
Değişkenler dönüştürülmüş uzayda: ölçek değişkenleri log, öbürleri doğrusal ölçeklenmiş; sınırlar SINIR tablosunda.
Yöntem: Nelder-Mead (adaptive) -> Powell parlatma; ikisi de sınırlı.
"""
import json
import os
import sys
import time

import numpy as np
from scipy import optimize

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f056_hizli as fh  # noqa: E402

# (ad, tür, alt, üst): 'log' -> log10 uzayında sınır; 'lin' -> doğrusal
SINIR = [
    ("s0", "log", 1e-11, 1e-7), ("s1", "lin", -8000.0, 0.0), ("s2", "lin", 0.0, 4.0), ("s3", "log", 1e-10, 1e-6),
    ("w0", "log", 1e-9, 1e-5), ("w1", "lin", 0.0, 8.0), ("w2", "lin", 0.0, 0.4), ("w3", "log", 1e-8, 1e-4),
    ("p0", "log", 1e-3, 1.0), ("p1", "log", 1e-3, 0.3), ("p2", "lin", 280.0, 330.0), ("p3", "lin", 0.5, 6.0),
    ("p4", "lin", 0.0, 2.0), ("p5", "log", 1e-10, 1e-5), ("p6", "lin", 0.5, 4.0),
    ("c0", "log", 1e-7, 1e-2), ("c1", "lin", -4000.0, 4000.0), ("c2", "lin", 2.8, 4.2), ("c3", "log", 1e-6, 1e-1),
]
LO = np.array([np.log10(a) if t == "log" else a for _, t, a, b in SINIR])
HI = np.array([np.log10(b) if t == "log" else b for _, t, a, b in SINIR])
ISLOG = np.array([t == "log" for _, t, a, b in SINIR])


def to_u(par):  # parametre -> [0,1]
    x = np.where(ISLOG, np.log10(np.abs(par)), par)
    return (x - LO) / (HI - LO)


def from_u(u):
    x = LO + np.clip(u, 0, 1) * (HI - LO)
    y = x.copy()
    y[ISLOG] = 10.0 ** x[ISLOG]
    return y


def nötr_baslangic(k):
    """Sınır kutusunda Latin hiperküp benzeri rastgele nokta (tohum k); tez değerlerini kullanmaz."""
    rng = np.random.default_rng(1000 + k)
    return rng.uniform(0.15, 0.85, size=len(SINIR))


def main():
    path, outp, egitim, bas, maxfev = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
    v = fh.Veri(path)
    if egitim == "64":
        pids = set(range(1, 65))
    elif egitim == "76":
        pids = set(range(1, 77))
    elif egitim.startswith("loo:"):
        out_p = int(egitim[4:])
        pids = set(range(1, 65)) - {out_p}
    else:
        raise ValueError(egitim)
    cells = np.array([c for c in range(len(v.cell_pid)) if int(v.cell_pid[c]) in pids], dtype=np.int64)
    assert all(int(v.cell_pid[c]) in pids for c in cells)
    if egitim == "64":
        assert not any(int(v.cell_pid[c]) >= 65 for c in cells)
    if bas == "tez":
        u0 = to_u(fh.TEZ)
    elif bas.startswith("json="):  # sıcak başlangıç (ör. donmuş 64 uydurması; bir-koşul-dışarıda için)
        jj = json.load(open(bas[5:], encoding="utf8"))
        u0 = to_u(np.array([jj["param"][k] for k in fh.PNAMES]))
    else:
        u0 = nötr_baslangic(int(bas[1:]))
    nfev = [0]
    best = [np.inf, None]
    hist = []
    t0 = time.time()

    def f(u):
        par = from_u(u)
        cap = v.kapasite(par, cells)
        _, tot = fh.rmse_tablosu(v, cap, pids, cells)
        e = tot[0]
        if not np.isfinite(e):
            e = 1.0
        nfev[0] += 1
        if e < best[0]:
            best[0], best[1] = e, par.copy()
        if nfev[0] % 200 == 0:
            hist.append((nfev[0], time.time() - t0, best[0]))
            print(f"{nfev[0]} çağrı, {time.time() - t0:.0f} s, en iyi {100 * best[0]:.4f} %", flush=True)
        return e

    bounds = [(0.0, 1.0)] * len(SINIR)
    r1 = optimize.minimize(f, u0, method="Nelder-Mead", bounds=bounds,
                           options={"maxfev": int(maxfev * 0.7), "adaptive": True, "xatol": 1e-4, "fatol": 1e-6,
                                    "initial_simplex": None})
    r2 = optimize.minimize(f, to_u(best[1]), method="Powell", bounds=bounds,
                           options={"maxfev": int(maxfev * 0.3), "xtol": 1e-4, "ftol": 1e-7})
    par = best[1]
    cap = v.kapasite(par, cells)
    per, tot = fh.rmse_tablosu(v, cap, pids, cells)
    json.dump({"egitim": egitim, "baslangic": bas, "maxfev": maxfev, "nfev": nfev[0], "sure_s": time.time() - t0,
               "rmse_egitim_tum": tot[0], "rmse_egitim_70": tot[1],
               "nm_mesaj": str(r1.message), "powell_mesaj": str(r2.message),
               "param": dict(zip(fh.PNAMES, map(float, par))), "gecmis": hist},
              open(outp, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    print("bitti", egitim, bas, f"{100 * tot[0]:.4f} / {100 * tot[1]:.4f}", flush=True)


if __name__ == "__main__":
    main()
