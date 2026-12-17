"""Ikinci calisma: istatistik katmani. Ana plan (AP) 4., 5. bolum; ek plan (EP) 3. bolum.

Girdi: hucre listesi. Her hucre: {'e', 'c', 'T', 'kos': (e, T), 'dizi': [(set, x, z), ...]} ; dizi set sirasiyla,
set 0 dahil (x = 0, z = 0), yalniz x'i ve z'si tanimli uzun testler. Hucre sirasi: kosul (AP 8.5), sonra harf.
Bu modul ekrana ya da dosyaya hicbir sey yazmaz.
"""
import math

import numpy as np
from scipy import stats

TOHUM = 20261122
DUZEYLER = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]            # AP 4.3
BIRINCIL = 0.20
LAMBDA = [0.025 * m for m in range(1, 19)]                 # AP 5.1
DILIM_ADI = ["x<=0.10", "0.10<x<=0.20", "x>0.20"]          # AP 5.5
N_TEKRAR = 10000
TOL = 1e-9
NAN = float("nan")


def dilim_no(x):
    return 0 if x <= 0.10 else (1 if x <= 0.20 else 2)


def kosul_sirasi(hucreler):
    """Hucrelerdeki kosullar, ilk gorulme sirasiyla (hucreler AP 8.5 sirasinda oldugu icin o sira)."""
    gor = []
    for h in hucreler:
        if h["kos"] not in gor:
            gor.append(h["kos"])
    return gor


# ---------------------------------------------------------------- AP 4.1: esit kayipta deger
def z_at(dizi, L):
    """x_j < L - 1e-9 ve x_{j+1} >= L - 1e-9 olan ilk ardisik cift; yoksa None. L <= 0 icin None."""
    if not (L > 0):
        return None
    for (_, x0, z0), (_, x1, z1) in zip(dizi[:-1], dizi[1:]):
        if x0 < L - TOL and x1 >= L - TOL:
            w = min(max((L - x0) / (x1 - x0), 0.0), 1.0)
            return z0 + w * (z1 - z0)
    return None


def duzey_gruplari(hucreler, L, kosullar=None):
    """L'ye en az iki hucresi ulasan kosullar: [(kos, [deger...])], kosul ve hucre sirasiyla."""
    g = {}
    for h in hucreler:
        if kosullar is not None and h["kos"] not in kosullar:
            continue
        v = z_at(h["dizi"], L)
        if v is not None:
            g.setdefault(h["kos"], []).append(v)
    return [(k, np.array(v, float)) for k, v in g.items() if len(v) >= 2]


# ---------------------------------------------------------------- AP 4.2, 4.4: nicelikler ve F
def anova(dizi_listesi):
    """dizi_listesi: kosul basina deger dizileri (her biri en az 2). AP 4.2 ve 4.4'un nicelikleri."""
    K = len(dizi_listesi)
    o = {"K": K, "N": int(sum(len(v) for v in dizi_listesi)), "sw": NAN, "sb": NAN, "r": NAN, "rd": NAN, "F": NAN,
         "nbar": NAN}
    if K < 2:
        return o
    n = np.array([len(v) for v in dizi_listesi], float)
    ort = np.array([float(np.mean(v)) for v in dizi_listesi])
    N = float(n.sum())
    ssw = float(sum(np.sum((v - m) ** 2) for v, m in zip(dizi_listesi, ort)))
    genel = float(np.sum(np.concatenate(dizi_listesi)) / N)
    ssb = float(np.sum(n * (ort - genel) ** 2))
    sw = math.sqrt(ssw / (N - K))
    sb = float(np.std(ort, ddof=1))
    nbar = float(K / np.sum(1.0 / n))
    o.update(sw=sw, sb=sb, nbar=nbar)
    if sw > 0:
        o["r"] = sb / sw
        o["rd"] = math.sqrt(max(sb ** 2 - sw ** 2 / nbar, 0.0)) / sw
        o["F"] = (ssb / (K - 1)) / (ssw / (N - K))
    elif ssb > 0:
        o["F"] = float("inf")
    return o


