"""Bagimsiz yeniden hesap (denetci). Cozumleme kodunu ICE AKTARMAZ.
Girdi: cikti/sahte_temiz/nokta_tablosu.csv (olcu, hucre, set, x, z). Karsilastirma: cikti/sahte_temiz/sonuc.json.
Kullanim: python yeniden_hesap.py <32-... klasoru> [olcu=ana] [jk=1]
"""
import csv
import itertools
import json
import math
import os
import sys

import numpy as np
from scipy import stats
from scipy.optimize import least_squares

KOK = sys.argv[1]
OLCU = sys.argv[2] if len(sys.argv) > 2 else "ana"
JK_C = (sys.argv[3] if len(sys.argv) > 3 else "1") == "1"
M_OLCU = {"ana": 0, "S1": 1, "S2": 2, "S3": 3}[OLCU]
SEED = 20261122
EXP = ["1", "2,2", "3", "4", "5"]
TEMPS = [10, 25, 40]
CONDS = [(e, T) for e in EXP for T in TEMPS]
LEVELS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
LAM = [0.025 * m for m in range(1, 19)]

S = json.load(open(os.path.join(KOK, "cikti", "sahte_temiz", "sonuc.json"), encoding="utf-8"))["olcu"][OLCU]
rows = [r for r in csv.DictReader(open(os.path.join(KOK, "cikti", "sahte_temiz", "nokta_tablosu.csv"), encoding="utf-8"))
        if r["olcu"] == OLCU]
cells = {}
for r in rows:
    key = (r["deney"], int(r["sicaklik"]), r["hucre"])
    cells.setdefault(key, []).append((int(r["set"]), float(r["x"]), float(r["z"])))
order = sorted(cells, key=lambda k: (CONDS.index((k[0], k[1])), k[2]))
CELL = [{"cond": (k[0], k[1]), "id": k[2], "seq": sorted(cells[k])} for k in order]
for c in CELL:
    c["xs"] = [p[1] for p in c["seq"]]
    c["zs"] = [p[2] for p in c["seq"]]
conds_present = [c for c in CONDS if any(cc["cond"] == c for cc in CELL)]

OUT = []


def cmp(name, code, mine, tol=1e-9):
    def num(v):
        return None if v is None else float(v)
    a, b = num(code), num(mine)
    if a is None or b is None or (isinstance(b, float) and math.isnan(b)):
        ok = (a is None) and (b is None or math.isnan(b))
    else:
        ok = abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    OUT.append((name, a, b, ok))


KV = "karar verilmez"
ETIKET = {}   # denetcinin kendi karar ve etiket dizgeleri (yalniz ana olcu)


def cmp_s(name, code, mine):
    OUT.append((name, code, mine, code == mine))


def at_level(c, L):
    """AP 4.1"""
    if not L > 0:
        return None
    xs, zs = c["xs"], c["zs"]
    for j in range(len(xs) - 1):
        if xs[j] < L - 1e-9 and xs[j + 1] >= L - 1e-9:
            w = (L - xs[j]) / (xs[j + 1] - xs[j])
            w = min(1.0, max(0.0, w))
            return zs[j] + w * (zs[j + 1] - zs[j])
    return None


def groups_at(L, cell_list, value=at_level):
    g = []
    for cond in CONDS:
        vals = [value(c, L) for c in cell_list if c["cond"] == cond]
        vals = [v for v in vals if v is not None]
        if len(vals) >= 2:
            g.append((cond, np.array(vals)))
    return g


def oneway(groups):
    K = len(groups)
    n = np.array([len(v) for _, v in groups])
    N = int(n.sum())
    means = np.array([v.mean() for _, v in groups])
    ssw = sum(((v - v.mean()) ** 2).sum() for _, v in groups)
    allv = np.concatenate([v for _, v in groups])
    ssb = float((n * (means - allv.mean()) ** 2).sum())
    sw = math.sqrt(ssw / (N - K))
    sb = math.sqrt(((means - means.mean()) ** 2).sum() / (K - 1))
    nbar = K / (1.0 / n).sum()
    F = (ssb / (K - 1)) / (ssw / (N - K))
    return dict(K=K, N=N, sw=sw, sb=sb, r=sb / sw, rd=math.sqrt(max(sb ** 2 - sw ** 2 / nbar, 0)) / sw, F=F)


