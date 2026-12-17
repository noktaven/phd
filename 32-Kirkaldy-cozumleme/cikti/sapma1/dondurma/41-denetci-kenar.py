"""Denetci, sapma 1: duzeltilmis dinlenme ornegi kuralinin (betik/sapma1/kirk_veri.py, test_cozumle) sinir durumlari.
Kod ice aktarilir, degistirilmez; girdiler elle kurulur. Kullanim: python kenar_sapma1.py <32-... klasoru>
"""
import importlib.util
import os
import sys

import numpy as np

KOK = sys.argv[1]


def yukle(ad, yol):
    spec = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


yeni = yukle("kv_yeni", os.path.join(KOK, "betik", "sapma1", "kirk_veri.py"))
ilk = yukle("kv_ilk", os.path.join(KOK, "betik", "kirk_veri.py"))
Y, HATA = [], 0


def den(ad, ok, ek=""):
    global HATA
    HATA += 0 if ok else 1
    Y.append(f"{'BEKLENDIGI GIBI' if ok else 'BEKLENMEYEN   '} | {ad}" + (f" | {ek}" if ek else ""))


I_P, C = -2500.0, 4865.0
REL = [round(0.1 * j, 1) for j in range(121)] + [float(j) for j in range(13, 289)]


def dv(k, rel):
    return 0.05 + 0.001 * k + 0.01 * rel


def kur(once=None, bastan=None):
    """once: {k: [(t0'dan kac s once, gerilim farki (dinlenme gerilimine gore, V; None = nan), akim mA), ...]} dosya sirasiyla.
    Varsayilan: [(0.2, 0.0, 1.0)]. Eski dinlenme ornekleri t0 - 60 ... t0 - 10 s'de, gerilimi vd - 0,001 V, akimi 1 mA.
    bastan: 1. darbeden once yalniz bu kayitlar (eski ornekler yok)."""
    once = once or {}
    t, v, i = [], [], []
    for k in range(1, 26):
        t0, vd = 1000.0 * k, 4.2 - 0.03 * k
        if not (k == 1 and bastan is not None):
            for geri in (60, 50, 40, 30, 20, 10):
                t.append(t0 - geri); v.append(vd - 0.001); i.append(1.0)
        for (once_s, dV, akim) in (bastan if (k == 1 and bastan is not None) else once.get(k, [(0.2, 0.0, 1.0)])):
            t.append(t0 - once_s); v.append(float("nan") if dV is None else vd + dV); i.append(akim)
        for rel in REL:
            t.append(t0 + rel); v.append(vd - (DV_OZEL[k](rel) if k in DV_OZEL else dv(k, rel))); i.append(I_P)
        t.append(t0 + 288.1); v.append(vd - 0.02); i.append(1.0)
    return np.array(t), np.array(v), np.array(i), np.full(len(t), 25.0)


DV_OZEL = {}   # {k: goreli zamandan gerilim dususune islev}; ikinci tur (ek kosul) icin


def R_bek(k, tau, i_d=1.0, v_kayma=0.0):
    return (dv(k, tau) + v_kayma) / ((i_d - I_P) / 1000.0)


durum = {
    2: [(0.2, 0.0, 1.0), (0.002, -0.052, 0.0)],                        # bir gecis kaydi (gerilimi darbenin ilk ornegininki)
    3: [(0.2, 0.0, 1.0), (0.004, -0.05, 0.0), (0.002, -0.07, 0.0)],    # iki gecis kaydi
    4: [(0.2, 0.0, 1.0), (0.002, -0.07, -100.0)],                      # gecis kaydi akimsiz degil
    5: [(0.05, 0.0, 1.0)],                                             # dinlenme ornegi tam 0,05 s once
    6: [(0.049, 0.0, 1.0)],                                            # 0,049 s once: atlanir, eski ornek alinir
    7: [(0.2, None, 1.0), (0.002, -0.07, 0.0)],                        # dinlenme orneginde gerilim yok
    8: [(0.2, 0.0, 1.0), (0.002, None, 0.0)],                          # gecis kaydinda gerilim yok
    9: [(-3.0, 0.0, 1.0)],                                             # son ornek t0'dan 3 s SONRA (zaman geri gidiyor)
    10: [(0.2, 0.0, 0.0), (0.002, -0.07, 0.0)],                        # dinlenme akimi 0 (gercek verideki gibi)
    11: [(0.122, 0.0, 0.0), (0.002, -0.07, 0.0)],                      # gercek verideki en kucuk aralik
}
o = yeni.test_cozumle(*kur(durum), C)
oi = ilk.test_cozumle(*kur(durum), C)
R, N, G = o["R"]["1s"], o["Rneden"]["1s"], None
yak = lambda a, b: abs(a - b) / b < 1e-9
den("1. gecis kaydi yok: ilk kodla ayni direnc", yak(R[0], R_bek(1, 1.0)) and yak(oi["R"]["1s"][0], R_bek(1, 1.0)))
den("2. bir gecis kaydi: dinlenme gerilimi ve dinlenme akimi (1 mA) kullaniliyor; ilk kod dusuk direnc veriyor",
    yak(R[1], R_bek(2, 1.0)) and oi["R"]["1s"][1] < 0.2 * R[1], f"yeni {R[1] * 1000:.3f}, ilk {oi['R']['1s'][1] * 1000:.3f} mOhm")