def _F_hizli(v, bas, n, K, N):
    top = np.add.reduceat(v, bas)
    ort = top / n
    genel = float(v.sum()) / N
    ssb = float(np.sum(n * (ort - genel) ** 2))
    ssw = float(np.sum((v - np.repeat(ort, n.astype(int))) ** 2))
    if ssw > 0:
        return (ssb / (K - 1)) / (ssw / (N - K))
    return float("inf") if ssb > 0 else NAN


def perm_p(dizi_listesi, rng):
    """AP 4.4 ve 8.5: hucre degerleri kosul ve hucre sirasiyla bir vektore dizilir; rng.permutation(N) ile
    karistirilir; ilk n_1 deger 1. kosula ... atanir. p = (1 + say) / (N_TEKRAR + 1). F tanimsizsa (nan) p de nan."""
    K = len(dizi_listesi)
    if K < 2:
        return NAN, NAN
    v = np.concatenate(dizi_listesi)
    n = np.array([len(x) for x in dizi_listesi], float)
    bas = np.concatenate([[0], np.cumsum(n[:-1])]).astype(int)
    N = len(v)
    F = _F_hizli(v, bas, n, K, N)
    if math.isnan(F):
        return NAN, NAN
    esik = F * (1.0 - 1e-12)
    say = 0
    for _ in range(N_TEKRAR):
        Fp = _F_hizli(v[rng.permutation(N)], bas, n, K, N)
        if Fp >= esik:
            say += 1
    return F, (1 + say) / (N_TEKRAR + 1)


def holm(p_sozluk):
    """AP 4.4: p'ler kucukten buyuge; p~_(i) = max_{j<=i} min(1, (m - j + 1) p_(j))."""
    ad = sorted(p_sozluk, key=lambda k: p_sozluk[k])
    m, enb, o = len(ad), 0.0, {}
    for j, k in enumerate(ad, 1):
        enb = max(enb, min(1.0, (m - j + 1) * p_sozluk[k]))
        o[k] = enb
    return o


def boot_r(dizi_listesi, rng):
    """AP 4.4 ve 8.5: kosullar yerine koyarak; sigma_w = 0 cikan cekilis atilir. Donus: (alt, ust, atilan)."""
    K = len(dizi_listesi)
    if K < 2:
        return NAN, NAN, 0
    deg, atilan = [], 0
    for _ in range(N_TEKRAR):
        idx = rng.integers(0, K, K)
        a = anova([dizi_listesi[j] for j in idx])
        if not (a["sw"] > 0):
            atilan += 1
            continue
        deg.append(a["sb"] / a["sw"])
    if not deg:
        return NAN, NAN, atilan
    alt, ust = np.percentile(deg, [2.5, 97.5])
    return float(alt), float(ust), atilan


def jackknife(tam, cikarilmis):
    """AP 4.5: SE = sqrt((K-1)/K sum (t_(-c) - ort)^2); aralik tam +- t_{0,975; K-1} SE.
    cikarilmis'ta nan varsa ya da K < 2 ise (nan, nan, nan)."""
    K = len(cikarilmis)
    d = np.array(cikarilmis, float)
    if K < 2 or not np.all(np.isfinite(d)) or not np.isfinite(tam):
        return NAN, NAN, NAN
    se = math.sqrt((K - 1) / K * float(np.sum((d - d.mean()) ** 2)))
    t = float(stats.t.ppf(0.975, K - 1))
    return se, tam - t * se, tam + t * se


