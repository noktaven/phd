"""Denetci: sahte sinamada olmayan kenar durumlari. Kod ice aktarilir (degistirilmez); girdiler elle kurulur.
Kullanim: python kenar_durumlari.py <32-... klasoru>
"""
import io
import json
import math
import os
import sys
import zipfile

import numpy as np

KOK = sys.argv[1]
sys.path.insert(0, os.path.join(KOK, "betik"))
import kirk_ist as ki      # noqa: E402
import kirk_model as km    # noqa: E402
import kirk_veri as kv     # noqa: E402

Y = []
HATA = 0


def den(ad, ok, ek=""):
    global HATA
    HATA += 0 if ok else 1
    Y.append(f"{'BEKLENDIGI GIBI' if ok else 'BEKLENMEYEN   '} | {ad}" + (f" | {ek}" if ek else ""))


I_P, I_R = -2500.0, 1.0


def dv(k, rel):
    """darbe k (1 tabanli), darbe ici goreli zaman: gerilim dususu (V); her ornekte farkli (rampa)"""
    return 0.05 + 0.001 * k + 0.01 * rel


def R_bek(k, rel):
    return dv(k, rel) / ((I_R - I_P) / 1000.0)


def kur(ozel=None, once=None, arada=None, son_dinlenme=True, basta_dinlenme=True, n_darbe=25, i_darbe=I_P):
    """ozel: {k: {'rel': [...], 'v_nan_rel': [...], 'd_nan': bool, 'i_d': akim, 'geri_once': s}}
    once: 1. darbeden onceki kesimler [(akim mA, sure s)]; arada: {k: [(akim, sure)]} k. darbeden sonraki dinlenmede."""
    ozel, arada = ozel or {}, arada or {}
    t, v, i = [], [], []
    tt = 0.0

    def dinlen(sure, vd):
        nonlocal tt
        for j in range(int(sure / 10)):
            t.append(tt + 10.0 * j); v.append(vd); i.append(I_R)
        tt += sure

    def kesim(akim, sure, vd):
        nonlocal tt
        for j in range(int(sure) + 1):
            t.append(tt + j); v.append(vd); i.append(akim)
        tt += sure + 1.0
        dinlen(20.0, vd)

    if basta_dinlenme:
        dinlen(30.0, 4.2)
    for akim, sure in (once or []):
        kesim(akim, sure, 4.2)
    for k in range(1, n_darbe + 1):
        o = ozel.get(k, {})
        vd = 4.2 - 0.03 * k
        if basta_dinlenme or k > 1:
            t.append(tt); v.append(float("nan") if o.get("d_nan") else vd); i.append(o.get("i_d", I_R))
        t0 = tt + 0.002 - o.get("geri_once", 0.0)
        rels = o.get("rel", [round(0.1 * j, 1) for j in range(121)] + [float(j) for j in range(13, 289)])
        for rel in rels:
            t.append(t0 + rel)
            v.append(float("nan") if rel in o.get("v_nan_rel", []) else vd - dv(k, rel))
            i.append(i_darbe)
        tt = t0 + rels[-1]
        if k < n_darbe or son_dinlenme:
            tt += 0.1
            dinlen(60.0, vd)
        for akim, sure in arada.get(k, []):
            kesim(akim, sure, vd)
    return np.array(t), np.array(v), np.array(i), np.full(len(t), 25.0)


C = 4865.0
# ---------------------------------------------------------------- 1. t* secimi (rampa gerilim), R50, yuk
o = kv.test_cozumle(*kur(), C)
ok = o["gecerli"] and o["k_anma"] == 13
for ad, tau in (("01s", 0.1), ("1s", 1.0), ("10s", 10.0)):
    fark = max(abs(o["R"][ad][k - 1] - R_bek(k, tau)) / R_bek(k, tau) for k in range(1, 26))
    den(f"1. t* secimi {ad}: 25 darbede R = tam o ornegin direnci (rampa)", fark < 1e-9, f"en buyuk goreli fark {fark:.1e}")
