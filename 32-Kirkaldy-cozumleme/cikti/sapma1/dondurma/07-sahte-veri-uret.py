"""Sahte veri ureteci (adim 32). Gercek veriye dokunmaz; kirk_veri.py ve cozumle.py'yi icermez.

Gercek verinin dosya duzeninde (26-.../cikti/veri_yapisi.md) bes deneyin sahte zip'lerini uretir ve
tasarimdan hesaplanan beklenen degerleri beklenen.json'a yazar.

Kullanim: python sahte_veri_uret.py <cikti klasoru> temiz|bozuk
  temiz: bicim on denetiminin butun maddeleri gecmeli (iki testte zararsiz eksi zaman adimi dahil).
  bozuk: temiz + ekilmis bozukluklar; beklenen KALDI sayilari beklenen.json'da.
"""
import json
import math
import os
import sys
import zipfile

import numpy as np

C_NOM = 4865.0
I_DARBE = -2500.0   # mA; 0,5C sinifi (0,514C)
I_DINLENME = 1.0    # mA; akimsiz ornek (|I| <= C/100) ama sifir degil: I_d'nin kullanildigi sinanir
SURE = 288.0        # s; 200 mAh / 2,5 A
DINLENME = 60.0
ZS_BASLIK = "Time (s),Voltage (V),Current (mA),Charge (mA.h),Temperature (degC)"
OZET_BASLIK = ("Ageing Sets,Ageing Cycles,Age set start date,Age set end date,RPT start date,Days of degradation,"
               "Age set av. temperature [°C],Charge Throughput [A h],Energy Throughput [W h],C/10 Capacity [mA h],"
               "C/2 Capacity [mA h],0.1s Resistance [Ohms],Cell Capacity [mA h],PE Capacity [mA h],NE Capacity [mA h],"
               "NE_Gr Capacity [mA h],NE_Si Capacity [mA h],Electrode Offset [mA h],SoH,LAM PE,LAM NE_tot,LAM NE_Gr,"
               "LAM NE_Si,LLI,PE_lo,NE_lo,PE_hi,NE_hi,Gr_frac,RMSE of OCV-fitting [V]")
UZUN_AD = {"1": "Expt 1 - Si-based Degradation", "2,2": "Expt 2,2 - C-based Degradation 2",
           "3": "Expt 3 - Cathode Degradation and Li-Plating", "4": "Expt 4 - Drive Cycle Aging (Control)",
           "5": "Expt 5 - Standard Cycle Aging (Control)"}
# (deney, hucre) -> (sicaklik, set sayisi N: RPT 0..N). Set sayilari gercek verideki gibi (veri_yapisi.md 2. bolum).
HUCRE = {}
for _c, _T, _N in [("A", 10, 14), ("B", 10, 14), ("J", 10, 10), ("D", 25, 13), ("E", 25, 14), ("F", 25, 14),
                   ("K", 40, 10), ("L", 40, 10), ("M", 40, 10)]:
    HUCRE[("1", _c)] = (_T, _N)
for _c, _T in zip("ABCDEF", [10, 10, 25, 25, 40, 40]):
    HUCRE[("2,2", _c)] = (_T, 12)
for _c, _T, _N in [("A", 10, 10), ("B", 10, 10), ("C", 10, 10), ("D", 25, 11), ("E", 25, 11), ("F", 25, 11),
                   ("G", 40, 11), ("H", 40, 12), ("I", 40, 12)]:
    HUCRE[("3", _c)] = (_T, _N)
for _e, _N in (("4", 9), ("5", 15)):
    for _c, _T in zip("ABCDEFGH", [10, 10, 10, 25, 25, 40, 40, 40]):
        HUCRE[(_e, _c)] = (_T, _N)
# kosulun en buyuk kaybi (tasarim; on denetimdeki esik siniflarina benzer)
LMAX = {("1", 10): 0.45, ("1", 25): 0.42, ("1", 40): 0.24, ("2,2", 10): 0.06, ("2,2", 25): 0.07, ("2,2", 40): 0.12,
        ("3", 10): 0.25, ("3", 25): 0.14, ("3", 40): 0.13, ("4", 10): 0.33, ("4", 25): 0.15, ("4", 40): 0.16,
        ("5", 10): 0.26, ("5", 25): 0.17, ("5", 40): 0.23}