# ---------------------------------------------------------------- AP 4: cozumleme A
# AP 9: A1 x A2 okuma tablosu. A1 sinanamiyorsa sonuc "sinanamadi".
A_ETIKET = {
    "sinanamadi": "sinanamadi",
    "gosterildi": {"gosterildi": "yinelendi",
                   "kayipla kuculdu": "celisti (buyume yonu); fark gosterildi",
                   "gosterilmedi": "kismen: fark gosterildi, buyume gosterilmedi",
                   "sinanamadi": "kismen: fark gosterildi, buyume sinanamadi"},
    "gosterilmedi": {"gosterildi": "kismen: buyume gosterildi, %20'de fark gosterilmedi",
                     "kayipla kuculdu": "celisti (buyume yonu)",
                     "gosterilmedi": "kararsiz",
                     "sinanamadi": "kararsiz; buyume sinanamadi"},
}


def cozumle_A(hucreler, m_olcu):
    kos_sira = kosul_sirasi(hucreler)
    A = {"duzey": {}, "holm": {}}
    for l, L in enumerate(DUZEYLER):
        g = duzey_gruplari(hucreler, L)
        g.sort(key=lambda kv_: kos_sira.index(kv_[0]))
        diziler = [v for _, v in g]
        a = anova(diziler)
        a["cikarim"] = a["K"] >= 4
        a["kosul"] = [{"kos": list(k), "n": int(len(v)), "ort": float(np.mean(v))} for k, v in g]
        # sicakliga gore havuzlanmis sigma_w (AP 4.6)
        a["sw_sicaklik"] = {}
        for T in sorted({k[1] for k, _ in g}):
            vs = [v for k, v in g if k[1] == T]
            pay = sum(float(np.sum((v - v.mean()) ** 2)) for v in vs)
            payda = sum(len(v) - 1 for v in vs)
            a["sw_sicaklik"][str(T)] = math.sqrt(pay / payda) if payda > 0 else NAN
        if a["K"] >= 2:
            F, p = perm_p(diziler, np.random.default_rng([TOHUM, 1, m_olcu, l]))
            a["F_perm"], a["p"] = F, p
            alt, ust, at = boot_r(diziler, np.random.default_rng([TOHUM, 2, m_olcu, l]))
            a["r_boot"] = [alt, ust]
            a["r_boot_atilan"] = at
        else:
            a["F_perm"], a["p"], a["r_boot"], a["r_boot_atilan"] = NAN, NAN, [NAN, NAN], 0
        A["duzey"][f"{L:.2f}"] = a
    ikincil = {k: a["p"] for k, a in A["duzey"].items()
               if a["cikarim"] and k != f"{BIRINCIL:.2f}" and np.isfinite(a["p"])}
    A["holm"] = holm(ikincil) if ikincil else {}
    b = A["duzey"][f"{BIRINCIL:.2f}"]
    if not b["cikarim"] or not np.isfinite(b["p"]):
        A["A1"] = "sinanamadi"
    else:
        A["A1"] = "gosterildi" if b["p"] < 0.05 else "gosterilmedi"

    # ---- AP 4.5: kayipla buyume (sabit kume)
    S_grup = duzey_gruplari(hucreler, BIRINCIL)
    S_kos = [k for k in kos_sira if k in {kk for kk, _ in S_grup}]
    S_hucre = [h for h in hucreler if h["kos"] in S_kos and z_at(h["dizi"], BIRINCIL) is not None]

    def r_S(L, haric=None):
        g = {}
        for h in S_hucre:
            if h["kos"] == haric:
                continue
            v = z_at(h["dizi"], L)
            if v is None:
                return NAN, None
            g.setdefault(h["kos"], []).append(v)
        diziler = [np.array(g[k], float) for k in S_kos if k in g]
        return anova(diziler)["r"], diziler

    B = {"K_S": len(S_kos), "kosul": [list(k) for k in S_kos], "n_hucre": len(S_hucre), "r_S": {}}
    for L in (0.05, 0.10, 0.15, 0.20):
        B["r_S"][f"{L:.2f}"] = r_S(L)[0]
    D = B["r_S"]["0.20"] - B["r_S"]["0.10"] if len(S_kos) >= 2 else NAN
    B["D"] = D
    cik = []
    for c in S_kos:
        if len(S_kos) - 1 < 2:
            cik.append(NAN)
            continue
        cik.append(r_S(0.20, c)[0] - r_S(0.10, c)[0])
    B["D_cikarilmis"] = cik
    se, alt, ust = jackknife(D, cik)
    B["D_se"], B["D_aralik"] = se, [alt, ust]
    if len(S_kos) < 6 or not np.isfinite(se):
        B["A2"] = "sinanamadi"
    elif alt > 0:
        B["A2"] = "gosterildi"
    elif ust < 0:
        B["A2"] = "kayipla kuculdu"
    else:
        B["A2"] = "gosterilmedi"
    # ilk uzun testinde (set 0'dan sonraki) kaybi esigi gecmis hucre sayilari
    B["ilk_test_gecmis"] = {f"{L:.2f}": int(sum(1 for h in S_hucre if len(h["dizi"]) > 1 and h["dizi"][1][1] >= L - TOL))
                            for L in (0.05, 0.10, 0.20)}
    # D icin kosul bootstrap'i (betimsel): iki duzey ayni cekilisle
    d20, d10 = r_S(0.20)[1], r_S(0.10)[1]
    B["D_boot"], B["D_boot_atilan"] = [NAN, NAN], 0
    if d20 is not None and d10 is not None and len(S_kos) >= 2:
        rng = np.random.default_rng([TOHUM, 3, m_olcu, 0])
        deg, at = [], 0
        K = len(S_kos)
        for _ in range(N_TEKRAR):
            idx = rng.integers(0, K, K)
            a20, a10 = anova([d20[j] for j in idx]), anova([d10[j] for j in idx])
            if not (a20["sw"] > 0 and a10["sw"] > 0):
                at += 1
                continue
            deg.append(a20["sb"] / a20["sw"] - a10["sb"] / a10["sw"])
        if deg:
            B["D_boot"] = [float(v) for v in np.percentile(deg, [2.5, 97.5])]
        B["D_boot_atilan"] = at
    A["buyume"] = B
    A["A2"] = B["A2"]
    A["A_etiket"] = A_ETIKET[A["A1"]] if A["A1"] == "sinanamadi" else A_ETIKET[A["A1"]][A["A2"]]
    return A


