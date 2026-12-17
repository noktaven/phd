"""Ikinci calisma: stres etkenli model (ek plan, EP 2. bolum).

Girdi: kirk_ist.nokta_tablosu() ciktisi P (set 0 disindaki butun noktalar; sira: kosul, hucre, set) ve hucre listesi.
Bu modul ekrana ya da dosyaya hicbir sey yazmaz.
"""
import itertools
import math
import warnings

import numpy as np
from scipy import stats
from scipy.optimize import least_squares

import kirk_ist as ki

NAN = float("nan")
H100 = {"1": 0.0, "2,2": 0.0, "3": 1.0, "4": 1.0, "5": 1.0}   # EP 2.1: ust sinir %100 SOC
D0 = {"1": 1.0, "2,2": 0.0, "3": 0.0, "4": 1.0, "5": 1.0}     # EP 2.1: alt sinir %0 SOC
MODELLER = {"M0": [], "M1": ["u"], "M2": ["u", "h100", "d0"], "M3": ["u", "e1", "e22", "e3", "e4"]}   # EP 2.2
BASLANGIC = [(2.0, math.log(0.07), 0.0), (1.0, math.log(0.02), 0.0), (4.0, math.log(0.2), 0.0),
             (2.0, math.log(0.07), 0.05)]                      # EP 2.3
YAKALANAN = (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError)
RG = 8.314


def u_deg(T):
    return 1000.0 * (1.0 / 298.15 - 1.0 / (T + 273.15))


def f_ed(a, ell, d, x):
    s = np.exp(ell)
    return a * (x - s * (1.0 - np.exp(-x / s))) - d * (1.0 - np.exp(-x / 0.01))


class Model:
    def __init__(self, P):
        self.P = P
        self.n = len(P)
        self.x = np.array([p["x"] for p in P], float)
        self.z = np.array([p["z"] for p in P], float)
        self.k = np.array([p["k"] for p in P], int)
        self.delta = np.array([p["delta"] for p in P], float)
        self.kos = [p["kos"] for p in P]
        self.dilim = np.array([ki.dilim_no(v) for v in self.x], int)
        e = [p["e"] for p in P]
        self.kov = {
            "u": np.array([u_deg(p["T"]) for p in P]),
            "h100": np.array([H100[v] for v in e]), "d0": np.array([D0[v] for v in e]),
            "e1": np.array([float(v == "1") for v in e]), "e22": np.array([float(v == "2,2") for v in e]),
            "e3": np.array([float(v == "3") for v in e]), "e4": np.array([float(v == "4") for v in e]),
        }
        self.onbellek = {}
        self.tani = {m: {"uydurma": 0, "tanimsiz": 0, "atilan_baslangic": 0, "max_nfev": 0, "maliyet_orani_1001": 0}
                     for m in MODELLER}

    def maske(self, kosullar):
        ks = set(kosullar)
        return np.array([k in ks for k in self.kos], bool)

    def tahmin(self, model, th, m):
        g = np.zeros(int(m.sum()))
        for j, ad in enumerate(MODELLER[model]):
            g = g + th[3 + j] * self.kov[ad][m]
        return f_ed(th[0], th[1], th[2], self.x[m]) * np.exp(g)

    def uydur(self, model, kosullar):
        """EP 2.3. Donus: parametre vektoru ya da None (tanimsiz). Ayni (model, kosul kumesi) bir kez uydurulur."""
        anahtar = (model, frozenset(kosullar))
        if anahtar in self.onbellek:
            return self.onbellek[anahtar]
        m = self.maske(kosullar)
        z = self.z[m]
        ng = len(MODELLER[model])
        t = self.tani[model]
        t["uydurma"] += 1
        sonuc = None
        if len(z) >= 3 + ng:
            en_iyi, maliyetler = None, []
            for b in BASLANGIC:
                th0 = np.array(list(b) + [0.0] * ng, float)
                r0 = self.tahmin(model, th0, m) - z
                if len(r0) != len(z):
                    raise RuntimeError("artik uzunlugu nokta sayisina esit degil")
                if not np.all(np.isfinite(r0)):
                    t["atilan_baslangic"] += 1
                    continue
                try:
                    r = least_squares(lambda th: self.tahmin(model, th, m) - z, th0, method="trf", x_scale="jac",
                                      max_nfev=4000)
                except YAKALANAN:
                    t["atilan_baslangic"] += 1
                    continue
                if not np.all(np.isfinite(r.fun)):
                    t["atilan_baslangic"] += 1
                    continue
                maliyetler.append(float(r.cost))
                if en_iyi is None or r.cost < en_iyi.cost:
                    en_iyi = r
            if en_iyi is not None:
                sonuc = np.array(en_iyi.x, float)
                if en_iyi.status == 0:
                    t["max_nfev"] += 1
                if min(maliyetler) > 0 and max(maliyetler) / min(maliyetler) > 1.001:
                    t["maliyet_orani_1001"] += 1
        if sonuc is None:
            t["tanimsiz"] += 1
        self.onbellek[anahtar] = sonuc
        return sonuc

    def disarida(self, model, kosullar, katlar):
        """katlar: disarida tutulan kosul kumeleri. Donus: tahmin (n; kat disinda nan), tanimli (butun katlar),
        egitim_enb_x (n; noktanin katindaki egitim noktalarinin en buyuk x'i)."""
        tah = np.full(self.n, NAN)
        enb = np.full(self.n, NAN)
        tanimli = True
        for kat in katlar:
            egitim = [k for k in kosullar if k not in kat]
            th = self.uydur(model, egitim)
            mt = self.maske(kat)
            enb[mt] = float(np.max(self.x[self.maske(egitim)])) if egitim else NAN
            if th is None:
                tanimli = False
                continue
            tah[mt] = self.tahmin(model, th, mt)
        return tah, tanimli, enb

    def puan(self, tah, tanimli, kume):
        """EP 2.4: dilim RMSE'leri ve S. kume: ortak kume maskesi. Tanimsizlik kurallari EP 2.4'teki gibi."""
        rm = [NAN, NAN, NAN]
        if not tanimli:
            return rm, NAN
        with np.errstate(over="ignore", invalid="ignore"):
            e = np.exp(self.z - tah) - 1.0
        if not np.all(np.isfinite(e[kume])):
            return rm, NAN
        for s in range(3):
            ms = kume & (self.dilim == s)
            if ms.any():
                rm[s] = 100.0 * math.sqrt(float(np.mean(e[ms] ** 2)))
        S = float(np.mean(rm)) if all(np.isfinite(v) for v in rm) else NAN
        return rm, S