def F_of(v, sizes):
    K, N = len(sizes), len(v)
    pos, ssw, ssb, gm = 0, 0.0, 0.0, v.mean()
    for s in sizes:
        seg = v[pos:pos + s]
        m = seg.mean()
        ssw += ((seg - m) ** 2).sum()
        ssb += s * (m - gm) ** 2
        pos += s
    return (ssb / (K - 1)) / (ssw / (N - K))


def perm_test(groups, rng):
    v = np.concatenate([g for _, g in groups])
    sizes = [len(g) for _, g in groups]
    F0 = F_of(v, sizes)
    cnt = 0
    for _ in range(10000):
        if F_of(v[rng.permutation(len(v))], sizes) >= F0 * (1 - 1e-12):
            cnt += 1
    return F0, (1 + cnt) / 10001


def jack(full, loo):
    K = len(loo)
    d = np.array(loo)
    se = math.sqrt((K - 1) / K * ((d - d.mean()) ** 2).sum())
    t = stats.t.ppf(0.975, K - 1)
    return se, full - t * se, full + t * se


# ============================================================== A
A = S["A"]
pvals = {}
for l, L in enumerate(LEVELS):
    key = f"{L:.2f}"
    g = groups_at(L, CELL)
    a = oneway(g)
    for nm in ("K", "N", "sw", "sb", "r", "rd", "F"):
        cmp(f"A L={key} {nm}", A["duzey"][key][nm], a[nm])
    F0, p = perm_test(g, np.random.default_rng([SEED, 1, M_OLCU, l]))
    cmp(f"A L={key} perm p", A["duzey"][key]["p"], p, 1e-12)
    pvals[key] = (p, a["K"])
    rng = np.random.default_rng([SEED, 2, M_OLCU, l])
    bs = []
    for _ in range(10000):
        idx = rng.integers(0, a["K"], a["K"])
        gg = [g[j] for j in idx]
        n = np.array([len(v) for _, v in gg])
        ssw = sum(((v - v.mean()) ** 2).sum() for _, v in gg)
        if ssw <= 0:
            continue
        mm = np.array([v.mean() for _, v in gg])
        bs.append(mm.std(ddof=1) / math.sqrt(ssw / (n.sum() - len(gg))))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    cmp(f"A L={key} r boot alt", A["duzey"][key]["r_boot"][0], lo)
    cmp(f"A L={key} r boot ust", A["duzey"][key]["r_boot"][1], hi)
# Holm (0.20 disi, K >= 4)
sec = sorted([(p, k) for k, (p, K) in pvals.items() if K >= 4 and k != "0.20"])
m, run = len(sec), 0.0
for j, (p, k) in enumerate(sec, 1):
    run = max(run, min(1.0, (m - j + 1) * p))
    if OLCU == "ana":
        cmp(f"A Holm {k}", A["holm"].get(k), run, 1e-12)
if OLCU != "ana":
    cmp_s("A Holm bos (duyarlilik olcusu)", A["holm"], {})
# sabit kume ve D
fixed_conds = [c for c, _ in groups_at(0.20, CELL)]
fixed_cells = [c for c in CELL if c["cond"] in fixed_conds and at_level(c, 0.20) is not None]


def r_fixed(L, drop=None):
    g = groups_at(L, [c for c in fixed_cells if c["cond"] != drop])
    return oneway(g)["r"], g


D = r_fixed(0.20)[0] - r_fixed(0.10)[0]
loo = [r_fixed(0.20, c)[0] - r_fixed(0.10, c)[0] for c in fixed_conds]
se, lo, hi = jack(D, loo)
bu = A["buyume"]
p20, K20 = pvals["0.20"]
ETIKET["A1"] = "sinanamadi" if K20 < 4 else ("gosterildi" if p20 < 0.05 else "gosterilmedi")
ETIKET["A2"] = "sinanamadi" if (len(fixed_conds) < 6 or not math.isfinite(se)) else (
    "gosterildi" if lo > 0 else ("kayipla kuculdu" if hi < 0 else "gosterilmedi"))