H100 = {"1": 0, "2,2": 0, "3": 1, "4": 1, "5": 1}
D0 = {"1": 1, "2,2": 0, "3": 0, "4": 1, "5": 1}
# kosula ozgu ek sapma (tasarim): stres etkenleriyle aciklanmayan kisim
EK = {("1", 10): 0.05, ("1", 25): -0.04, ("1", 40): 0.02, ("2,2", 10): 0.0, ("2,2", 25): 0.03, ("2,2", 40): -0.02,
      ("3", 10): -0.05, ("3", 25): 0.04, ("3", 40): 0.0, ("4", 10): 0.10, ("4", 25): 0.08, ("4", 40): 0.12,
      ("5", 10): -0.03, ("5", 25): 0.0, ("5", 40): 0.02}

# ---- temiz veride de bulunan ozel durumlar
EKSI_ADIM_ARADA = {("2,2", "C", 4): 3}     # 3. ve 4. darbe arasindaki dinlenmede zaman geri gider
EKSI_ADIM_ICINDE = {("3", "E", 6): 20}     # 20. darbenin icinde (100. s'de) zaman 5 s geri gider
PARCALI = {("4", "F", 2)}                  # GITT dosyasi iki parca
FAZLA_ALAN = {("4", "G", 0)}               # 3 satir fazla alanli
SARJ_ONCE = {("1", "D"), ("3", "G"), ("5", "F")}        # 1. darbeden once sarj kesimi (arti, 0,3C)
KUCUK_EKSI_ONCE = {("3", "G")}             # sarjdan sonra 5 mAh'lik eksi kesim (20 mAh'nin altinda)
TEK_ORNEK = {("5", "G", 2)}                # dinlenmede tek ornekli darbe benzeri parca

# ---- yalniz bozuk veride
B_YINELENEN_SET = {("1", "A")}             # ozette set 3 iki kez
B_EKSIK_GITT = {("2,2", "A", 4)}
B_AZ_DARBE = {("3", "A", 2): 24}
B_ONCE_AKIMLI = {("4", "A", 2): [1, 2, 3]}             # bu darbelerin onceki ornegi akimsiz degil
B_BOSLUK_1S = {("4", "B", 2): list(range(10, 17)), ("3", "B", 0): list(range(10, 17))}   # 1 s cevresinde ornek yok
B_NAN_GERILIM = {("4", "D", 4): [12, 13, 14]}          # 1 s orneginde gerilim bos
B_EKSI_ONCE_BUYUK = {("5", "A", 2)}        # 1. darbeden once, sarjdan sonra 135 mAh eksi kesim -> (i)
B_ARTI_ARADA = {("5", "B", 2): 4}          # 4. darbeden sonraki dinlenmede 30 mAh arti kesim -> (ii)
B_KESIK = {("5", "C", 4): 6}               # 6. darbe 100 s'de kesilmis -> tam degil
B_UZUN = {("5", "D", 2)}                   # butun darbeler 320 s (222 mAh): tam, ama yuk 190-210 disinda
B_EKSI_ADIM_ICINDE_ERKEN = {("5", "E", 2): 5}          # 5. darbede 0,5. s'de zaman 2 s geri gider
B_INF_C10 = {("1", "B", 4)}                # ozette C/10 = inf
B_YUKSELEN = {("5", "F", 4)}               # SAPMA 1, ek kosul: yuk altinda gerilim dusmuyor (1 s ve 10 s direnci 0,1 s'den kucuk)


def gecis_kayitli(e, c, n):
    """SAPMA 1: gercek verideki iki kayit bicimi. Gecis kayitli testte her darbeden 0,002 s once akimi dinlenme akimi,
    gerilimi yuk altindaki gerilim olan bir kayit vardir; obur testlerde son dinlenme ornegi darbeden 0,15 s oncedir."""
    if e == "2,2" or (e == "1" and c in "JKLM"):
        return True
    if e == "4" or (e == "3" and c in "ABC"):
        return n >= 2
    return n >= 4


def u_deg(T):
    return 1000.0 * (1.0 / 298.15 - 1.0 / (T + 273.15))


def gurultu(*anahtar):
    """Tasarimdan belirli, tekrarlanabilir kucuk sayi (-1..1)."""
    metin = "|".join(str(k) for k in anahtar)
    s = sum((j + 1) * 131 * ord(ch) for j, ch in enumerate(metin))
    return math.sin(s * 12.9898) * 0.999