# ---------------------------------------------------------------- AP 5.1: duzey ortalamasi egrisi
def egri_kur(egitim):
    """Donus: {'M', 'f': [f_1..f_M], 'm': [m_1..m_M]}. Egri, m' <= m olan her duzeyde en az iki egitim kosulunun
    en az birer hucresinin ulastigi en buyuk m'ye kadar tanimli."""
    f, mm = [], []
    for lam in LAMBDA:
        deg, kos = [], set()
        for h in egitim:
            v = z_at(h["dizi"], lam)
            if v is not None:
                deg.append(v)
                kos.add(h["kos"])
        if len(kos) < 2:
            break
        f.append(float(np.mean(deg)))
        mm.append(len(deg))
    return {"M": len(f), "f": f, "m": mm}


def egri_tahmin(egri, x):
    """Donus: (f(x), m_p, neden). x <= 0: f = 0. x > lambda_M: tanimsiz ('egri_otesi'). M = 0: 'egri_yok'."""
    M = egri["M"]
    if M == 0:
        return NAN, NAN, "egri_yok"
    if x <= 0:
        return 0.0, float(egri["m"][0]), None
    if x > LAMBDA[M - 1] + 1e-12:
        return NAN, NAN, "egri_otesi"
    if x <= LAMBDA[0] or M == 1:
        return egri["f"][0] * x / LAMBDA[0], float(egri["m"][0]), None
    for j in range(1, M):
        if x <= LAMBDA[j] + 1e-12:
            w = (x - LAMBDA[j - 1]) / (LAMBDA[j] - LAMBDA[j - 1])
            return egri["f"][j - 1] + w * (egri["f"][j] - egri["f"][j - 1]), float(min(egri["m"][j - 1], egri["m"][j])), None
    return NAN, NAN, "egri_otesi"