cmp("A K_S", bu["K_S"], len(fixed_conds))
cmp("A r_S(0.10)", bu["r_S"]["0.10"], r_fixed(0.10)[0])
cmp("A D", bu["D"], D)
cmp("A D jackknife alt", bu["D_aralik"][0], lo)
cmp("A D jackknife ust", bu["D_aralik"][1], hi)
g20, g10 = r_fixed(0.20)[1], r_fixed(0.10)[1]
rng = np.random.default_rng([SEED, 3, M_OLCU, 0])
bs = []
for _ in range(10000):
    idx = rng.integers(0, len(fixed_conds), len(fixed_conds))
    try:
        a20, a10 = oneway([g20[j] for j in idx]), oneway([g10[j] for j in idx])
    except ZeroDivisionError:
        continue
    bs.append(a20["r"] - a10["r"])
lo, hi = np.percentile(bs, [2.5, 97.5])
cmp("A D boot alt", bu["D_boot"][0], lo)
cmp("A D boot ust", bu["D_boot"][1], hi)

# ============================================================== B
def curve(train):
    f, m = [], []
    for lam in LAM:
        vals, cs = [], set()
        for c in train:
            v = at_level(c, lam)
            if v is not None:
                vals.append(v)
                cs.add(c["cond"])
        if len(cs) < 2:
            break
        f.append(sum(vals) / len(vals))
        m.append(len(vals))
    return f, m


def predict(cv, x):
    f, m = cv
    M = len(f)
    if M == 0 or x > LAM[M - 1]:
        return None, None
    if x <= 0:
        return 0.0, m[0]
    kx, kf = [0.0] + LAM[:M], [0.0] + f
    fx = float(np.interp(x, kx, kf))
    j = next(j for j in range(1, M + 1) if x <= kx[j])
    mp = m[0] if j == 1 else min(m[j - 2], m[j - 1])
    return fx, mp


# es hucre tabani
PTS = []
for c in CELL:
    for (n, x, z) in c["seq"]:
        if n == 0:
            continue
        k, delta, zo = 1, None, None
        if x > 0:
            oth = [at_level(o, x) for o in CELL if o["cond"] == c["cond"] and o is not c]
            oth = [v for v in oth if v is not None]
            k = 1 + len(oth)
            if k >= 2:
                delta = z - (z + sum(oth)) / k
                zo = sum(oth) / len(oth)
        PTS.append(dict(cond=c["cond"], cell=c["id"], set=n, x=x, z=z, k=k, delta=delta, zo=zo))


def slice_of(x):
    return 0 if x <= 0.10 else (1 if x <= 0.20 else 2)


def run_b1(conds):
    res = []
    for c in conds:
        cv = curve([cc for cc in CELL if cc["cond"] in conds and cc["cond"] != c])
        for p in PTS:
            if p["cond"] != c:
                continue
            fx, mp = predict(cv, p["x"])
            if fx is None or p["k"] < 2:
                continue
            q = dict(p)
            q["e"] = math.exp(p["z"] - fx) - 1
            q["mp"] = mp
            res.append(q)
    return res


def Fpct(s2):
    return 100 * math.sqrt(math.exp(2 * s2) - 2 * math.exp(s2 / 2) + 1)


def slice_stats(pts):
    if not pts:
        return None
    rmse = 100 * math.sqrt(sum(p["e"] ** 2 for p in pts) / len(pts))
    s2 = sum(p["delta"] ** 2 for p in pts) / sum((p["k"] - 1) / p["k"] for p in pts)
    F = Fpct(s2)
    Fd = Fpct(s2 * (1 + sum(1 / p["mp"] for p in pts) / len(pts)))
    return dict(n=len(pts), rmse=rmse, F=F, Fd=Fd, Q=rmse / F, Qd=rmse / Fd)