s13, s14 = 1 - 2400 / C, 1 - 2600 / C
w = (s13 - 0.5) / (s13 - s14)
bek = (1 - w) * R_bek(13, 1.0) + w * R_bek(14, 1.0)
den("1. R50 (1 s), elle", ok and abs(o["R50"]["1s"] - bek) / bek < 1e-9, f"kod {o['R50']['1s']:.9f} elle {bek:.9f}")
den("1. darbe ici yuk ~200 mAh, hepsi tam", bool(np.all(o["tam"])) and abs(o["q_ic"][0] - 200.0) < 0.01, f"q_1 = {o['q_ic'][0]:.4f}")

# ---------------------------------------------------------------- 2. esitlik ve tolerans siniri
taban = [round(0.1 * j, 1) for j in range(121)] + [float(j) for j in range(13, 289)]
esit = [r for r in taban if r not in (0.9, 1.0, 1.1)] + [0.95, 1.05]
sinir = [r for r in taban if r not in (0.9, 1.0)] + [1.05]
disari = [r for r in taban if r not in (0.9, 1.0, 1.1)] + [1.0501]
o = kv.test_cozumle(*kur({3: {"rel": sorted(esit)}, 4: {"rel": sorted(sinir)}, 5: {"rel": sorted(disari)}}), C)
r3 = o["R"]["1s"][2]
den("2. esitlikte onceki ornek (0,95 s ile 1,05 s esit uzaklikta; beklenen 0,95 s)",
    abs(r3 - R_bek(3, 0.95)) / r3 < 1e-9,
    "secilen: " + ("0,95 s" if abs(r3 - R_bek(3, 0.95)) / r3 < 1e-9 else ("1,05 s" if abs(r3 - R_bek(3, 1.05)) / r3 < 1e-9 else "baska")))
den("2. tolerans siniri: yalniz 1,05 s ornegi var -> kabul", abs(o["R"]["1s"][3] - R_bek(4, 1.05)) / R_bek(4, 1.05) < 1e-9)
den("2. tolerans disi: en yakin 1,0501 s -> nokta_yok", o["Rneden"]["1s"][4] == "nokta_yok" and not np.isfinite(o["R"]["1s"][4]))
# esitlik, cesitli t0 degerlerinde: kayan nokta hangi ornegi sectiriyor?
sec = {"onceki": 0, "sonraki": 0}
for t0 in [0.002 + 7.3 * j for j in range(200)]:
    tt = np.array([t0 - 0.002, t0, t0 + 0.95, t0 + 1.05, t0 + 2.0])
    fark = np.abs(tt[1:] - (t0 + 1.0))
    sec["onceki" if int(np.argmin(fark)) == 1 else "sonraki"] += 1
den("2b. ondalik olarak esit uzaklikta iki ornek, 200 farkli t0: hep onceki seciliyor mu", sec["sonraki"] == 0, json.dumps(sec))

# ---------------------------------------------------------------- 3. gerilim, dinlenme ornegi, dosya ucu
o = kv.test_cozumle(*kur({6: {"d_nan": True}, 7: {"v_nan_rel": [0.5, 2.0]}, 8: {"i_d": 48.65}, 9: {"i_d": 48.7},
                          10: {"geri_once": 5.0}}), C)
den("3. dinlenme orneginde gerilim sonlu degil -> 'gerilim' (uc sure)", all(o["Rneden"][a][5] == "gerilim" for a in kv.TAU))
den("3. t* disindaki orneklerde gerilim sonlu degil -> R tanimli", all(np.isfinite(o["R"][a][6]) for a in kv.TAU))
den("3. dinlenme ornegi |I| = C/100 (48,65 mA) -> akimsiz sayilir", np.isfinite(o["R"]["1s"][7]))
den("3. dinlenme ornegi |I| = 48,7 mA -> 'dinlenme_ornegi'", o["Rneden"]["1s"][8] == "dinlenme_ornegi")
den("3. dinlenme ornegi ile darbe arasinda eksi adim -> R 'eksi_adim', sure tanimli",
    o["Rneden"]["1s"][9] == "eksi_adim" and bool(o["sure_tanimli"][9]) and o["eksi_adim"] == 1, "; ".join(o["eksi_yerler"]))