# ---------------------------------------------------------------- AP 5.3: es hucre tabani
def nokta_tablosu(hucreler):
    """Set 0 disindaki butun noktalar, es hucre tabanindaki k ve delta ile.
    Donus: [{'kos','hucre','set','x','z','k','delta','zo'}]; zo: obur hucrelerin ayni x'teki ortalamasi (k >= 2 ise)."""
    kos_h = {}
    for h in hucreler:
        kos_h.setdefault(h["kos"], []).append(h)
    P = []
    for h in hucreler:
        for (n, x, z) in h["dizi"]:
            if n == 0:
                continue
            k, delta, zo = 1, NAN, NAN
            if x > 0:
                obur = [z_at(o["dizi"], x) for o in kos_h[h["kos"]] if o is not h]
                obur = [v for v in obur if v is not None]
                k = 1 + len(obur)
                if k >= 2:
                    delta = z - (z + sum(obur)) / k
                    zo = sum(obur) / len(obur)
            P.append({"kos": h["kos"], "hucre": h["c"], "e": h["e"], "T": h["T"], "set": n, "x": x, "z": z,
                      "k": k, "delta": delta, "zo": zo})
    return P


def taban(delta, k):
    """sigma_w^2 = sum delta^2 / sum (k-1)/k."""
    payda = float(np.sum((np.asarray(k, float) - 1.0) / np.asarray(k, float)))
    return float(np.sum(np.asarray(delta, float) ** 2)) / payda if payda > 0 else NAN


def F_yuzde(s2):
    """100 sqrt(e^{2 s2} - 2 e^{s2/2} + 1)."""
    if not np.isfinite(s2):
        return NAN
    return 100.0 * math.sqrt(max(math.exp(2.0 * s2) - 2.0 * math.exp(s2 / 2.0) + 1.0, 0.0))


def rmse_yuzde(e):
    e = np.asarray(e, float)
    return 100.0 * math.sqrt(float(np.mean(e ** 2))) if len(e) else NAN


def dilim_olc(noktalar):
    """Bir dilimin ortak kumedeki noktalari (e, delta, k, mp alanlari dolu): RMSE, F, F', Q, Q'."""
    o = {"n": len(noktalar), "rmse": NAN, "F": NAN, "Fd": NAN, "Q": NAN, "Qd": NAN, "sw2": NAN}
    if not noktalar:
        return o
    e = np.array([p["err"] for p in noktalar])
    s2 = taban([p["delta"] for p in noktalar], [p["k"] for p in noktalar])
    o["rmse"], o["sw2"] = rmse_yuzde(e), s2
    o["F"] = F_yuzde(s2)
    s2d = s2 * (1.0 + float(np.mean([1.0 / p["mp"] for p in noktalar]))) if np.isfinite(s2) else NAN
    o["Fd"] = F_yuzde(s2d)
    if o["F"] > 0:
        o["Q"] = o["rmse"] / o["F"]
    if o["Fd"] > 0:
        o["Qd"] = o["rmse"] / o["Fd"]
    return o


# ---------------------------------------------------------------- AP 5.2: B1
def b1(hucreler, P, kosullar):
    """Kosul disarida birakarak tahmin. P: nokta_tablosu (butun veri). kosullar: kullanilan kosullar (sirali).
    Donus: nokta kayitlari (kopya) + 'err', 'mp', 'neden'."""
    cikti = []
    for c in kosullar:
        egri = egri_kur([h for h in hucreler if h["kos"] in kosullar and h["kos"] != c])
        for p in P:
            if p["kos"] != c:
                continue
            f, mp, neden = egri_tahmin(egri, p["x"])
            q = dict(p)
            q["err"] = math.exp(p["z"] - f) - 1.0 if neden is None else NAN
            q["mp"], q["neden"] = mp, neden
            cikti.append(q)
    return cikti


def ortak(noktalar):
    return [p for p in noktalar if np.isfinite(p["err"]) and p["k"] >= 2]