def tasarim():
    """Hucre ve test basina dogru degerler: C_n, x, z_dogru, darbe direncleri."""
    D = {}
    for (e, c), (T, N) in HUCRE.items():
        kos = (e, T)
        lmax = LMAX[kos] * (1.0 + 0.08 * gurultu(e, c, "L"))
        c0 = C_NOM * (1.0 + 0.01 * gurultu(e, c, "C0"))
        carpan = math.exp(0.30 * u_deg(T) + 0.15 * H100[e] - 0.10 * D0[e] + EK[kos])
        r0 = 0.025 * (1.0 + 0.05 * gurultu(e, c, "R0"))
        hucre_egim = 0.04 * gurultu(e, c, "egim")
        testler = {}
        C = {}
        for n in range(N + 1):
            x = lmax * (n / N) ** 0.8
            C[n] = c0 * (1.0 - x)
        for n in range(0, N + 1, 2):
            x = 1.0 - C[n] / C[0]
            f = 1.6 * (x - 0.05 * (1.0 - math.exp(-x / 0.05))) - 0.02 * (1.0 - math.exp(-x / 0.01))
            z = carpan * f + hucre_egim * x + (0.004 * gurultu(e, c, n, "z") if n > 0 else 0.0)
            # darbe direncleri: SOC'ye bagli taban x yaslanma; uc zaman olcegi
            Rk = {"01s": [], "1s": [], "10s": []}
            for k in range(1, 26):
                s = 1.0 - 200.0 * (k - 1) / C[n]
                taban = r0 * math.exp(z) * (1.0 + 0.8 * (s - 0.5) ** 2 + 0.1 * (0.5 - s))
                Rk["01s"].append(taban * 0.80 * (1.0 + 0.3 * x))
                Rk["1s"].append(taban)
                Rk["10s"].append(taban * 1.35 * (1.0 - 0.2 * x))
            testler[n] = {"x": x, "Rk": Rk}
        D[(e, c)] = {"T": T, "N": N, "C": C, "test": testler}
    return D