full = run_b1(conds_present)
loo_b = {c: run_b1([k for k in conds_present if k != c]) for c in conds_present}
SL = ["x<=0.10", "0.10<x<=0.20", "x>0.20"]
cmp("B ortak kume", S["B"]["sayim"]["ortak"], len(full))
for s, ad in enumerate(SL):
    pts = [p for p in full if slice_of(p["x"]) == s]
    st = slice_stats(pts)
    d = S["B"]["dilim"][ad]
    for nm in ("n", "rmse", "F", "Fd", "Q", "Qd"):
        cmp(f"B1 {ad} {nm}", d[nm], st[nm])
    Ks = [c for c in conds_present if any(p["cond"] == c for p in pts)]
    cmp(f"B1 {ad} K_s", d["K_s"], len(Ks))
    lnq = [math.log(slice_stats([p for p in loo_b[c] if slice_of(p["x"]) == s])["Qd"]) for c in Ks]
    se, lo, hi = jack(math.log(st["Qd"]), lnq)
    cmp(f"B1 {ad} Q' jk alt", d["Qd_aralik"][0], math.exp(lo))
    cmp(f"B1 {ad} Q' jk ust", d["Qd_aralik"][1], math.exp(hi))
    ETIKET["B " + ad] = "yalniz betimsel" if len(Ks) < 6 else (
        "asiyor" if math.exp(lo) > 1 else ("icinde" if math.exp(hi) < 1.25 else "karar yok"))
    rng = np.random.default_rng([SEED, 4, M_OLCU, s])
    per = {c: [p for p in pts if p["cond"] == c] for c in Ks}
    qs, qds = [], []
    for _ in range(10000):
        idx = rng.integers(0, len(Ks), len(Ks))
        pp = [p for j in idx for p in per[Ks[j]]]
        st_b = slice_stats(pp)
        qs.append(st_b["Q"])
        qds.append(st_b["Qd"])
    cmp(f"B1 {ad} Q boot alt", d["Q_boot"][0], np.percentile(qs, 2.5), 1e-8)
    cmp(f"B1 {ad} Q' boot ust", d["Qd_boot"][1], np.percentile(qds, 97.5), 1e-8)
    cw = 100 * math.sqrt(np.mean([np.mean([p["e"] ** 2 for p in per[c]]) for c in Ks]))
    cmp(f"B1 {ad} kosul agirlikli RMSE", d["rmse_kosul_agirlikli"], cw)
    cmp(f"B1 {ad} es hucre RMSE", d["rmse_es_hucre"], 100 * math.sqrt(np.mean([(math.exp(p["z"] - p["zo"]) - 1) ** 2 for p in pts])))
# B2
cv4 = curve([c for c in CELL if c["cond"][0] != "4"])
b2 = []
for p in PTS:
    if p["cond"][0] != "4" or p["k"] < 2:
        continue
    fx, mp = predict(cv4, p["x"])
    if fx is None:
        continue
    q = dict(p)
    q["e"], q["mp"] = math.exp(p["z"] - fx) - 1, mp
    b2.append(q)
for s, ad in enumerate(SL):
    st = slice_stats([p for p in b2 if slice_of(p["x"]) == s])
    for nm in ("n", "rmse", "Qd"):
        cmp(f"B2 {ad} {nm}", S["B"]["B2"]["dilim"][ad][nm], st[nm] if st else None)

# ============================================================== D (EP 3)
def x_thr(c, th):
    lz = math.log(th)
    xs, zs = c["xs"], np.maximum.accumulate(np.array(c["zs"]))
    for j in range(1, len(xs)):
        if zs[j] >= lz - 1e-12:
            w = (lz - zs[j - 1]) / (zs[j] - zs[j - 1]) if zs[j] > zs[j - 1] else 1.0
            w = min(1.0, max(0.0, w))
            return xs[j - 1] + w * (xs[j] - xs[j - 1])
    return None