def cozumle_B(hucreler, m_olcu):
    kos_sira = kosul_sirasi(hucreler)
    P = nokta_tablosu(hucreler)
    tam = b1(hucreler, P, kos_sira)
    ort = ortak(tam)
    # her kosul bir kez tumuyle cikarilarak B1 (jackknife icin)
    cik = {c: ortak(b1(hucreler, P, [k for k in kos_sira if k != c])) for c in kos_sira}
    B = {"dilim": {}, "sayim": {
        "nokta": len(tam), "ortak": len(ort),
        "egri_otesi": sum(1 for p in tam if p["neden"] == "egri_otesi"),
        "egri_yok": sum(1 for p in tam if p["neden"] == "egri_yok"),
        "k1_x_pozitif": sum(1 for p in tam if p["k"] == 1 and p["x"] > 0),
        "k1_x_sifir_ya_da_eksi": sum(1 for p in tam if p["x"] <= 0)}}
    for s, ad in enumerate(DILIM_ADI):
        pts = [p for p in ort if dilim_no(p["x"]) == s]
        d = dilim_olc(pts)
        Ks = [c for c in kos_sira if any(p["kos"] == c for p in pts)]
        d["K_s"] = len(Ks)
        lnq = [NAN] * len(Ks)
        for j, c in enumerate(Ks):
            dc = dilim_olc([p for p in cik[c] if dilim_no(p["x"]) == s])
            lnq[j] = math.log(dc["Qd"]) if (np.isfinite(dc["Qd"]) and dc["Qd"] > 0) else NAN
        tamln = math.log(d["Qd"]) if (np.isfinite(d["Qd"]) and d["Qd"] > 0) else NAN
        se, alt, ust = jackknife(tamln, lnq)
        d["lnQd_se"] = se
        d["Qd_aralik"] = [math.exp(alt), math.exp(ust)] if np.isfinite(se) else [NAN, NAN]
        if len(Ks) < 6 or not np.isfinite(se):
            d["karar"] = "yalniz betimsel"
        elif d["Qd_aralik"][0] > 1.0:
            d["karar"] = "asiyor"
        elif d["Qd_aralik"][1] < 1.25:
            d["karar"] = "icinde"
        else:
            d["karar"] = "karar yok"
        # kosul bootstrap'i (betimsel; tahminler yeniden kurulmaz): kosul basina toplamlar
        d["Q_boot"], d["Qd_boot"], d["boot_atilan"] = [NAN, NAN], [NAN, NAN], 0
        if len(Ks) >= 2:
            top = np.array([[sum(p["err"] ** 2 for p in pts if p["kos"] == c),
                             sum(1 for p in pts if p["kos"] == c),
                             sum(p["delta"] ** 2 for p in pts if p["kos"] == c),
                             sum((p["k"] - 1.0) / p["k"] for p in pts if p["kos"] == c),
                             sum(1.0 / p["mp"] for p in pts if p["kos"] == c)] for c in Ks])
            rng = np.random.default_rng([TOHUM, 4, m_olcu, s])
            qs, qds, at = [], [], 0
            for _ in range(N_TEKRAR):
                t = top[rng.integers(0, len(Ks), len(Ks))].sum(axis=0)
                s2 = t[2] / t[3] if t[3] > 0 else NAN
                Fv = F_yuzde(s2)
                if not (np.isfinite(s2) and s2 > 0 and Fv > 0):
                    at += 1
                    continue
                rm = 100.0 * math.sqrt(t[0] / t[1])
                qs.append(rm / Fv)
                qds.append(rm / F_yuzde(s2 * (1.0 + t[4] / t[1])))
            if qs:
                d["Q_boot"] = [float(v) for v in np.percentile(qs, [2.5, 97.5])]
                d["Qd_boot"] = [float(v) for v in np.percentile(qds, [2.5, 97.5])]
            d["boot_atilan"] = at
        # kosul agirlikli RMSE ve kosul basina (AP 5.5 betimsel)
        kb = []
        for c in Ks:
            pc = [p for p in pts if p["kos"] == c]
            dc = dilim_olc(pc)
            kb.append({"kos": list(c), "n": dc["n"], "rmse": dc["rmse"], "Qd": dc["Qd"],
                       "ort_e2": float(np.mean([p["err"] ** 2 for p in pc]))})
        d["kosul"] = kb
        d["rmse_kosul_agirlikli"] = 100.0 * math.sqrt(float(np.mean([k["ort_e2"] for k in kb]))) if kb else NAN
        d["Qd_kosul_agirlikli"] = d["rmse_kosul_agirlikli"] / d["Fd"] if (kb and d["Fd"] > 0) else NAN
        # AP 5.7: iki karsilastirma tabani
        d["rmse_es_hucre"] = rmse_yuzde([math.exp(p["z"] - p["zo"]) - 1.0 for p in pts])
        d["rmse_degisimsiz"] = rmse_yuzde([math.exp(p["z"]) - 1.0 for p in pts])
        B["dilim"][ad] = d
    u = B["dilim"][DILIM_ADI[2]]["karar"]
    B["B_etiket"] = {"asiyor": "yinelendi", "icinde": "celisti"}.get(u, "kararsiz")
    B["_noktalar"] = tam
    # ---- AP 5.6: B2 (betimsel)
    egitim = [h for h in hucreler if h["e"] != "4"]
    egri = egri_kur(egitim)
    b2 = []
    for p in P:
        if p["e"] != "4":
            continue
        f, mp, neden = egri_tahmin(egri, p["x"])
        q = dict(p)
        q["err"] = math.exp(p["z"] - f) - 1.0 if neden is None else NAN
        q["mp"], q["neden"] = mp, neden
        b2.append(q)
    o2 = ortak(b2)
    B["B2"] = {"egri_M": egri["M"], "nokta": len(b2), "ortak": len(o2), "dilim": {}, "kosul": []}
    for s, ad in enumerate(DILIM_ADI):
        d = dilim_olc([p for p in o2 if dilim_no(p["x"]) == s])
        B["B2"]["dilim"][ad] = {k: d[k] for k in ("n", "rmse", "F", "Fd", "Q", "Qd")}
    for c in [k for k in kos_sira if k[0] == "4"]:
        for s, ad in enumerate(DILIM_ADI):
            d = dilim_olc([p for p in o2 if p["kos"] == c and dilim_no(p["x"]) == s])
            B["B2"]["kosul"].append({"kos": list(c), "dilim": ad, **{k: d[k] for k in ("n", "rmse", "F", "Fd", "Q", "Qd")}})
    B["_b2_noktalar"] = b2
    B["_P"] = P
    return B