def gitt_satirlar(e, c, n, tst, C_n, bozuk):
    """Zaman serisi satirlari: (t, V, I). Darbe: ilk 12 s 10 Hz, sonra 1 Hz."""
    t, v, i = [], [], []
    tt = 0.0
    anahtar = (e, c, n)

    def dinlen(sure, vd, adim=5.0):
        nonlocal tt
        k = 0
        while k * adim < sure - 1e-9:
            t.append(round(tt + k * adim, 3)); v.append(vd); i.append(I_DINLENME)
            k += 1
        tt += sure

    def kesim(akim, sure, vd, adim=1.0):
        nonlocal tt
        k = 0
        while k * adim < sure - 1e-9:
            t.append(round(tt + k * adim, 3)); v.append(vd); i.append(akim)
            k += 1
        tt += sure

    v_dolu = 4.2
    dinlen(20.0, v_dolu)
    if (e, c) in SARJ_ONCE or (bozuk and anahtar in B_EKSI_ONCE_BUYUK):
        kesim(0.3 * C_NOM, 100.0, v_dolu)          # sarj kesimi (arti)
        dinlen(20.0, v_dolu)
    if (e, c) in KUCUK_EKSI_ONCE:
        kesim(-300.0, 60.0, v_dolu)                # 5 mAh
        dinlen(20.0, v_dolu)
    if bozuk and anahtar in B_EKSI_ONCE_BUYUK:
        kesim(-0.2 * C_NOM, 500.0, v_dolu)         # 135 mAh
        dinlen(20.0, v_dolu)
    n_darbe = B_AZ_DARBE.get(anahtar, 25) if bozuk else 25
    for k in range(1, n_darbe + 1):
        s = 1.0 - 200.0 * (k - 1) / C_n
        vd = 3.0 + 1.2 * s
        # dinlenmenin son ornegi darbeden 0,002 s once
        son_i = I_DINLENME
        if bozuk and k in B_ONCE_AKIMLI.get(anahtar, []):
            son_i = -100.0                         # akimsiz degil, darbe de degil
        t0 = round(tt + 0.002, 3)
        if gecis_kayitli(e, c, n):
            # gecis kaydi: akim hala dinlenme akimi, gerilim yuk altindaki ilk deger
            v_gecis = vd + (I_DARBE - I_DINLENME) / 1000.0 * tst["Rk"]["01s"][k - 1] * 0.98
            v[-1] = vd                             # son gercek dinlenme ornegi bu darbenin dinlenme gerilimini tasir
            t.append(round(tt, 3)); v.append(v_gecis); i.append(son_i)
            son_i = I_DINLENME                     # direnc, gercek dinlenme ornegine (I_DINLENME) gore tanimli
        else:
            t.pop(); v.pop(); i.pop()              # son dinlenme ornegi t0 - 0,15 s'ye alinir
            t.append(round(t0 - 0.15, 3)); v.append(vd); i.append(son_i)
        sure = SURE
        if bozuk and B_KESIK.get(anahtar) == k:
            sure = 100.0
        if bozuk and anahtar in B_UZUN:
            sure = 320.0
        rel_list = [round(0.1 * j, 3) for j in range(0, 120)] + [float(j) for j in range(12, int(sure))]
        geri = 0.0
        for rel in rel_list:
            if bozuk and k in B_BOSLUK_1S.get(anahtar, []) and 0.9 + 1e-9 < rel < 1.1 - 1e-9:
                continue
            if EKSI_ADIM_ICINDE.get(anahtar) == k and rel >= 100.0:
                geri = 5.0
            if bozuk and B_EKSI_ADIM_ICINDE_ERKEN.get(anahtar) == k and rel >= 0.5:
                geri = 2.0
            if rel < 1e-9:
                R = tst["Rk"]["01s"][k - 1] * 0.98   # darbenin ilk ornegi: gerilim 0,1 s ornegindekinden biraz yuksek (gercek verideki gibi)
            elif rel < 0.55:
                R = tst["Rk"]["01s"][k - 1]
            elif rel < 5.5:
                R = tst["Rk"]["1s"][k - 1]
            else:
                R = tst["Rk"]["10s"][k - 1]
            if bozuk and anahtar in B_YUKSELEN and rel >= 0.55:
                R = tst["Rk"]["01s"][k - 1] * 0.9
            vv = vd + (I_DARBE - son_i) / 1000.0 * R
            if bozuk and k in B_NAN_GERILIM.get(anahtar, []) and abs(rel - 1.0) < 1e-9:
                vv = float("nan")
            t.append(round(t0 + rel - geri, 3)); v.append(vv); i.append(I_DARBE)
        tt = t0 + sure - geri
        # darbeden sonra dinlenme
        if EKSI_ADIM_ARADA.get(anahtar) == k:
            dinlen(30.0, vd)
            tt -= 10.0                             # zaman geri gider (son ornek tt-5'te; yeni ilk ornek tt-10'da)
            dinlen(30.0, vd)
        elif anahtar in TEK_ORNEK and k == 2:
            dinlen(30.0, vd)
            t.append(round(tt, 3)); v.append(vd); i.append(I_DARBE)   # tek ornekli parca
            tt += 5.0
            dinlen(25.0, vd)
        elif bozuk and B_ARTI_ARADA.get(anahtar) == k:
            dinlen(20.0, vd)
            kesim(0.3 * C_NOM, 74.0, vd)           # 30 mAh arti
            dinlen(20.0, vd)
        else:
            dinlen(DINLENME, vd)
    return t, v, i


def csv_metin(t, v, i, fazla_alan=False):
    satirlar = [ZS_BASLIK]
    for j, (a, b, c) in enumerate(zip(t, v, i)):
        vb = "" if (isinstance(b, float) and math.isnan(b)) else repr(float(b))
        s = f"{a!r},{vb},{c!r},0.0,25.3"
        if fazla_alan and j in (5, 6, 7):
            s += ",9,9,9"
        satirlar.append(s)
    return "\n".join(satirlar) + "\n"


def kucuk_csv():
    return ZS_BASLIK + "\n" + "\n".join(f"{k}.0,3.7,-486.5,0.0,25.0" for k in range(5)) + "\n"