den("3. iki gecis kaydi: ikisi de atlaniyor", yak(R[2], R_bek(3, 1.0)))
den("4. gecis kaydi akimsiz degil -> 'dinlenme_ornegi'", N[3] == "dinlenme_ornegi" and not o["v_sonlu_1s"][3])
sec5 = "0,05 s'deki ornek" if yak(R[4], R_bek(5, 1.0)) else ("eski ornek" if yak(R[4], R_bek(5, 1.0, v_kayma=-0.001)) else "baska")
den("5. dinlenme ornegi tam 0,05 s once: 'en az 0,05 s' kuralina gore bu ornek secilmeli", sec5 == "0,05 s'deki ornek", "secilen: " + sec5)
den("6. 0,049 s onceki ornek atlaniyor, eski dinlenme ornegi (t0 - 10 s) aliniyor", yak(R[5], R_bek(6, 1.0, v_kayma=-0.001)))
den("7. dinlenme orneginde gerilim sonlu degil -> 'gerilim', O4'te sayilmaz", N[6] == "gerilim" and not o["v_sonlu_1s"][6])
den("8. gecis kaydinda gerilim sonlu degil -> etkisi yok", yak(R[7], R_bek(8, 1.0)) and bool(o["v_sonlu_1s"][7]))
den("9. son ornegin zamani t0'dan sonra (eksi adim): eski ornege gidiliyor, direnc 'eksi_adim'", N[8] == "eksi_adim", str(N[8]))
den("10. dinlenme akimi 0: I_d = 0", yak(R[9], R_bek(10, 1.0, i_d=0.0)))
den("11. dinlenme ornegi 0,122 s once: seciliyor", yak(R[10], R_bek(11, 1.0, i_d=0.0)))
den("12. 0,1 s ve 10 s olculeri ayni dinlenme ornegini kullaniyor", yak(o["R"]["01s"][1], R_bek(2, 0.1)) and yak(o["R"]["10s"][1], R_bek(2, 10.0)))
den("13. sayimlar: gecis kaydi atlanan darbe ve en cok kayit", (o["gecis_kaydi_darbe"], o["gecis_kaydi_enb"]) == (9, 2),
    f"darbe {o['gecis_kaydi_darbe']}, en cok {o['gecis_kaydi_enb']}")
s13, s14 = 1 - 2400 / C, 1 - 2600 / C
w = (s13 - 0.5) / (s13 - s14)
den("14. R50 (13. ve 14. darbe olagan) elle", yak(o["R50"]["1s"], (1 - w) * R_bek(13, 1.0) + w * R_bek(14, 1.0)))
# darbe bulma, sure, tamlik, SOC, (i)/(ii), yuk: iki kodda ayni
ayni = (o["k_anma"] == oi["k_anma"] and np.array_equal(o["tam"], oi["tam"]) and np.array_equal(o["q_ic"], oi["q_ic"])
        and np.array_equal(o["s"], oi["s"], equal_nan=True) and o["bozuk_i"] == oi["bozuk_i"] and o["bozuk_ii"] == oi["bozuk_ii"]
        and o["eksi_yerler"] == oi["eksi_yerler"] and o["Q_fark"] == oi["Q_fark"] or (np.isnan(o["Q_fark"]) and np.isnan(oi["Q_fark"])))
den("15. gecis kayitli dizide darbe sayisi, k, tamlik, darbe ici yuk, SOC, (i)/(ii), eksi adim yeri: ilk kodla ayni", bool(ayni) and o["n_darbe"] == oi["n_darbe"] == 25)
# dosyanin basi
o1 = yeni.test_cozumle(*kur(bastan=[]), C)
den("16. dosya 1. darbeyle basliyor (a = 0) -> 'dinlenme_ornegi', hata yok", o1["gecerli"] and o1["Rneden"]["1s"][0] == "dinlenme_ornegi" and np.isfinite(o1["R50"]["1s"]))
o2 = yeni.test_cozumle(*kur(bastan=[(0.002, -0.07, 0.0)]), C)
den("17. 1. darbeden once yalniz gecis kaydi var (0,05 s onceki ornek yok) -> 'dinlenme_ornegi', atlanan sayilmaz",
    o2["Rneden"]["1s"][0] == "dinlenme_ornegi" and o2["gecis_kaydi_darbe"] == 0)