o = kv.test_cozumle(*kur(son_dinlenme=False), C)
den("3. 25. darbe dosyanin son satirinda bitiyor -> gecerli, 25. darbe tam", o["gecerli"] and bool(o["tam"][24]) and np.isfinite(o["R50"]["1s"]))
o = kv.test_cozumle(*kur(basta_dinlenme=False), C)
den("3. dosya 1. darbenin ilk ornegiyle basliyor (a = 0) -> 1. darbe 'dinlenme_ornegi', R50 tanimli",
    o["gecerli"] and o["Rneden"]["1s"][0] == "dinlenme_ornegi" and np.isfinite(o["R50"]["1s"]))
o = kv.test_cozumle(*kur(i_darbe=-4865.0), C)
den("3. 25 darbe 1C -> 'baskin_grup'", (not o["gecerli"]) and o["neden"] == "baskin_grup")
o = kv.test_cozumle(*kur(n_darbe=26), C)
den("3. 26 darbe -> 'darbe_sayisi'", (not o["gecerli"]) and o["neden"] == "darbe_sayisi")

# ---------------------------------------------------------------- 4. (i) ve (ii) sinirlari
# kesim: akim sabit, sure s -> yuk = |akim| * sure / 3600 mAh (sure + 1 ornek, 1 s aralik)
def bozuk(once=None, arada=None):
    o_ = kv.test_cozumle(*kur(once=once, arada=arada), C)
    return o_["gecerli"], o_["bozuk_i"], o_["bozuk_ii"], o_["R50neden"]["1s"]


q20 = (-600.0, 120.0)     # 20,0 mAh eksi, 0,123C (baskin grup disi)
q199 = (-600.0, 119.0)    # 19,83 mAh
sarj = (1459.5, 100.0)    # arti
den("4. (i) sarj yok, 20,0 mAh eksi kesim -> (i)", bozuk(once=[q20]) == (True, True, False, "soc_bozuk"), str(bozuk(once=[q20])))
den("4. (i) sarj yok, 19,8 mAh eksi kesim -> yok", bozuk(once=[q199])[1:3] == (False, False))
den("4. (i) eksi 100 mAh, sonra sarj -> yok", bozuk(once=[(-600.0, 600.0), sarj])[1:3] == (False, False))
den("4. (i) sarj, sonra eksi 100 mAh -> (i)", bozuk(once=[sarj, (-600.0, 600.0)])[1:3] == (True, False))
den("4. (i) 1. darbeden once arti 40 mAh kesim -> yok", bozuk(once=[sarj])[1:3] == (False, False))
den("4. (ii) 5. darbeden sonra arti 20,0 mAh -> (ii)", bozuk(arada={5: [(600.0, 120.0)]})[1:3] == (False, True))
den("4. (ii) 5. darbeden sonra eksi 20,0 mAh (0,12C) -> (ii)", bozuk(arada={5: [q20]})[1:3] == (False, True))
den("4. (ii) 13. darbeden (k) sonra, 14.'den (k+1) once -> (ii)", bozuk(arada={13: [(600.0, 120.0)]})[1:3] == (False, True))
den("4. (ii) 14. darbeden (k+1) sonra -> yok, R50 tanimli", bozuk(arada={14: [(600.0, 120.0)]})[1:4] == (False, False, None))
den("4. (ii) 5. darbeden sonra 19,8 mAh -> yok", bozuk(arada={5: [(600.0, 119.0)]})[1:3] == (False, False))