def _ln_oran(a, b):
    return math.log(a / b) if (np.isfinite(a) and np.isfinite(b) and a > 0 and b > 0) else NAN


def cozumle_C(hucreler, P, b1_noktalar, b2_noktalar):
    kos_sira = ki.kosul_sirasi(hucreler)
    M = Model(P)
    C = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        C = _cozumle_C(M, hucreler, kos_sira, b1_noktalar, b2_noktalar)
    C["tani"] = M.tani
    return C


def _cozumle_C(M, hucreler, kos_sira, b1_noktalar, b2_noktalar):
    C = {}
    tekli = [{c} for c in kos_sira]
    kume = M.maske(kos_sira) & (M.k >= 2)                       # ortak kume (EP 2.4)
    # ---- ana tur: kosul disarida birakarak, M0-M3
    ana = {}
    for model in MODELLER:
        tah, tanimli, enb = M.disarida(model, kos_sira, tekli)
        rm, S = M.puan(tah, tanimli, kume)
        ana[model] = {"tah": tah, "tanimli": tanimli, "enb": enb, "rmse": rm, "S": S}
    lam = _ln_oran(ana["M2"]["S"], ana["M0"]["S"])
    # ---- jackknife: her kosul tumuyle cikarilir, kalan 14 kosulla bastan
    lam_cik, disa_jk = [], []
    for c in kos_sira:
        kalan = [k for k in kos_sira if k != c]
        kume_c = M.maske(kalan) & (M.k >= 2)
        S_c = {}
        for model in ("M0", "M2"):
            tah, tanimli, enb = M.disarida(model, kalan, [{k} for k in kalan])
            S_c[model] = M.puan(tah, tanimli, kume_c)[1]
            if model == "M0":
                disa_jk.append([int(np.sum(kume_c & (M.dilim == s) & (M.x > enb))) for s in range(3)])
        lam_cik.append(_ln_oran(S_c["M2"], S_c["M0"]))
    se, alt, ust = ki.jackknife(lam, lam_cik)
    if not np.isfinite(se):
        karar = "sinanamadi"
    elif ust < 0:
        karar = "model tek egriden iyi"
    elif alt > 0:
        karar = "model tek egriden kotu"
    else:
        karar = "karar yok"
    C["C1"] = {"Lambda": lam, "se": se, "aralik": [alt, ust], "karar": karar, "Lambda_cikarilmis": lam_cik,
               "etiket": {"model tek egriden iyi": "yinelendi", "model tek egriden kotu": "celisti"}.get(karar, "kararsiz"),
               "n_ortak": int(kume.sum()), "n_ortak_dilim": [int(np.sum(kume & (M.dilim == s))) for s in range(3)]}
    # ---- betimsel 1: dilim RMSE, S, taban, kosul basina
    F_s = []
    for s in range(3):
        ms = kume & (M.dilim == s)
        F_s.append(ki.F_yuzde(ki.taban(M.delta[ms], M.k[ms])) if ms.any() else NAN)
    bet = {"F": F_s, "model": {}}
    for model in MODELLER:
        a = ana[model]
        with np.errstate(over="ignore", invalid="ignore"):
            e = np.exp(M.z - a["tah"]) - 1.0
        kb = []
        for c in kos_sira:
            mc = kume & M.maske([c])
            kb.append({"kos": list(c), "n": int(mc.sum()),
                       "rmse": 100.0 * math.sqrt(float(np.mean(e[mc] ** 2))) if (mc.any() and np.all(np.isfinite(e[mc]))) else NAN})
        bet["model"][model] = {"rmse": a["rmse"], "S": a["S"], "tanimli": bool(a["tanimli"]),
                               "rmse_bolu_F": [a["rmse"][s] / F_s[s] if (np.isfinite(F_s[s]) and F_s[s] > 0) else NAN for s in range(3)],
                               "kosul": kb}
    C["betimsel"] = bet
    # ---- betimsel 2: kayip ekseninde disa uzatma
    disa = kume & (M.x > ana["M0"]["enb"])
    kume2 = kume & ~disa
    rm0, S0 = M.puan(ana["M0"]["tah"], ana["M0"]["tanimli"], kume2)
    rm2, S2 = M.puan(ana["M2"]["tah"], ana["M2"]["tanimli"], kume2)
    C["disa_uzatma"] = {"ana_tur_dilim": [int(np.sum(disa & (M.dilim == s))) for s in range(3)],
                        "jackknife_dilim": disa_jk, "S_M0": S0, "S_M2": S2, "Lambda": _ln_oran(S2, S0),
                        "rmse_M0": rm0, "rmse_M2": rm2}
    # ---- betimsel 3: kosul basina d_c ve isaret degistirme sinamasi (butun isaret dizileri)
    dc = []
    for k0, k2 in zip(bet["model"]["M0"]["kosul"], bet["model"]["M2"]["kosul"]):
        if k0["n"] >= 1:
            dc.append(_ln_oran(k2["rmse"], k0["rmse"]))
    isaret = {"K_d": len(dc), "d_c": dc, "eksi_sayisi": NAN, "ortanca": NAN, "p": NAN}
    if dc and all(np.isfinite(v) for v in dc):
        d = np.array(dc)
        goz = float(d.mean())
        say = sum(1 for s in itertools.product((1.0, -1.0), repeat=len(d)) if float(np.mean(d * np.array(s))) <= goz + 1e-12)
        isaret.update(eksi_sayisi=int(np.sum(d < 0)), ortanca=float(np.median(d)), p=say / 2 ** len(d))
    C["isaret_sinamasi"] = isaret
    # ---- betimsel 4: sicaklik disarida birakarak
    sic = sorted({c[1] for c in kos_sira})
    katlar_T = [{c for c in kos_sira if c[1] == T} for T in sic]
    C["sicaklik_disarida"] = {"sicaklik": sic, "model": {}}
    for model in MODELLER:
        tah, tanimli, _ = M.disarida(model, kos_sira, katlar_T)
        rm, S = M.puan(tah, tanimli, kume)
        C["sicaklik_disarida"]["model"][model] = {"rmse": rm, "S": S}
    C["sicaklik_disarida"]["M2_katsayi"] = [_katsayi(M.uydur("M2", [k for k in kos_sira if k not in kat]), "M2")
                                            for kat in katlar_T]
    # ---- betimsel 5: butun veriye uydurma
    tum = M.maske(kos_sira)
    C["tum_veri"] = {}
    for model in MODELLER:
        th = M.uydur(model, kos_sira)
        kay = {"katsayi": _katsayi(th, model), "rmse": NAN, "n": int(tum.sum())}
        if th is not None:
            with np.errstate(over="ignore", invalid="ignore"):
                e = np.exp(M.z[tum] - M.tahmin(model, th, tum)) - 1.0
            kay["rmse"] = 100.0 * math.sqrt(float(np.mean(e ** 2))) if np.all(np.isfinite(e)) else NAN
        C["tum_veri"][model] = kay
    # ---- betimsel 6: B1 egrisi, M0, M2; C1 ortak kumesi ile B1 ortak kumesinin kesisimi
    b1 = {(p["kos"], p["hucre"], p["set"]): p["err"] for p in b1_noktalar if np.isfinite(p["err"]) and p["k"] >= 2}
    kes = np.array([(M.kos[j], M.P[j]["hucre"], M.P[j]["set"]) in b1 for j in range(M.n)], bool) & kume
    eb1 = np.array([b1.get((M.kos[j], M.P[j]["hucre"], M.P[j]["set"]), NAN) for j in range(M.n)])
    C["kesisim_B1"] = {"n_dilim": [int(np.sum(kes & (M.dilim == s))) for s in range(3)],
                       "rmse_B1": [ki.rmse_yuzde(eb1[kes & (M.dilim == s)]) for s in range(3)],
                       "rmse_M0": M.puan(ana["M0"]["tah"], ana["M0"]["tanimli"], kes)[0],
                       "rmse_M2": M.puan(ana["M2"]["tah"], ana["M2"]["tanimli"], kes)[0]}
    # ---- C2: katsayilarin isareti (EP 2.5)
    th_tum = M.uydur("M2", kos_sira)
    cik = [M.uydur("M2", [k for k in kos_sira if k != c]) for c in kos_sira]
    C2 = {"katsayi": {}, "tum_veri": _katsayi(th_tum, "M2")}
    tamam = th_tum is not None and all(v is not None for v in cik)
    t14 = float(stats.t.ppf(0.975, len(kos_sira) - 1))
    for j, ad in enumerate(("beta_T", "beta_V", "beta_D")):
        kay = {"deger": NAN, "se": NAN, "aralik": [NAN, NAN], "okuma": "sinanamadi"}
        if tamam:
            deger = float(th_tum[3 + j])
            se, alt, ust = ki.jackknife(deger, [float(v[3 + j]) for v in cik])
            kay.update(deger=deger, se=se, aralik=[alt, ust])
            if np.isfinite(se):
                kay["okuma"] = "arti" if alt > 0 else ("eksi" if ust < 0 else "sifirdan ayrilamadi")
        C2["katsayi"][ad] = kay
    C2["t"] = t14

    def carpan(kay, olcek):
        if not np.isfinite(kay["se"]):
            return {"deger": NAN, "aralik": [NAN, NAN]}
        uc = sorted([math.exp(kay["aralik"][0] * olcek), math.exp(kay["aralik"][1] * olcek)])
        return {"deger": math.exp(kay["deger"] * olcek), "aralik": uc}

    C2["carpan"] = {"T10": carpan(C2["katsayi"]["beta_T"], u_deg(10)), "T40": carpan(C2["katsayi"]["beta_T"], u_deg(40)),
                    "V": carpan(C2["katsayi"]["beta_V"], 1.0), "D": carpan(C2["katsayi"]["beta_D"], 1.0)}
    bT = C2["katsayi"]["beta_T"]
    C2["Ea_J_mol"] = {"deger": 1000.0 * bT["deger"] * RG, "aralik": [1000.0 * v * RG for v in bT["aralik"]]}
    C2["etiket"] = {ad: {"arti": "ayni yonde", "eksi": "ters yonde"}.get(C2["katsayi"][ad]["okuma"], "kararsiz")
                    for ad in ("beta_T", "beta_V")}
    C2["deney_disarida_M2"] = [{"deney": e, "katsayi": _katsayi(M.uydur("M2", [k for k in kos_sira if k[0] != e]), "M2")}
                               for e in sorted({k[0] for k in kos_sira}, key=lambda v: ["1", "2,2", "3", "4", "5"].index(v))]
    C["C2"] = C2
    # ---- EP 2.7: sabit akimli kosullardan surus profiline (betimsel)
    C["surus"] = _surus(M, hucreler, kos_sira, b2_noktalar)
    return C