o3 = yeni.test_cozumle(*kur(bastan=[(0.2, 0.0, 1.0), (0.002, -0.07, 0.0)]), C)
den("18. dosyanin ilk iki satiri dinlenme ornegi ve gecis kaydi -> direnc tanimli", yak(o3["R"]["1s"][0], R_bek(1, 1.0)))
# esik taramasi: gercek verideki araliklarla (gecis 0,002 s; dinlenme ornegi 0,122-0,306 s once) her esik ayni ornegi seciyor mu
tum = {k: [(0.122 + 0.008 * k, 0.0, 0.0), (0.002, -0.07, 0.0)] if k % 2 else [(0.128 + 0.007 * k, 0.0, 0.0)] for k in range(1, 26)}
dizi = kur(tum)
sonuc = {}
for esik in (0.0021, 0.005, 0.02, 0.05, 0.1, 0.1219):
    yeni.DINLENME_ARA = esik
    sonuc[esik] = yeni.test_cozumle(*dizi, C)["R"]["1s"].copy()
yeni.DINLENME_ARA = 0.05
den("19. esik 0,0021-0,1219 s arasinda (gercek verideki araliklarla kurulmus dizide) 25 darbenin direnci bit bit ayni",
    all(np.array_equal(sonuc[0.05], v_) for v_ in sonuc.values()) and all(yak(sonuc[0.05][k - 1], R_bek(k, 1.0, i_d=0.0)) for k in range(1, 26)))
# ---------------------------------------------------------------- ikinci tur: ek kosul (V(t*) >= V(t0) ise direnc tanimsiz)
den("20. ek kosul acik yuklendi (ortam degiskeni yokken)", yeni.EK_KOSUL is True)
os.environ["KIRK_EK_KOSULSUZ"] = "1"
kosulsuz = yukle("kv_kosulsuz", os.path.join(KOK, "betik", "sapma1", "kirk_veri.py"))
del os.environ["KIRK_EK_KOSULSUZ"]
den("21. KIRK_EK_KOSULSUZ=1 ile yuklenen modulde ek kosul kapali", kosulsuz.EK_KOSUL is False)
DV_OZEL.update({
    2: lambda r: 0.06 if r <= 1.0 else 0.06 + 0.001 * r,                 # 0,1 s ve 1 s'de gerilim t0'dakine tam esit; 10 s'de dusuk
    3: lambda r: 0.40 - 0.02 * r if r <= 1.2 else 0.41,                  # ilk saniyede yukseliyor; 10 s'de t0'dakinden dusuk
    4: lambda r: float("nan") if r == 0.0 else dv(4, r),                 # darbenin ilk orneginde gerilim sonlu degil
    5: lambda r: 0.06 if r == 0.0 else 0.06 + 1e-6,                      # 1 mikrovolt dusuk
})
dz = kur()
oe, ok_ = yeni.test_cozumle(*dz, C), kosulsuz.test_cozumle(*dz, C)
N1, N10, N01 = oe["Rneden"]["1s"], oe["Rneden"]["10s"], oe["Rneden"]["01s"]
den("22. V(t*) = V(t0) (tam esit): 0,1 s ve 1 s 'gerilim_dusmuyor'; 10 s tanimli",
    N01[1] == N1[1] == "gerilim_dusmuyor" and N10[1] is None and yak(oe["R"]["10s"][1], (0.06 + 0.01) / 2.501))
den("23. ilk saniyede yukselen gerilim: 0,1 s ve 1 s tanimsiz; 10 s tanimli (buyuk direncle)",
    N01[2] == N1[2] == "gerilim_dusmuyor" and yak(oe["R"]["10s"][2], 0.41 / 2.501), f"R(10 s) = {oe['R']['10s'][2] * 1000:.1f} mOhm")
den("24. darbenin ilk orneginde gerilim sonlu degil: ek kosulla uc surede 'gerilim_dusmuyor', ek kosulsuz tanimli (kural metninde yazmiyor)",
    N01[3] == N1[3] == N10[3] == "gerilim_dusmuyor" and np.isfinite(ok_["R"]["1s"][3]), f"ek kosullu: {N1[3]}; ek kosulsuz R = {ok_['R']['1s'][3] * 1000:.2f} mOhm")
den("25. gerilim 1 mikrovolt dusuk: tanimli", N1[4] is None and np.isfinite(oe["R"]["1s"][4]))
den("26. ek kosulsuz modulde 2. ve 3. darbe tanimli; obur darbelerde iki modul bit bit ayni",
    yak(ok_["R"]["1s"][1], 0.06 / 2.501) and yak(ok_["R"]["1s"][2], 0.38 / 2.501)
    and all(np.array_equal(np.delete(oe["R"][ad], [1, 2, 3]), np.delete(ok_["R"][ad], [1, 2, 3]), equal_nan=True) for ad in yeni.TAU))
den("27. ek kosul O4'un sayimini (v_sonlu_1s), tamligi, SOC'yi ve k'yi degistirmiyor",
    np.array_equal(oe["v_sonlu_1s"], ok_["v_sonlu_1s"]) and bool(oe["v_sonlu_1s"][1]) and np.array_equal(oe["tam"], ok_["tam"])
    and np.array_equal(oe["s"], ok_["s"]) and oe["k_anma"] == ok_["k_anma"])
DV_OZEL.clear()
Y.append("")
Y.append(f"toplam {len(Y) - 1}; beklenmeyen {HATA}")
open(os.path.join(KOK, "denetim", "sapma1", "kenar_sapma1.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
print("\n".join(Y))