for l, th in enumerate([1.25, 1.5]):
    g = groups_at(th, CELL, value=x_thr)
    d = S["D"]["esik"][str(th)]
    cmp(f"D theta={th} K", d["K"], len(g))
    ETIKET[f"D K {th}"] = len(g)
    if len(g) >= 4:
        ETIKET[f"D p {th}"] = perm_test(g, np.random.default_rng([SEED, 5, M_OLCU, l]))[1]
    if len(g) >= 2:
        a = oneway(g)
        cmp(f"D theta={th} SD kosul", d["sd_kosul"], a["sb"])
        cmp(f"D theta={th} SD es hucre", d["sd_es_hucre"], a["sw"])
    if len(g) >= 4:
        F0, p = perm_test(g, np.random.default_rng([SEED, 5, M_OLCU, l]))
        cmp(f"D1 theta={th} p", d["p"], p, 1e-12)
        full_c = [(c, v) for c, v in g if len(v) == sum(1 for cc in CELL if cc["cond"] == c)]
        if len(full_c) >= 4:
            cmp(f"D theta={th} p (tam kosullar)", d["p_tam"], perm_test(full_c, np.random.default_rng([SEED, 6, M_OLCU, l]))[1], 1e-12)
    cvall = curve(CELL)
    kx, kf = [0.0] + LAM[:len(cvall[0])], [0.0] + cvall[0]
    thr = None
    for j in range(1, len(kx)):
        if kf[j] >= math.log(th):
            thr = kx[j - 1] + (math.log(th) - kf[j - 1]) / (kf[j] - kf[j - 1]) * (kx[j] - kx[j - 1])
            break
    cmp(f"D theta={th} tek egri esigi", d["tek_egri_esigi"], thr)

# ============================================================== C (EP 2)
FP = [p for p in PTS]   # uydurma noktalari: set 0 disi, x ve z tanimli (x <= 0 dahil)
X = np.array([p["x"] for p in FP])
Z = np.array([p["z"] for p in FP])
KK = np.array([p["k"] for p in FP])
CO = [p["cond"] for p in FP]
SLI = np.array([slice_of(x) for x in X])
Uv = np.array([1000 * (1 / 298.15 - 1 / (c[1] + 273.15)) for c in CO])
H100 = np.array([1.0 if c[0] in ("3", "4", "5") else 0.0 for c in CO])
D0 = np.array([1.0 if c[0] in ("1", "4", "5") else 0.0 for c in CO])
COV = {"M0": [], "M1": [Uv], "M2": [Uv, H100, D0],
       "M3": [Uv] + [np.array([1.0 if c[0] == e else 0.0 for c in CO]) for e in ("1", "2,2", "3", "4")]}
STARTS = [(2.0, math.log(0.07), 0.0), (1.0, math.log(0.02), 0.0), (4.0, math.log(0.2), 0.0), (2.0, math.log(0.07), 0.05)]


def pred(model, th, mask):
    x = X[mask]
    s = math.exp(th[1])
    f = th[0] * (x - s * (1 - np.exp(-x / s))) - th[2] * (1 - np.exp(-x / 0.01))
    g = sum((th[3 + j] * cv[mask] for j, cv in enumerate(COV[model])), np.zeros(mask.sum()))
    return f * np.exp(g)


CACHE = {}


def fit(model, conds):
    key = (model, frozenset(conds))
    if key in CACHE:
        return CACHE[key]
    mask = np.array([c in conds for c in CO])
    best = None
    for st in STARTS:
        th0 = np.array(list(st) + [0.0] * len(COV[model]))
        try:
            r = least_squares(lambda th: pred(model, th, mask) - Z[mask], th0, method="trf", x_scale="jac", max_nfev=4000)
        except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError):
            continue
        if not np.all(np.isfinite(r.fun)):
            continue
        if best is None or r.cost < best.cost:
            best = r
    CACHE[key] = best.x
    return best.x


def cv_score(model, conds):
    """kosul disarida birakarak S(model)"""
    e = np.full(len(X), np.nan)
    for c in conds:
        th = fit(model, [k for k in conds if k != c])
        mk = np.array([cc == c for cc in CO])
        e[mk] = np.exp(Z[mk] - pred(model, th, mk)) - 1
    common = np.array([cc in conds for cc in CO]) & (KK >= 2)
    rm = [100 * math.sqrt(np.mean(e[common & (SLI == s)] ** 2)) for s in range(3)]
    return rm, sum(rm) / 3, e