def _katsayi(th, model):
    if th is None:
        return None
    o = {"a": float(th[0]), "s": float(math.exp(th[1])), "d": float(th[2])}
    for j, ad in enumerate(MODELLER[model]):
        o[ad] = float(th[3 + j])
    return o


def _surus(M, hucreler, kos_sira, b2_noktalar):
    egitim = [k for k in kos_sira if k[0] != "4"]
    sinama = [k for k in kos_sira if k[0] == "4"]
    ms = M.maske(sinama)
    o = {"n_nokta": int(ms.sum())}
    tah = {}
    for model in ("M0", "M2"):
        th = M.uydur(model, egitim)
        t = np.full(M.n, NAN)
        if th is not None:
            t[ms] = M.tahmin(model, th, ms)
        tah[model] = t
    # deney 5'in ayni sicakliktaki kosulu
    d5 = np.full(M.n, NAN)
    kat = np.zeros(M.n, int)
    for j in np.flatnonzero(ms):
        p = M.P[j]
        if p["x"] <= 0:
            continue
        deg = [ki.z_at(h["dizi"], p["x"]) for h in hucreler if h["e"] == "5" and h["T"] == p["T"]]
        deg = [v for v in deg if v is not None]
        kat[j] = len(deg)
        if deg:
            d5[j] = sum(deg) / len(deg)
    tah["deney5"] = d5
    b2 = {(p["kos"], p["hucre"], p["set"]): p["err"] for p in b2_noktalar if np.isfinite(p["err"]) and p["k"] >= 2}
    anah = [(M.kos[j], M.P[j]["hucre"], M.P[j]["set"]) for j in range(M.n)]
    eb2 = np.array([b2.get(a, NAN) for a in anah])
    in_b2 = np.array([a in b2 for a in anah], bool)
    a_kume = ms & (M.k >= 2)
    b_kume = a_kume & np.isfinite(d5)

    def olc(kume, adlar, b2_de=False):
        with np.errstate(over="ignore", invalid="ignore"):
            hata = {ad: np.exp(M.z - tah[ad]) - 1.0 for ad in adlar}
        if b2_de:
            hata["B2_egrisi"] = eb2
        cik = {"n_dilim": [int(np.sum(kume & (M.dilim == s))) for s in range(3)], "rmse": {}, "F": [], "kosul": []}
        for s in range(3):
            m_ = kume & (M.dilim == s)
            cik["F"].append(ki.F_yuzde(ki.taban(M.delta[m_], M.k[m_])) if m_.any() else NAN)
        for ad, e in hata.items():
            cik["rmse"][ad] = [(ki.rmse_yuzde(e[kume & (M.dilim == s)]) if np.all(np.isfinite(e[kume & (M.dilim == s)])) else NAN)
                               for s in range(3)]
        for c in sinama:
            mc = kume & M.maske([c])
            cik["kosul"].append({"kos": list(c), "n": int(mc.sum()),
                                 "rmse": {ad: (ki.rmse_yuzde(e[mc]) if np.all(np.isfinite(e[mc])) else NAN) for ad, e in hata.items()}})
        return cik

    o["a"] = olc(a_kume, ["M0", "M2"])
    o["b"] = olc(b_kume, ["M0", "M2", "deney5"])
    o["a_kesisim_B2"] = olc(a_kume & in_b2, ["M0", "M2"], b2_de=True)
    o["b_kesisim_B2"] = olc(b_kume & in_b2, ["M0", "M2", "deney5"], b2_de=True)
    o["b_katki_hucre_sayisi"] = {str(v): int(np.sum(kat[b_kume] == v)) for v in sorted(set(kat[b_kume].tolist()))}
    o["a_da_b_de_degil_dilim"] = [int(np.sum(a_kume & ~b_kume & (M.dilim == s))) for s in range(3)]
    o["uydurma_tanimli"] = {m_: bool(np.all(np.isfinite(tah[m_][ms]))) for m_ in ("M0", "M2")}
    return o