# ---------------------------------------------------------------- 5. okuma: parcalar, sonlu olmayan satirlar, ozet
tmp = os.path.join(KOK, "denetim", "cikti", "kenar_zip")
os.makedirs(tmp, exist_ok=True)
zy = os.path.join(tmp, "Expt 1 - X.zip")
bas = "Time (s),Voltage (V),Current (mA),Charge (mA.h),Temperature (degC)\n"
with zipfile.ZipFile(zy, "w") as z:
    kok_ = "Expt 1 - X/Processed Timeseries Data/GITT Voltage Curves/cell A/Expt 1 - cell A - RPT0 - 25-pulse GITT 0.5C discharge data"
    z.writestr(kok_ + ".csv", bas + "1,4.0,0,0,25\n2,4.0,0,0,25\nnan,4.0,0,0,25\n3,4.0,inf,0,25\n4,,0,0,25\n5,4.0,abc,0,25\n")
    z.writestr(kok_ + " (part 2).csv", bas + "20,4.0,0,0,25\n")
    z.writestr(kok_ + " (part 10).csv", bas + "100,4.0,0,0,25\n")
    z.writestr(kok_ + " (part 3, after fix).csv", bas + "30,4.0,0,0,25\n")
    oz = "Expt 1 - X/Summary Data/Performance Summary/Expt 1 - cell {} (10degC) - Processed Data.csv"
    z.writestr(oz.format("A"), "Ageing Sets,C/10 Capacity [mA h]\n0,4800\n1,4700\n,4650\n2,4600\n")
    z.writestr(oz.format("B"), "Ageing Sets,C/10 Capacity [mA h]\n1,4800\n2,4700\n")
    z.writestr(oz.format("J"), "Ageing Sets,C/10 Capacity [mA h]\n0,\n1,4700\n2,inf\n")
env = kv.envanter(tmp)
uy = env["gitt"][("1", "A", 0)]
t, v, i, s, npar = kv.gitt_oku(zy, uy)
den("5. parcalar parca numarasiyla (1, 2, 3, 10) birlesiyor; zamani/akimi sonlu olmayan 3 satir atiliyor; bos gerilimli satir kaliyor",
    npar == 4 and t.tolist() == [1.0, 2.0, 4.0, 20.0, 30.0, 100.0] and np.isnan(v[2]), f"t = {t.tolist()}")
den("5. ad sirasiyla (AP 2'nin sozu) siralansaydi sira farkli olurdu",
    [u for _, u in sorted(uy)] != sorted(u for _, u in uy), "ad sirasi: " + " < ".join(os.path.basename(u)[-22:] for u in sorted(u for _, u in uy)))
oa, ob, oj = (kv.ozet_oku(zy, env["ozet"][("1", c)][0]) for c in "ABJ")
den("5. ozet: seti bos satir atilir, 0,1,2 gecerli", oa["gecerli"] and oa["n_set"] == 3 and oa["atilan_satir"] == 1 and oa["C"][2] == 4600.0)
den("5. ozet: set 1'den basliyor -> gecersiz", not ob["gecerli"])
den("5. ozet: C_0 bos, C_2 inf -> gecerli ama C nan (x tanimsiz)", oj["gecerli"] and math.isnan(oj["C"][0]) and math.isnan(oj["C"][2]))

# ---------------------------------------------------------------- 6. egrinin ucu, duzey kurali, es hucre tabani
eg = {"M": 2, "f": [0.1, 0.2], "m": [5, 3]}
den("6. egri: x = lambda_2 -> f_2, m_p = min(5,3)", ki.egri_tahmin(eg, ki.LAMBDA[1]) == (0.2, 3.0, None), str(ki.egri_tahmin(eg, ki.LAMBDA[1])))
den("6. egri: x = lambda_2 + 1e-7 -> egri_otesi", ki.egri_tahmin(eg, ki.LAMBDA[1] + 1e-7)[2] == "egri_otesi")
_e1 = ki.egri_tahmin(eg, 0.025)
den("6. egri: x = lambda_1 -> f_1, m_1", abs(_e1[0] - 0.1) < 1e-15 and _e1[1:] == (5.0, None), str(_e1))
den("6. egri: x <= 0 -> 0", ki.egri_tahmin(eg, -0.01)[0] == 0.0 and ki.egri_tahmin(eg, 0.0)[0] == 0.0)
den("6. egri: M = 0 -> egri_yok", ki.egri_tahmin({"M": 0, "f": [], "m": []}, 0.01)[2] == "egri_yok")
eg1 = {"M": 1, "f": [0.1], "m": [5]}
den("6. egri: M = 1, x = lambda_1 + 5e-13 (1e-12 pay icinde) -> tahmin verilmeli (not 8)", ki.egri_tahmin(eg1, 0.025 + 5e-13)[2] is None,
    str(ki.egri_tahmin(eg1, 0.025 + 5e-13)))