# ---------------------------------------------------------------- beklenen degerler (tasarimdan, bagimsiz)
def beklenen_hesapla(D, bozuk):
    """Test basina x ve R50 (uc sure) ile R12; hucre basina z; duzey degerleri ve A'nin temel nicelikleri.
    Bozuk veride yalniz bicim on denetimi sayimlari ve tanimsizlik nedenleri beklenir."""
    B = {"test": {}, "sayim": {}}
    n_test = {e: 0 for e in UZUN_AD}
    for (e, c), h in sorted(D.items()):
        for n, tst in sorted(h["test"].items()):
            if bozuk and (e, c, n) in B_EKSIK_GITT:
                continue
            n_test[e] += 1
            C_n = h["C"][n]
            k = None
            for kk in range(1, 25):
                if 1.0 - 200.0 * (kk - 1) / C_n >= 0.5 > 1.0 - 200.0 * kk / C_n:
                    k = kk
                    break
            sk, sk1 = 1.0 - 200.0 * (k - 1) / C_n, 1.0 - 200.0 * k / C_n
            w = (sk - 0.5) / (sk - sk1)
            kayit = {"x": tst["x"], "k": k}
            for ad in ("01s", "1s", "10s"):
                kayit["R50_" + ad] = (1.0 - w) * tst["Rk"][ad][k - 1] + w * tst["Rk"][ad][k]
            kayit["R12_1s"] = tst["Rk"]["1s"][11]
            B["test"][f"{e}|{c}|{n}"] = kayit
    B["sayim"]["gitt_test"] = n_test
    if not bozuk:
        # duzey degerleri ve A'nin temel nicelikleri (ana olcu), basit dongulerle
        z = {}
        for (e, c), h in D.items():
            r0 = B["test"][f"{e}|{c}|0"]["R50_1s"]
            z[(e, c)] = [(B["test"][f"{e}|{c}|{n}"]["x"], math.log(B["test"][f"{e}|{c}|{n}"]["R50_1s"] / r0))
                         for n in sorted(h["test"])]
        duzeyler = {}
        for L in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
            kos = {}
            for (e, c), dizi in z.items():
                zl = None
                for (x0, z0), (x1, z1) in zip(dizi[:-1], dizi[1:]):
                    if x0 < L - 1e-9 and x1 >= L - 1e-9:
                        ww = min(max((L - x0) / (x1 - x0), 0.0), 1.0)
                        zl = z0 + ww * (z1 - z0)
                        break
                if zl is not None:
                    kos.setdefault((e, D[(e, c)]["T"]), []).append(zl)
            kos = {k_: v_ for k_, v_ in kos.items() if len(v_) >= 2}
            K = len(kos)
            N = sum(len(v_) for v_ in kos.values())
            sonuc = {"K": K, "N": N}
            if K >= 2:
                ort = {k_: sum(v_) / len(v_) for k_, v_ in kos.items()}
                ssw = sum((a - ort[k_]) ** 2 for k_, v_ in kos.items() for a in v_)
                sw = math.sqrt(ssw / (N - K))
                mm = sum(ort.values()) / K
                sb = math.sqrt(sum((a - mm) ** 2 for a in ort.values()) / (K - 1))
                genel = sum(a for v_ in kos.values() for a in v_) / N
                ssb = sum(len(v_) * (ort[k_] - genel) ** 2 for k_, v_ in kos.items())
                sonuc.update(sigma_w=sw, sigma_b=sb, r=sb / sw, F=(ssb / (K - 1)) / (ssw / (N - K)))
            duzeyler[f"{L:.2f}"] = sonuc
        B["duzey"] = duzeyler
        # direnc olcutlu omur sonu (EP 3.1), hucre basina
        eol = {}
        for (e, c), dizi in z.items():
            for th in (1.25, 1.5):
                lz = math.log(th)
                zs = []
                for _, zz in dizi:
                    zs.append(max(zs[-1], zz) if zs else zz)
                xt = None
                for j in range(1, len(dizi)):
                    if zs[j] >= lz - 1e-12:
                        ww = (lz - zs[j - 1]) / (zs[j] - zs[j - 1]) if zs[j] > zs[j - 1] else 1.0
                        ww = min(max(ww, 0.0), 1.0)
                        xt = dizi[j - 1][0] + ww * (dizi[j][0] - dizi[j - 1][0])
                        break
                eol[f"{e}|{c}|{th}"] = xt
        B["eol"] = eol
        B["on_denetim"] = {"O1": 40, "O2": 265, "O3": 265, "O4": 6625, "O5": 2, "O6": 0, "O7": 0, "sonuc": "GECTI"}
    else:
        B["on_denetim"] = {
            "O1_gecen": 39,                       # 1/A: yinelenen set
            "O2_eksik_gitt": 1, "O2_test": 264, "O2_sonlu_olmayan_C10": 1,
            "O3_gecen": 263,                      # 3/A RPT2: 24 darbe
            "O4_gecmeyen_darbe": 3 + 7 + 7 + 3,   # 4/A, 4/B, 3/B, 4/D
            "O5": 3,                              # temizdeki 2 + 5/E RPT2
            "O6": 2,                              # 5/A (i), 5/B (ii)
            "O7": 1,                              # 5/C RPT4 (kesik darbe); O5'teki testler ve gecersiz testler sayilmaz
            "O8_ortanca_gecer": True,
            "sonuc": "KALDI",
        }
        # R50 (1 s) tanimsiz olmasi beklenen testler ve nedeni; listede olmayan her testte R50 beklenen degeri vermeli
        B["tanimsiz"] = {
            "4|B|2": "R_tanimsiz", "3|B|0": "R_tanimsiz", "4|D|4": "R_tanimsiz",
            "5|A|2": "soc_bozuk", "5|B|2": "soc_bozuk",
            "5|C|4": "soc_tam_degil", "5|E|2": "soc_tam_degil",
            "3|A|2": "darbe_sayisi", "1|B|4": "k_yok", "5|F|4": "R_tanimsiz",
        }
        B["hucre_gecersiz"] = ["1|A"]            # ozet gecersiz: butun x'ler tanimsiz
        B["x_tanimsiz"] = ["1|B|4"]
    return B