import warnings
warnings.simplefilter("ignore")
C = S["C"]
th2 = fit("M2", conds_present)
kat = C["tum_veri"]["M2"]["katsayi"]
for nm, v in zip(("a", "s", "d", "u", "h100", "d0"), [th2[0], math.exp(th2[1]), th2[2], th2[3], th2[4], th2[5]]):
    cmp(f"C M2 butun veri {nm}", kat[nm], v, 1e-6)
allm = np.ones(len(X), bool)
cmp("C M2 butun veri RMSE", C["tum_veri"]["M2"]["rmse"], 100 * math.sqrt(np.mean((np.exp(Z - pred("M2", th2, allm)) - 1) ** 2)), 1e-6)
rm0, S0, e0 = cv_score("M0", conds_present)
rm2, S2, e2 = cv_score("M2", conds_present)
for s in range(3):
    cmp(f"C1 M0 RMSE dilim {s}", C["betimsel"]["model"]["M0"]["rmse"][s], rm0[s], 1e-6)
    cmp(f"C1 M2 RMSE dilim {s}", C["betimsel"]["model"]["M2"]["rmse"][s], rm2[s], 1e-6)
# bir katin tahmini: (1,10) disarida, M2; kosul basina RMSE ile
mk = np.array([cc == ("1", 10) for cc in CO]) & (KK >= 2)
cmp("C1 M2 kat (1,10) kosul RMSE", C["betimsel"]["model"]["M2"]["kosul"][0]["rmse"], 100 * math.sqrt(np.mean(e2[mk] ** 2)), 1e-6)
lam = math.log(S2 / S0)
cmp("C1 Lambda", C["C1"]["Lambda"], lam, 1e-6)
# isaret sinamasi
dc = []
for c in conds_present:
    mk = np.array([cc == c for cc in CO]) & (KK >= 2)
    if mk.any():
        dc.append(math.log(math.sqrt(np.mean(e2[mk] ** 2)) / math.sqrt(np.mean(e0[mk] ** 2))))
dc = np.array(dc)
cnt = sum(1 for sg in itertools.product((1, -1), repeat=len(dc)) if (dc * np.array(sg)).mean() <= dc.mean() + 1e-12)
cmp("C isaret sinamasi p", C["isaret_sinamasi"]["p"], cnt / 2 ** len(dc), 1e-9)
# C2 jackknife
loo = [fit("M2", [k for k in conds_present if k != c]) for c in conds_present]
for j, nm in enumerate(("beta_T", "beta_V", "beta_D")):
    se, lo, hi = jack(th2[3 + j], [v[3 + j] for v in loo])
    cmp(f"C2 {nm} jk alt", C["C2"]["katsayi"][nm]["aralik"][0], lo, 1e-5)
    cmp(f"C2 {nm} jk ust", C["C2"]["katsayi"][nm]["aralik"][1], hi, 1e-5)
    ETIKET["C2 " + nm] = "arti" if lo > 0 else ("eksi" if hi < 0 else "sifirdan ayrilamadi")
if JK_C:
    lam_loo = []
    for c in conds_present:
        rest = [k for k in conds_present if k != c]
        lam_loo.append(math.log(cv_score("M2", rest)[1] / cv_score("M0", rest)[1]))
    se, lo, hi = jack(lam, lam_loo)
    cmp("C1 Lambda jk alt", C["C1"]["aralik"][0], lo, 1e-5)
    cmp("C1 Lambda jk ust", C["C1"]["aralik"][1], hi, 1e-5)
    ETIKET["C1"] = "model tek egriden iyi" if hi < 0 else ("model tek egriden kotu" if lo > 0 else "karar yok")
    print("Lambda_(-c) (benim):", " ".join(f"{v:.3f}" for v in lam_loo))
    print("Lambda_(-c) (kod)  :", " ".join(f"{v:.3f}" for v in C["C1"]["Lambda_cikarilmis"]))