dz = [(0, 0.0, 0.0), (2, 0.1, 0.5), (4, 0.2, 1.0), (6, 0.15, 0.8), (8, 0.3, 2.0)]
den("6. z(L): x_{j+1} = L tam esit -> w = 1", ki.z_at(dz, 0.1) == 0.5 and ki.z_at(dz, 0.2) == 1.0)
den("6. z(L): ilk cift (x geri gitse de)", abs(ki.z_at(dz, 0.25) - (0.8 + (0.25 - 0.15) / 0.15 * 1.2)) < 1e-12 and ki.z_at(dz, 0.31) is None and ki.z_at(dz, 0.0) is None)
# iki kosul, elle: egitimde tek kosul kalirsa egri yok (M = 0)
H = [{"e": "1", "c": "A", "T": 10, "kos": ("1", 10), "dizi": [(0, 0.0, 0.0), (2, 0.1, 0.10), (4, 0.2, 0.30)]},
     {"e": "1", "c": "B", "T": 10, "kos": ("1", 10), "dizi": [(0, 0.0, 0.0), (2, 0.1, 0.14), (4, 0.2, 0.34)]},
     {"e": "3", "c": "A", "T": 10, "kos": ("3", 10), "dizi": [(0, 0.0, 0.0), (2, 0.1, 0.20), (4, 0.2, 0.50)]},
     {"e": "3", "c": "B", "T": 10, "kos": ("3", 10), "dizi": [(0, 0.0, 0.0), (2, 0.1, 0.22), (4, 0.2, 0.46)]}]
P = ki.nokta_tablosu(H)
p0 = P[0]
den("6. es hucre tabani elle: 1/A set 2: k = 2, delta = 0,10 - 0,12 = -0,02", p0["k"] == 2 and abs(p0["delta"] + 0.02) < 1e-12)
try:
    B = ki.cozumle_B(H, 0)
    den("6. iki kosullu veri: her katta egri tek kosuldan -> M = 0, butun tahminler tanimsiz, hata yok",
        B["sayim"]["egri_yok"] == len(P) and B["sayim"]["ortak"] == 0 and B["dilim"]["x<=0.10"]["karar"] == "yalniz betimsel")
except Exception as ex:
    den("6. iki kosullu veri: cozumle_B", False, type(ex).__name__)

# ---------------------------------------------------------------- 7. tanimsiz uydurma ve cikti yolu
import cozumle as cz  # noqa: E402

S_ = json.load(open(os.path.join(KOK, "cikti", "sahte_temiz", "sonuc.json"), encoding="utf-8"))
import csv  # noqa: E402
rows = [r for r in csv.DictReader(open(os.path.join(KOK, "cikti", "sahte_temiz", "nokta_tablosu.csv"), encoding="utf-8")) if r["olcu"] == "ana"]
hc = {}
for r in rows:
    hc.setdefault((r["deney"], r["hucre"], int(r["sicaklik"])), []).append((int(r["set"]), float(r["x"]), float(r["z"])))
HT = [{"e": e, "c": c, "T": T, "kos": (e, T), "dizi": d} for (e, c, T), d in hc.items()]
HT.sort(key=lambda h: (kv.KOSULLAR.index(h["kos"]), h["c"]))
Bt = ki.cozumle_B(HT, 0)
asil = km.least_squares


def hep_hata(*a, **k):
    raise ValueError("gizli")


sayac = {"n": 0}


def bazen_hata(*a, **k):
    sayac["n"] += 1
    if sayac["n"] % 7 == 0:
        raise np.linalg.LinAlgError("gizli")
    return asil(*a, **k)