def main():
    kok, tur = sys.argv[1], sys.argv[2]
    bozuk = tur == "bozuk"
    os.makedirs(kok, exist_ok=True)
    D = tasarim()
    for e, uz in UZUN_AD.items():
        with zipfile.ZipFile(os.path.join(kok, uz + ".zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for (ee, c), h in sorted(D.items()):
                if ee != e:
                    continue
                T, N = h["T"], h["N"]
                hk = f"Cell {c}" if e == "5" else f"cell {c}"   # deney 5'te klasor adi buyuk harfli
                pz = f"{uz}/Processed Timeseries Data"
                satirlar = [OZET_BASLIK]
                for n in range(N + 1):
                    c10 = h["C"][n]
                    c10m = "inf" if (bozuk and (e, c, n) in B_INF_C10) else repr(c10)
                    c2 = repr(c10 * 0.97) if n % 2 == 0 else ""
                    r01 = "0.0123" if n % 2 == 0 else ""
                    satirlar.append(f"{n},{n * 78},2021-01-01,2021-01-10,2021-01-11,{n * 10},{T}.2,{n * 300}.0,{n * 1100}.0,"
                                    f"{c10m},{c2},{r01}," + ",".join(["1.0"] * 18))
                    if bozuk and (e, c) in B_YINELENEN_SET and n == 3:
                        satirlar.append(satirlar[-1])
                z.writestr(f"{uz}/Summary Data/Performance Summary/Expt {e} - cell {c} ({T}degC) - Processed Data.csv",
                           "\n".join(satirlar) + "\n")
                z.writestr(f"{uz}/Summary Data/Ageing Sets Summary/Summary per Set/expt {e} - cell {c} - set_data.csv",
                           "Age Set\n0\n")
                for n in range(N + 1):
                    on = f"Expt {e} - cell {c} - RPT{n} - "
                    z.writestr(f"{pz}/0.1C Voltage Curves/{hk}/{on}0.1C discharge data.csv", kucuk_csv())
                    if n % 2 == 1:
                        z.writestr(f"{pz}/Hybrid CC-Pulse Voltage Curves/{hk}/{on}Hybrid CC-Pulse 1C discharge data.csv", kucuk_csv())
                        continue
                    z.writestr(f"{pz}/0.5C Voltage Curves/{hk}/{on}0.5C discharge data.csv", kucuk_csv())
                    z.writestr(f"{pz}/GITT Voltage Curves/{hk}/{on}5-pulse GITT 0.5C discharge data.csv", kucuk_csv())
                    if bozuk and (e, c, n) in B_EKSIK_GITT:
                        continue
                    t, v, i = gitt_satirlar(e, c, n, h["test"][n], h["C"][n], bozuk)
                    ad = f"{pz}/GITT Voltage Curves/{hk}/{on}25-pulse GITT 0.5C discharge data"
                    if (e, c, n) in PARCALI:
                        yari = len(t) // 2
                        z.writestr(ad + ".csv", csv_metin(t[:yari], v[:yari], i[:yari]))
                        z.writestr(ad + " (part 2).csv", csv_metin(t[yari:], v[yari:], i[yari:]))
                    else:
                        z.writestr(ad + ".csv", csv_metin(t, v, i, fazla_alan=(e, c, n) in FAZLA_ALAN))
    B = beklenen_hesapla(D, bozuk)
    with open(os.path.join(kok, "beklenen.json"), "w", encoding="utf-8") as f:
        json.dump(B, f, ensure_ascii=False, indent=1)
    print("yazildi:", kok, tur, "test:", B["sayim"]["gitt_test"])


if __name__ == "__main__":
    main()