print("tani:", json.dumps(C["tani"]))
# ---- EP 2.4 betimsel 2, 4, 6 ve EP 2.7 (ek denetim)
disa = [0, 0, 0]
for c in conds_present:
    tr = np.array([cc != c for cc in CO])
    te = np.array([cc == c for cc in CO]) & (KK >= 2)
    for s in range(3):
        disa[s] += int(np.sum(te & (SLI == s) & (X > X[tr].max())))
for s in range(3):
    cmp(f"C disa uzatma sayisi dilim {s}", C["disa_uzatma"]["ana_tur_dilim"][s], disa[s])
eT = np.full(len(X), np.nan)
for T in TEMPS:
    th = fit("M2", [k for k in conds_present if k[1] != T])
    mk = np.array([cc[1] == T for cc in CO])
    eT[mk] = np.exp(Z[mk] - pred("M2", th, mk)) - 1
cmp("C sicaklik disarida S(M2)", C["sicaklik_disarida"]["model"]["M2"]["S"],
    sum(100 * math.sqrt(np.mean(eT[(KK >= 2) & (SLI == s)] ** 2)) for s in range(3)) / 3, 1e-6)
b1set = {(p["cond"], p["cell"], p["set"]) for p in full}
inb1 = np.array([(p["cond"], p["cell"], p["set"]) in b1set for p in FP])
for s in range(3):
    cmp(f"C kesisim B1: M0 RMSE dilim {s}", C["kesisim_B1"]["rmse_M0"][s], 100 * math.sqrt(np.mean(e0[inb1 & (SLI == s)] ** 2)), 1e-6)
    cmp(f"C kesisim B1: B1 egrisi RMSE dilim {s}", C["kesisim_B1"]["rmse_B1"][s], S["B"]["dilim"][SL[s]]["rmse"])
train = [k for k in conds_present if k[0] != "4"]
is4 = np.array([cc[0] == "4" for cc in CO])
thA, thB = fit("M0", train), fit("M2", train)
eA = np.exp(Z - pred("M0", thA, np.ones(len(X), bool))) - 1
eB = np.exp(Z - pred("M2", thB, np.ones(len(X), bool))) - 1
d5 = np.full(len(X), np.nan)
for j in np.flatnonzero(is4):
    if X[j] > 0:
        vals = [at_level(c, X[j]) for c in CELL if c["cond"] == ("5", CO[j][1])]
        vals = [v for v in vals if v is not None]
        if vals:
            d5[j] = sum(vals) / len(vals)
a_set = is4 & (KK >= 2)
b_set = a_set & np.isfinite(d5)
e5 = np.exp(Z - d5) - 1
for s in range(3):
    ma, mb = a_set & (SLI == s), b_set & (SLI == s)
    cmp(f"2.7 (a) n dilim {s}", C["surus"]["a"]["n_dilim"][s], int(ma.sum()))
    cmp(f"2.7 (a) M0 RMSE dilim {s}", C["surus"]["a"]["rmse"]["M0"][s], 100 * math.sqrt(np.mean(eA[ma] ** 2)) if ma.any() else None, 1e-6)
    cmp(f"2.7 (a) M2 RMSE dilim {s}", C["surus"]["a"]["rmse"]["M2"][s], 100 * math.sqrt(np.mean(eB[ma] ** 2)) if ma.any() else None, 1e-6)
    cmp(f"2.7 (b) n dilim {s}", C["surus"]["b"]["n_dilim"][s], int(mb.sum()))
    cmp(f"2.7 (b) deney 5 kestirimi RMSE dilim {s}", C["surus"]["b"]["rmse"]["deney5"][s], 100 * math.sqrt(np.mean(e5[mb] ** 2)) if mb.any() else None)

# ---- karar ve etiket dizgeleri (AP 9, EP 5; duyarlilik olculerinde "karar verilmez": AP 6, EP 4)
AP9 = {("gosterildi", "gosterildi"): "yinelendi",
       ("gosterildi", "kayipla kuculdu"): "celisti (buyume yonu); fark gosterildi",
       ("gosterildi", "gosterilmedi"): "kismen: fark gosterildi, buyume gosterilmedi",
       ("gosterildi", "sinanamadi"): "kismen: fark gosterildi, buyume sinanamadi",
       ("gosterilmedi", "gosterildi"): "kismen: buyume gosterildi, %20'de fark gosterilmedi",
       ("gosterilmedi", "kayipla kuculdu"): "celisti (buyume yonu)",
       ("gosterilmedi", "gosterilmedi"): "kararsiz",
       ("gosterilmedi", "sinanamadi"): "kararsiz; buyume sinanamadi"}