for ad, sahte in (("butun baslangiclar atiliyor", hep_hata), ("her 7. cagri LinAlgError", bazen_hata)):
    km.least_squares = sahte
    try:
        Ct = km.cozumle_C(HT, Bt["_P"], Bt["_noktalar"], Bt["_b2_noktalar"])
        R = {"A": ki.cozumle_A(HT, 0), "B": {k: v for k, v in Bt.items() if not k.startswith("_")}, "C": Ct, "D": ki.cozumle_D(HT, 0)}
        St = cz.temizle({"olcu": {o_: R for o_, _ in cz.OLCULER}, "sayim": S_["sayim"]})
        json.dumps(St, allow_nan=False)
        cz.metin_ozeti(St)
        den(f"7. {ad}: cozumle_C, JSON ve metin ozeti hatasiz", True,
            f"C1 {Ct['C1']['karar']}; beta_T {Ct['C2']['katsayi']['beta_T']['okuma']}; tani M2 {Ct['tani']['M2']}")
    except Exception as ex:
        den(f"7. {ad}: cozumle_C, JSON ve metin ozeti hatasiz", False, f"{type(ex).__name__}")
km.least_squares = asil
# F sonsuz -> metin ozeti
Hs = [dict(h, dizi=list(h["dizi"])) for h in H]
Hs[1]["dizi"] = Hs[0]["dizi"]
Hs[3]["dizi"] = Hs[2]["dizi"]
A_ = ki.cozumle_A(Hs, 0)
den("7. es hucreleri ozdes iki kosul: F sonsuz, p tanimli (not 4)", math.isinf(A_["duzey"]["0.10"]["F_perm"]) and 0 < A_["duzey"]["0.10"]["p"] <= 1,
    f"F {A_['duzey']['0.10']['F_perm']}, p {A_['duzey']['0.10']['p']:.4f}")
try:
    cz.g(cz.temizle(float("inf")))
    den("7. sonsuz F'nin metin ozetine yazilmasi (g(temizle(inf)))", True)
except Exception as ex:
    den("7. sonsuz F'nin metin ozetine yazilmasi (g(temizle(inf)))", False, f"{type(ex).__name__}: calistirma 'cikti' bolumunde hatayla durur")

# ---------------------------------------------------------------- 8. ikinci tur: duzeltmelerin denetimi
import copy  # noqa: E402
import shutil  # noqa: E402

import pandas as pd  # noqa: E402

# 8a. A_ETIKET: AP 9 tablosunun sekiz hucresi ve "sinanamadi" kurali (tablo plandan elle yazildi)
AP9 = {("gosterildi", "gosterildi"): "yinelendi",
       ("gosterildi", "kayipla kuculdu"): "celisti (buyume yonu); fark gosterildi",
       ("gosterildi", "gosterilmedi"): "kismen: fark gosterildi, buyume gosterilmedi",
       ("gosterildi", "sinanamadi"): "kismen: fark gosterildi, buyume sinanamadi",
       ("gosterilmedi", "gosterildi"): "kismen: buyume gosterildi, %20'de fark gosterilmedi",
       ("gosterilmedi", "kayipla kuculdu"): "celisti (buyume yonu)",
       ("gosterilmedi", "gosterilmedi"): "kararsiz",
       ("gosterilmedi", "sinanamadi"): "kararsiz; buyume sinanamadi"}
ok = (all(ki.A_ETIKET[a1][a2] == v for (a1, a2), v in AP9.items()) and ki.A_ETIKET["sinanamadi"] == "sinanamadi"
      and set(ki.A_ETIKET) == {"sinanamadi", "gosterildi", "gosterilmedi"}
      and all(len(ki.A_ETIKET[k]) == 4 for k in ("gosterildi", "gosterilmedi")))
den("8a. A_ETIKET = AP 9 tablosu (8 hucre) ve A1 sinanamadi -> sinanamadi", ok)
D_ = ki.cozumle_D(Hs, 0)
den("8a. iki kosullu veri (K < 4): A1, A2, A_etiket = sinanamadi; D1 sinanamadi -> kararsiz",
    (A_["A1"], A_["A2"], A_["A_etiket"]) == ("sinanamadi",) * 3 and (D_["D1"], D_["D1_etiket"]) == ("sinanamadi", "kararsiz"))

# 8b. karar_sil(): yalniz karar/etiket dizgeleri ve Holm degisir; hicbir sayi ya da aralik degismez
Cg = km.cozumle_C(HT, Bt["_P"], Bt["_noktalar"], Bt["_b2_noktalar"])
R0 = cz.temizle({"A": ki.cozumle_A(HT, 0), "B": {k: v for k, v in Bt.items() if not k.startswith("_")}, "C": Cg, "D": ki.cozumle_D(HT, 0)})
R1 = copy.deepcopy(R0)
cz.karar_sil(R1)