# ---------------------------------------------------------------- EP 3: direnc olcutlu omur sonu
ESIKLER = [1.25, 1.5]


def x_esik(dizi, theta):
    """EP 3.1. Donus: x_theta ya da None (sansurlu)."""
    lz = math.log(theta)
    zs = []
    for (_, _, z) in dizi:
        zs.append(max(zs[-1], z) if zs else z)
    for j in range(1, len(dizi)):
        if zs[j] >= lz - 1e-12:
            w = (lz - zs[j - 1]) / (zs[j] - zs[j - 1]) if zs[j] > zs[j - 1] else 1.0
            w = min(max(w, 0.0), 1.0)
            return dizi[j - 1][1] + w * (dizi[j][1] - dizi[j - 1][1])
    return None


def cozumle_D(hucreler, m_olcu):
    kos_sira = kosul_sirasi(hucreler)
    tum_egri = egri_kur(hucreler)
    D = {"esik": {}}
    for l, th in enumerate(ESIKLER):
        xt = {(h["e"], h["c"]): x_esik(h["dizi"], th) for h in hucreler}
        enb = {(h["e"], h["c"]): max(x for (_, x, _) in h["dizi"]) for h in hucreler}
        g_tum = {}
        for h in hucreler:
            g_tum.setdefault(h["kos"], []).append(xt[(h["e"], h["c"])])
        giren = [c for c in kos_sira if sum(v is not None for v in g_tum[c]) >= 2]
        diziler = [np.array([v for v in g_tum[c] if v is not None], float) for c in giren]
        sansurlu = [enb[k] for k, v in xt.items() if v is None]
        d = {"K": len(giren), "ulasan": int(sum(v is not None for v in xt.values())), "sansurlu": len(sansurlu),
             "sansurlu_enb_x_ortanca": float(np.median(sansurlu)) if sansurlu else NAN,
             "sansurlu_enb_x_enb": float(max(sansurlu)) if sansurlu else NAN,
             "kosul": [{"kos": list(c), "n": int(len(v)), "ort": float(v.mean()),
                        "sansurlu": int(sum(x is None for x in g_tum[c]))} for c, v in zip(giren, diziler)],
             "hucre": [{"e": h["e"], "c": h["c"], "x_esik": xt[(h["e"], h["c"])], "enb_x": enb[(h["e"], h["c"])]}
                       for h in hucreler]}
        a = anova(diziler)
        d["sd_kosul"] = a["sb"] if d["K"] >= 2 else NAN
        d["sd_es_hucre"] = a["sw"] if d["K"] >= 2 else NAN
        d["oran"] = a["r"]
        d["ort_enk"] = min((k["ort"] for k in d["kosul"]), default=NAN)
        d["ort_enb"] = max((k["ort"] for k in d["kosul"]), default=NAN)
        d["F"], d["p"] = perm_p(diziler, np.random.default_rng([TOHUM, 5, m_olcu, l])) if d["K"] >= 4 else (NAN, NAN)
        # yalniz butun hucreleri ulasan kosullar (betimsel)
        tam_k = [c for c in giren if all(v is not None for v in g_tum[c])]
        d["K_tam"] = len(tam_k)
        d["p_tam"] = perm_p([np.array(g_tum[c], float) for c in tam_k],
                            np.random.default_rng([TOHUM, 6, m_olcu, l]))[1] if len(tam_k) >= 4 else NAN
        # olcutlerin sirasi
        d["sira"] = {}
        for L in (0.20, 0.30):
            once_R = sum(1 for k in d["kosul"] if k["ort"] <= L)
            ulasmayan = [c for c in kos_sira if c not in giren]
            kap = sum(1 for c in ulasmayan
                      if sum(1 for h in hucreler if h["kos"] == c and z_at(h["dizi"], L) is not None) >= 2)
            d["sira"][f"{L:.2f}"] = {"direnc_once": once_R, "kapasite_once": d["K"] - once_R,
                                     "kapasiteye_ulasti_dirence_ulasmadi": kap}
        # tek egrinin esigi
        lz, esik = math.log(th), None
        onceki = (0.0, 0.0)
        for m in range(tum_egri["M"]):
            if tum_egri["f"][m] >= lz:
                x0, f0 = onceki
                esik = x0 + (lz - f0) / (tum_egri["f"][m] - f0) * (LAMBDA[m] - x0)
                break
            onceki = (LAMBDA[m], tum_egri["f"][m])
        d["tek_egri_esigi"] = esik
        D["esik"][str(th)] = d
    K15, K125 = D["esik"]["1.5"]["K"], D["esik"]["1.25"]["K"]
    D["birincil"] = "1.5" if K15 >= 4 else ("1.25" if K125 >= 4 else None)
    if D["birincil"] is None or not np.isfinite(D["esik"][D["birincil"]]["p"]):
        D["D1"] = "sinanamadi"
    else:
        D["D1"] = "gosterildi" if D["esik"][D["birincil"]]["p"] < 0.05 else "gosterilmedi"
    D["D1_etiket"] = "uyumlu" if D["D1"] == "gosterildi" else "kararsiz"   # EP 5
    return D