th_b = "1.5" if ETIKET["D K 1.5"] >= 4 else ("1.25" if ETIKET["D K 1.25"] >= 4 else None)
D1_m = "sinanamadi" if th_b is None else ("gosterildi" if ETIKET[f"D p {th_b}"] < 0.05 else "gosterilmedi")
uc = ETIKET["B x>0.20"]
if OLCU == "ana":
    bek = {"A1": ETIKET["A1"], "A2": ETIKET["A2"],
           "A_etiket": "sinanamadi" if ETIKET["A1"] == "sinanamadi" else AP9[(ETIKET["A1"], ETIKET["A2"])],
           "B_etiket": {"asiyor": "yinelendi", "icinde": "celisti"}.get(uc, "kararsiz"),
           "D1": D1_m, "D1_etiket": "uyumlu" if D1_m == "gosterildi" else "kararsiz", "birincil": th_b}
    for ad in SL:
        bek["B karar " + ad] = ETIKET["B " + ad]
    for nm in ("beta_T", "beta_V", "beta_D"):
        bek["C2 okuma " + nm] = ETIKET["C2 " + nm]
    for nm, iyi in (("beta_T", "ayni yonde"), ("beta_V", "ayni yonde")):
        bek["C2 etiket " + nm] = {"arti": "ayni yonde", "eksi": "ters yonde"}.get(ETIKET["C2 " + nm], "kararsiz")
    if JK_C:
        bek["C1 karar"] = ETIKET["C1"]
        bek["C1 etiket"] = {"model tek egriden iyi": "yinelendi", "model tek egriden kotu": "celisti"}.get(ETIKET["C1"], "kararsiz")
else:
    bek = {k: KV for k in ["A1", "A2", "A_etiket", "B_etiket", "D1", "D1_etiket", "C1 karar", "C1 etiket"]
           + ["B karar " + ad for ad in SL] + ["C2 okuma " + nm for nm in ("beta_T", "beta_V", "beta_D")]
           + ["C2 etiket " + nm for nm in ("beta_T", "beta_V")]}
    bek["birincil"] = th_b
    cmp_s("A buyume.A2", A["buyume"]["A2"], KV)
kod = {"A1": A["A1"], "A2": A["A2"], "A_etiket": A["A_etiket"], "B_etiket": S["B"]["B_etiket"], "D1": S["D"]["D1"],
       "D1_etiket": S["D"]["D1_etiket"], "birincil": S["D"]["birincil"], "C1 karar": C["C1"]["karar"], "C1 etiket": C["C1"]["etiket"]}
for ad in SL:
    kod["B karar " + ad] = S["B"]["dilim"][ad]["karar"]
for nm in ("beta_T", "beta_V", "beta_D"):
    kod["C2 okuma " + nm] = C["C2"]["katsayi"][nm]["okuma"]
for nm in ("beta_T", "beta_V"):
    kod["C2 etiket " + nm] = C["C2"]["etiket"][nm]
for k_, v_ in bek.items():
    cmp_s("dizge: " + k_, kod[k_], v_)

bad = 0
with open(os.path.join(KOK, "denetim", f"yeniden_hesap_{OLCU}.txt"), "w", encoding="utf-8", newline="\n") as f:
    for name, a, b, ok in OUT:
        bad += 0 if ok else 1
        line = f"{'TUTTU  ' if ok else 'TUTMADI'} | {name} | kod {a!r} | denetci {b!r}"
        f.write(line + "\n")
        if not ok:
            print(line)
    f.write(f"\ntoplam {len(OUT)}; tutmayan {bad}\n")
print(f"olcu {OLCU}: toplam {len(OUT)}; tutmayan {bad}")