def farklar(a, b, yol=""):
    if isinstance(a, dict) and isinstance(b, dict):
        o = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                o.append((f"{yol}/{k}", a.get(k), b.get(k)))
            else:
                o += farklar(a[k], b[k], f"{yol}/{k}")
        return o
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [f for j, (x, y) in enumerate(zip(a, b)) for f in farklar(x, y, f"{yol}[{j}]")]
    return [] if a == b else [(yol, a, b)]


fk = farklar(R0, R1)
izinli = ({"/A/A1", "/A/A2", "/A/A_etiket", "/A/buyume/A2", "/B/B_etiket", "/C/C1/karar", "/C/C1/etiket", "/D/D1", "/D/D1_etiket"}
          | {f"/B/dilim/{ad}/karar" for ad in ki.DILIM_ADI} | {f"/C/C2/katsayi/{b}/okuma" for b in ("beta_T", "beta_V", "beta_D")}
          | {f"/C/C2/etiket/{b}" for b in ("beta_T", "beta_V")})
holm_f = [f for f in fk if f[0].startswith("/A/holm/")]
oburu = [f for f in fk if not f[0].startswith("/A/holm/")]
den("8b. karar_sil: degisen alanlar yalniz karar/etiket dizgeleri (17) ve Holm; yeni deger 'karar verilmez'; eski degerlerin hepsi dizge",
    {f[0] for f in oburu} == izinli and all(f[2] == cz.KV and isinstance(f[1], str) for f in oburu) and R1["A"]["holm"] == {}
    and all(f[2] is None for f in holm_f),
    f"degisen alan {len(oburu)}, silinen Holm p'si {len(holm_f)}; izinli kume disinda: {sorted({f[0] for f in oburu} - izinli)}")
St2 = {"olcu": {"ana": R0, "S1": R1, "S2": R1, "S3": R1}, "sayim": S_["sayim"]}
mt = cz.metin_ozeti(St2)
ana_blok = mt[:mt.index(next(l for l in mt if l.startswith("=== OLCU: S1")))]
s_blok = mt[len(ana_blok):]
yasak = ("gosterildi", "gosterilmedi", "asiyor", "yinelendi", "kararsiz", "uyumlu", "Holm p=", "ayni yonde", "karar yok", "sifirdan")
den("8b. metin ozeti: ana olcude karar dizgeleri duruyor, S bloklarinda karar/Holm yok",
    any("Soru A etiketi (AP 9): kismen" in l for l in ana_blok) and any("Holm p=" in l for l in ana_blok)
    and not any(k in l for l in s_blok for k in yasak))
den("8b. saklanan sonuc.json: ana olcude kararlar var, S1-S3'te 'karar verilmez' ve Holm bos",
    S_["olcu"]["ana"]["A"]["A1"] == "gosterildi" and len(S_["olcu"]["ana"]["A"]["holm"]) == 4
    and all(S_["olcu"][o_]["A"]["A1"] == cz.KV and S_["olcu"][o_]["A"]["holm"] == {} and S_["olcu"][o_]["D"]["D1"] == cz.KV
            for o_ in ("S1", "S2", "S3")))


# 8c. gitt_oku(): cagrilabilir usecols, liste usecols ile ayni dizileri veriyor mu
def liste_oku(zyol, uyeler):
    par = []
    with zipfile.ZipFile(zyol) as z:
        for _, u in sorted(uyeler):
            with z.open(u) as f:
                par.append(pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"),
                                       usecols=[kv.ZAMAN, kv.GERILIM, kv.AKIM, kv.SICAKLIK], index_col=False, float_precision="round_trip"))
    df = pd.concat(par, ignore_index=True)
    a = [pd.to_numeric(df[c], errors="coerce").to_numpy(float) for c in (kv.ZAMAN, kv.GERILIM, kv.AKIM, kv.SICAKLIK)]
    m = np.isfinite(a[0]) & np.isfinite(a[2])
    return [x[m] for x in a]


esit, sayi = True, 0
for klasor, anahtarlar in (("sahte_temiz", [("4", "G", 0), ("4", "F", 2), ("1", "A", 0), ("5", "G", 2)]),
                           ("sahte_bozuk", [("4", "D", 4), ("5", "E", 2)])):
    env_ = kv.envanter(os.path.join(KOK, "veri", klasor))
    for an in anahtarlar:
        yeni = kv.gitt_oku(env_["zip"][an[0]], env_["gitt"][an])
        eski = liste_oku(env_["zip"][an[0]], env_["gitt"][an])
        esit = esit and all(np.array_equal(x, y, equal_nan=True) for x, y in zip(yeni[:4], eski))
        sayi += len(yeni[0])
den("8c. gitt_oku (cagrilabilir usecols) = liste usecols ile okuma; 6 dosya (fazla alanli, iki parcali, bos gerilimli dahil), bit bit", esit, f"{sayi} satir")
zy2 = os.path.join(tmp, "Expt 3 - Y.zip")
uy2 = "Expt 3 - Y/Processed Timeseries Data/GITT Voltage Curves/cell A/Expt 3 - cell A - RPT{} - 25-pulse GITT 0.5C discharge data.csv"
tt_, vv_, ii_, _ = kur()
with zipfile.ZipFile(zy2, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr(uy2.format(0), "Time (s),Voltage (V),Current (mA),Charge (mA.h)\n"
               + "\n".join(f"{a!r},{b!r},{c!r},0" for a, b, c in zip(tt_.tolist(), vv_.tolist(), ii_.tolist())) + "\n")
    z.writestr(uy2.format(2), "Time (s),Current (mA),Charge (mA.h),Temperature (degC)\n1,0,0,25\n2,0,0,25\n")
_, o_s = kv._isci((("3", "A", 0), zy2, [(1, uy2.format(0))], C))
_, o_v = kv._isci((("3", "A", 2), zy2, [(1, uy2.format(2))], C))
den("8c. sicaklik sutunu olmayan dosya: test okunur, R50 ayni, sicaklik nan",
    bool(o_s.get("gecerli")) and abs(o_s["R50"]["1s"] - bek) / bek < 1e-9 and math.isnan(o_s["sic_ortanca"]))
den("8c. gerilim sutunu olmayan dosya: okuma_hatasi, tur KeyError", o_v.get("neden") == "okuma_hatasi" and o_v.get("hata_turu") == "KeyError", str(o_v))

# 8d. O1: dosya adindaki sicaklik tabloyu tutmuyorsa kalir (sahte_temiz kopyasinda 2,2/A: 10 -> 25 degC)
import bicim_on_denetim as bo  # noqa: E402
vs = os.path.join(KOK, "denetim", "cikti", "veri_sicaklik")
shutil.rmtree(vs, ignore_errors=True)
os.makedirs(vs)
for ad in os.listdir(os.path.join(KOK, "veri", "sahte_temiz")):
    kay = os.path.join(KOK, "veri", "sahte_temiz", ad)
    if not ad.endswith(".zip"):
        continue
    if not ad.startswith("Expt 2,2"):
        shutil.copyfile(kay, os.path.join(vs, ad))
        continue
    with zipfile.ZipFile(kay) as zi, zipfile.ZipFile(os.path.join(vs, ad), "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zo:
        for inf in zi.infolist():
            zo.writestr(inf.filename.replace("cell A (10degC)", "cell A (25degC)"), zi.read(inf.filename))
sat, hepsi = bo.calistir(vs, 1)
o1 = next(l for l in sat if l.strip().startswith("O1"))
den("8d. O1: bir hucrenin dosya adindaki sicaklik yanlis -> O1 KALDI, 39/40, tutmayan 1; obur maddeler gecer",
    "O1 KALDI" in o1 and "gecen hucre 39/40" in o1 and "sicakligi tabloyu tutmayan hucre 1" in o1 and sat[-1] == "SONUC: KALDI (O1)", sat[-1])

Y.append("")
Y.append(f"toplam {len(Y) - 1}; beklenmeyen {HATA}")
open(os.path.join(KOK, "denetim", "kenar_durumlari.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
print("\n".join(Y))
