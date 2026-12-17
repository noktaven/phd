"""Ikinci calisma: veri katmani (ana plan 2. ve 3. bolum).

Ozet ve 25 darbeli GITT dosyalarini okur, darbeleri bulur, darbe direncini, SOC'yi ve R50'yi hesaplar.
Bicim on denetimi (bicim_on_denetim.py) ve cozumleme (cozumle.py) ayni islevleri kullanir.
Bu modul ekrana ya da dosyaya hicbir sey yazmaz.

Plan gondermeleri: "AP x.y" = 28-Kirkaldy-cozumleme-plani/cozumleme-plani.md bolum x.y;
"EP x.y" = 31-Kirkaldy-ek-plan/ek-plan.md bolum x.y.
"""
import io
import math
import os
import re
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

# ---- sabitler (AP 3.3: on_denetim.py satir 64-68 ile ayni degerler)
C_NOM_MAH = 4865.0
DARBE_ESIK = 0.05 * C_NOM_MAH    # |I| >= C/20: darbe ornegi
AKIMSIZ_ESIK = 0.01 * C_NOM_MAH  # |I| <= C/100: akimsiz ornek
C_SINIFLARI = [0.05, 0.1, 0.2, 0.25, 0.3, 0.5, 1.0, 1.5, 2.0, 3.0]
BASKIN_BEKLENEN = ("eksi", 0.5, True)
DARBE_SAYISI = 25
# (sure s, tolerans s): AP 3.4 (1 s, 10 s) ve EP 4 (0,1 s)
TAU = {"1s": (1.0, 0.05), "10s": (10.0, 0.10), "01s": (0.1, 0.02)}
DARBE_YUK_MAH = 200.0            # AP 3.5
ANMA_YUK_AS = 720.0              # 200 mAh = 720 A s
TAM_ORAN = 0.95                  # AP 3.5: d_j >= 0,95 d*_j
KESIM_YUK_ESIK = 20.0            # AP 3.5 (i), (ii): mAh
SOC_HEDEF = 0.5                  # AP 3.6
DINLENME_ARA = 0.05              # s; SAPMA 1: dinlenme ornegi darbenin ilk orneginden en az bu kadar once olmali
# SAPMA 1, ek kosul: desarj darbesinde t* ornegindeki gerilim darbenin ilk ornegindekinden kucuk degilse direnc
# tanimsizdir. KIRK_EK_KOSULSUZ=1 ortam degiskeni ek kosulu kapatir (yalniz sapma dosyasinda onceden yazilan
# "ek kosulsuz" karsilastirma calistirmasi icin; calistir.sh ikinci cagrida tanimlar).
EK_KOSUL = os.environ.get("KIRK_EK_KOSULSUZ") != "1"

DENEYLER = ["1", "2,2", "3", "4", "5"]
SICAKLIKLAR = [10, 25, 40]
# AP 2. bolumdeki tablo: (deney, sicaklik) -> hucre harfleri
BEKLENEN_HUCRE = {
    ("1", 10): "ABJ", ("1", 25): "DEF", ("1", 40): "KLM",
    ("2,2", 10): "AB", ("2,2", 25): "CD", ("2,2", 40): "EF",
    ("3", 10): "ABC", ("3", 25): "DEF", ("3", 40): "GHI",
    ("4", 10): "ABC", ("4", 25): "DE", ("4", 40): "FGH",
    ("5", 10): "ABC", ("5", 25): "DE", ("5", 40): "FGH",
}
KOSULLAR = [(e, T) for e in DENEYLER for T in SICAKLIKLAR]  # AP 8.5: kosul sirasi

ZAMAN, GERILIM, AKIM, SICAKLIK = "Time (s)", "Voltage (V)", "Current (mA)", "Temperature (degC)"
OZET_SET, OZET_C10 = "Ageing Sets", "C/10 Capacity [mA h]"
ALT_GITT25 = "25-pulse gitt 0.5c discharge"
ALT_C10 = "0.1c discharge"

RE_ZS = re.compile(
    r"^Expt (?P<e>[\d,]+) - cell (?P<c>[A-Za-z]+) - RPT(?P<r>\d+) - (?P<t>.+?) data"
    r"(?:\s*\(part\s*(?P<p>\d+)[^)]*\))?\.csv$", re.I)
RE_OZET = re.compile(r"^Expt (?P<e>[\d,]+) - cell (?P<c>[A-Za-z]+) \((?P<T>-?\d+)degC\) - Processed Data\.csv$", re.I)
RE_DENEY_ZIP = re.compile(r"^Expt (?P<e>[\d,]+) - .*\.zip$", re.I)


# ---------------------------------------------------------------- okuma (AP 2: "Okuma bicimi")
def _csv_oku(f, sutunlar):
    return pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), usecols=sutunlar,
                       index_col=False, float_precision="round_trip")


def envanter(veri_klasoru):
    """Zip'leri acmadan ad listesinden: ozet dosyalari, GITT-25 dosyalari, C/10 dosya sayilari."""
    env = {"zip": {}, "ozet": {}, "gitt": defaultdict(list), "c10": defaultdict(set)}
    for ad in sorted(os.listdir(veri_klasoru)):
        m = RE_DENEY_ZIP.match(ad)
        if not m:
            continue
        e = m.group("e")
        zyol = os.path.join(veri_klasoru, ad)
        env["zip"][e] = zyol
        with zipfile.ZipFile(zyol) as z:
            for inf in z.infolist():
                if inf.is_dir():
                    continue
                p = inf.filename.split("/")
                if len(p) < 3:
                    continue
                tur, dosya = p[1].lower(), p[-1]
                if tur == "processed timeseries data":
                    mm = RE_ZS.match(dosya)
                    if not mm:
                        continue
                    alt = mm.group("t").strip().lower()
                    c, r = mm.group("c").upper(), int(mm.group("r"))
                    if alt == ALT_GITT25:
                        env["gitt"][(e, c, r)].append((int(mm.group("p") or 1), inf.filename))
                    elif alt == ALT_C10:
                        env["c10"][(e, c)].add(r)
                elif tur == "summary data" and len(p) > 3 and p[2].lower() == "performance summary":
                    mm = RE_OZET.match(dosya)
                    if mm:
                        env["ozet"][(e, mm.group("c").upper())] = (inf.filename, int(mm.group("T")))
    return env


def ozet_oku(zyol, uye):
    """AP 3.1. Donus: {'gecerli', 'C': {set: C/10 mAh ya da nan}, 'n_set', 'atilan_satir'}.
    gecerli: sonlu set numaralari 0'dan birer artiyor ve yinelenmiyor."""
    with zipfile.ZipFile(zyol) as z, z.open(uye) as f:
        df = _csv_oku(f, [OZET_SET, OZET_C10])
    s = pd.to_numeric(df[OZET_SET], errors="coerce").to_numpy(float)
    c = pd.to_numeric(df[OZET_C10], errors="coerce").to_numpy(float)
    ok = np.isfinite(s)
    setler = s[ok].astype(int).tolist()
    kap = c[ok]
    gecerli = setler == list(range(len(setler))) and len(setler) > 0
    C = {}
    if gecerli:
        C = {n: (float(kap[j]) if np.isfinite(kap[j]) else float("nan")) for j, n in enumerate(setler)}
    return {"gecerli": gecerli, "C": C, "n_set": len(setler), "atilan_satir": int(np.sum(~ok))}


def gitt_oku(zyol, uyeler):
    """Parcalar parca numarasi sirasiyla birlestirilir (parcasiz dosya 1 sayilir); zamani ya da akimi sonlu olmayan
    satir atilir (AP 3.3). Sicaklik sutunu yalniz AP 7.3'un betimsel denetimi icindir: bir dosyada yoksa nan alinir."""
    istenen = (ZAMAN, GERILIM, AKIM, SICAKLIK)
    parcalar = []
    with zipfile.ZipFile(zyol) as z:
        for _, u in sorted(uyeler):
            with z.open(u) as f:
                parcalar.append(_csv_oku(f, lambda ad: ad in istenen))
    df = pd.concat(parcalar, ignore_index=True) if len(parcalar) > 1 else parcalar[0]
    t = pd.to_numeric(df[ZAMAN], errors="coerce").to_numpy(float)
    v = pd.to_numeric(df[GERILIM], errors="coerce").to_numpy(float)
    i = pd.to_numeric(df[AKIM], errors="coerce").to_numpy(float)
    s = pd.to_numeric(df[SICAKLIK], errors="coerce").to_numpy(float) if SICAKLIK in df.columns else np.full(len(df), np.nan)
    ok = np.isfinite(t) & np.isfinite(i)
    return t[ok], v[ok], i[ok], s[ok], len(parcalar)


# ---------------------------------------------------------------- darbe bulma (AP 3.3)
def _sinif(oran_c):
    """on_denetim.py _sinif() (satir 186-189) ile ayni."""
    j = int(np.argmin([abs(math.log(oran_c / s)) for s in C_SINIFLARI]))
    s = C_SINIFLARI[j]
    return s, abs(oran_c / s - 1.0) <= 0.10


def darbe_bul(t, i):
    """on_denetim.py darbe_cozumle() icindeki kesimleme ve gruplamanin (satir 198-213, 222-226) kopyasi.
    Donus: kesimler [(a, b, (yon, sinif, sinif_ici))] dosya sirasiyla (en az iki ornekli),
    baskin grup anahtari, baskin grubun darbeleri [(a, b)], tek ornekli parca sayisi."""
    n = len(t)
    maske = np.abs(i) >= DARBE_ESIK
    isaret = np.sign(i) * maske
    degisim = np.flatnonzero(np.diff(isaret) != 0) + 1
    baslar = np.concatenate([[0], degisim])
    sonlar = np.concatenate([degisim, [n]])
    gruplar = defaultdict(list)
    kesimler = []
    tek = 0
    for a, b in zip(baslar, sonlar):
        if isaret[a] == 0:
            continue
        if b - a < 2:
            tek += 1
            continue
        oran_c = float(np.median(np.abs(i[a:b]))) / C_NOM_MAH
        s, ici = _sinif(oran_c)
        yon = "eksi" if isaret[a] < 0 else "arti"
        gruplar[(yon, s, ici)].append((int(a), int(b)))
        kesimler.append((int(a), int(b), (yon, s, ici)))
    if not gruplar:
        return {"kesimler": [], "baskin": None, "darbeler": [], "tek": tek}
    baskin = max(gruplar, key=lambda k: len(gruplar[k]))  # esitlikte dosyada ilk gorulen grup
    return {"kesimler": kesimler, "baskin": baskin, "darbeler": gruplar[baskin], "tek": tek}


def _yamuk(y, x):
    """Yamuk kurali; iki ornekten azsa 0."""
    if len(x) < 2:
        return 0.0
    return float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(x)))


# ---------------------------------------------------------------- test cozumleme (AP 3.3-3.6, 3.8; EP 4)
def test_cozumle(t, v, i, sic, C_n):
    """Bir 25 darbeli GITT testi. C_n: ayni RPT'nin C/10 kapasitesi (mAh; nan olabilir).
    Donus sozlugu yalniz bellekte kalir; yazdirilacak olanlari cagiran secer."""
    n = len(t)
    o = {"n_satir": int(n), "gecerli": False, "neden": None}
    if n < 2:
        o["neden"] = "az_satir"
        return o
    dt = np.diff(t)
    eksi_yer = np.flatnonzero(dt < 0)                 # j: t[j+1] < t[j]
    geri = np.concatenate([[0], np.cumsum(dt < 0)])   # geri[q] - geri[p] > 0: p..q arasinda eksi adim var
    o["eksi_adim"] = int(len(eksi_yer))
    o["sic_ortanca"] = float(np.median(sic[np.isfinite(sic)])) if np.any(np.isfinite(sic)) else float("nan")
    d = darbe_bul(t, i)
    o["baskin"] = d["baskin"]
    o["n_darbe"] = len(d["darbeler"])
    o["tek_ornek"] = d["tek"]
    if d["baskin"] != BASKIN_BEKLENEN:
        o["neden"] = "baskin_grup"
        return o
    if len(d["darbeler"]) != DARBE_SAYISI:
        o["neden"] = "darbe_sayisi"
        return o
    o["gecerli"] = True
    darbeler = d["darbeler"]
    a1 = darbeler[0][0]
    a25, b25 = darbeler[-1]

    # --- darbe basina: direnc (AP 3.4), sure ve tamlik (AP 3.5), darbe ici yuk
    R = {ad: np.full(DARBE_SAYISI, np.nan) for ad in TAU}
    Rneden = {ad: [None] * DARBE_SAYISI for ad in TAU}
    once_ok = np.zeros(DARBE_SAYISI, bool)
    gecis = np.zeros(DARBE_SAYISI, int)             # SAPMA 1: atlanan gecis kaydi sayisi
    nokta = {ad: np.zeros(DARBE_SAYISI, bool) for ad in TAU}
    v_sonlu_1s = np.zeros(DARBE_SAYISI, bool)
    tam = np.zeros(DARBE_SAYISI, bool)
    sure_tanimli = np.zeros(DARBE_SAYISI, bool)
    q_ic = np.full(DARBE_SAYISI, np.nan)
    eksi_icinde = np.zeros(DARBE_SAYISI, bool)
    for k, (a, b) in enumerate(darbeler):
        t0 = t[a]
        # SAPMA 1 (AP 3.4'un ilk maddesinin yerine): dinlenme ornegi, darbenin ilk orneginden once gelen ve zamani
        # t0'dan en az DINLENME_ARA once olan son ornektir (sira jd). Arada kalan ornekler (gecis kayitlari) atlanir;
        # dinlenme ornegi ve atlanan orneklerin hepsi akimsiz olmalidir. Boyle bir ornek yoksa direnc tanimsizdir.
        jd = a - 1
        while jd >= 0 and (t0 - t[jd]) < DINLENME_ARA:
            jd -= 1
        gecis[k] = (a - 1 - jd) if jd >= 0 else 0
        once_ok[k] = bool(jd >= 0 and np.all(np.abs(i[jd:a]) <= AKIMSIZ_ESIK))
        for ad, (tau, tol) in TAU.items():
            fark = np.abs(t[a:b] - (t0 + tau))
            j = a + int(np.argmin(fark))             # esitlikte onceki (dosya sirasinda ilk)
            nokta[ad][k] = bool(fark[j - a] <= tol + 1e-9)
            if ad == "1s":
                v_sonlu_1s[k] = bool(once_ok[k] and nokta[ad][k] and np.isfinite(v[jd]) and np.isfinite(v[j]))
            if not once_ok[k]:
                Rneden[ad][k] = "dinlenme_ornegi"
                continue
            if not nokta[ad][k]:
                Rneden[ad][k] = "nokta_yok"
                continue
            if not (np.isfinite(v[jd]) and np.isfinite(v[j])):
                Rneden[ad][k] = "gerilim"
                continue
            if geri[j] - geri[jd] > 0:
                Rneden[ad][k] = "eksi_adim"
                continue
            if EK_KOSUL and v[j] >= v[a]:
                Rneden[ad][k] = "gerilim_dusmuyor"
                continue
            dI = (i[j] - i[jd]) / 1000.0              # A
            r = (v[j] - v[jd]) / dI if dI != 0 else float("nan")
            if not (np.isfinite(r) and r > 0):
                Rneden[ad][k] = "R_gecersiz"
                continue
            R[ad][k] = r
        son = b if b < n else b - 1                   # darbeden sonraki ilk ornek; yoksa son ornek
        eksi_icinde[k] = bool(geri[son] - geri[a] > 0)
        if not eksi_icinde[k]:
            sure_tanimli[k] = True
            ort_A = abs(float(np.mean(i[a:b]))) / 1000.0
            anma = ANMA_YUK_AS / ort_A
            tam[k] = bool((t[son] - t0) >= TAM_ORAN * anma)
        q_ic[k] = _yamuk(np.abs(i[a:b]), t[a:b]) / 3600.0
    o["gecis_kaydi_darbe"] = int(np.sum(gecis > 0))
    o["gecis_kaydi_enb"] = int(np.max(gecis))
    o.update(R=R, Rneden=Rneden, once_ok=once_ok, nokta=nokta, v_sonlu_1s=v_sonlu_1s, tam=tam,
             sure_tanimli=sure_tanimli, q_ic=q_ic, eksi_icinde=eksi_icinde)

    # --- eksi zaman adimlarinin yeri (AP 7.2): yalniz yer bilgisi
    yerler = []
    for j in eksi_yer:  # adim j -> j+1
        yer = "25. darbeden sonra"
        if j + 1 <= a1:
            yer = "1. darbeden once"
        else:
            for k, (a, b) in enumerate(darbeler):
                son = b if b < n else b - 1
                if a <= j and j + 1 <= son:
                    yer = f"{k + 1}. darbenin icinde"
                    break
                if k + 1 < DARBE_SAYISI and son <= j and j + 1 <= darbeler[k + 1][0]:
                    yer = f"{k + 1}. ve {k + 2}. darbeler arasinda"
                    break
        yerler.append(yer)
    o["eksi_yerler"] = yerler

    # --- SOC (AP 3.5): anma yukuyle
    C_ok = bool(np.isfinite(C_n) and C_n > 0)
    s_anma = np.array([1.0 - DARBE_YUK_MAH * k / C_n for k in range(DARBE_SAYISI + 1)]) if C_ok \
        else np.full(DARBE_SAYISI + 1, np.nan)     # s_anma[k-1] = s_k, k = 1..26
    k_anma = None                                    # s_k >= 0,5 > s_{k+1} olan ilk k (1 tabanli); k+1 <= 25
    if C_ok:
        for k in range(1, DARBE_SAYISI):
            if s_anma[k - 1] >= SOC_HEDEF > s_anma[k]:
                k_anma = k
                break
    o["k_anma"] = k_anma
    o["s12_anma"] = float(s_anma[11])

    # --- baskin grup disindaki kesimler (AP 3.5 (i), (ii); AP 7.6)
    diger = []
    for a, b, anahtar in d["kesimler"]:
        if anahtar == d["baskin"]:
            continue
        q = _yamuk(np.abs(i[a:b]), t[a:b]) / 3600.0
        yer = "once" if a < a1 else ("sonra" if a >= b25 else "arada")
        diger.append({"a": a, "yon": anahtar[0], "q": q, "yer": yer})
    o["diger_sayim"] = {(g["yer"], g["yon"]): 0 for g in diger}
    for g in diger:
        o["diger_sayim"][(g["yer"], g["yon"])] += 1
    onceki = [g for g in diger if g["yer"] == "once"]
    son_arti = max([j for j, g in enumerate(onceki) if g["yon"] == "arti"], default=-1)
    bozuk_i = any(g["yon"] == "eksi" and g["q"] >= KESIM_YUK_ESIK for g in onceki[son_arti + 1:])
    bozuk_ii = False
    if k_anma is not None:
        a_k1 = darbeler[k_anma][0]                   # (k+1). darbenin ilk ornegi
        bozuk_ii = any(a1 < g["a"] < a_k1 and g["q"] >= KESIM_YUK_ESIK for g in diger)
    o["bozuk_i"], o["bozuk_ii"] = bool(bozuk_i), bool(bozuk_ii)

    # s_k tanimli: 1..k-1 darbelerin hepsi tam ve (i), (ii) yok
    onek_tam = np.concatenate([[True], np.cumprod(tam).astype(bool)])  # onek_tam[k-1]: 1..k-1 tam
    s_tanimli = onek_tam & C_ok & (not bozuk_i) & (not bozuk_ii)
    o["s"] = np.where(s_tanimli, s_anma, np.nan)
    o["s_tanimli"] = s_tanimli
    # on denetim O7 icin: (k+1). darbeden onceki darbelerden tam olmayan var mi
    o["onceki_tam_degil"] = bool(k_anma is not None and not np.all(tam[:k_anma]))

    # --- R50 (AP 3.6), her sure icin; S1 = 12. darbenin 1 s direnci (AP 3.8)
    R50 = {ad: float("nan") for ad in TAU}
    R50neden = {ad: None for ad in TAU}
    for ad in TAU:
        if k_anma is None:
            R50neden[ad] = "k_yok"
        elif not (s_tanimli[k_anma - 1] and s_tanimli[k_anma]):
            R50neden[ad] = "soc_bozuk" if (bozuk_i or bozuk_ii) else "soc_tam_degil"
        else:
            rk, rk1 = R[ad][k_anma - 1], R[ad][k_anma]
            if not (np.isfinite(rk) and np.isfinite(rk1)):
                R50neden[ad] = "R_tanimsiz"
            else:
                sk, sk1 = s_anma[k_anma - 1], s_anma[k_anma]
                w = (sk - SOC_HEDEF) / (sk - sk1)
                R50[ad] = float((1.0 - w) * rk + w * rk1)
    o["R50"], o["R50neden"] = R50, R50neden
    o["R12_1s"] = float(R["1s"][11])

    # --- olculen yuk (AP 7.7): Q(k) = -int I dt, 1. darbenin ilk orneginden k. darbenin ilk ornegine
    o["Q_fark"] = float("nan")
    if k_anma is not None:
        a_k1 = darbeler[k_anma][0]
        if geri[a_k1] - geri[a1] == 0:
            Q = -_yamuk(i[a1:a_k1 + 1], t[a1:a_k1 + 1]) / 3600.0
            o["Q_fark"] = float(Q - DARBE_YUK_MAH * k_anma)   # (k+1). darbenin girisindeki anma yuku 200 k
    return o


def _isci(gorev):
    anahtar, zyol, uyeler, C_n = gorev
    try:
        t, v, i, s, n_parca = gitt_oku(zyol, uyeler)
        o = test_cozumle(t, v, i, s, C_n)
        o["n_parca"] = n_parca
        return anahtar, o
    except Exception as e:  # deger icermez
        return anahtar, {"gecerli": False, "neden": "okuma_hatasi", "hata_turu": type(e).__name__}


def veri_kur(veri_klasoru, is_sayisi=4):
    """Butun veri: envanter, ozetler ve GITT testleri.
    Donus: {'env', 'hucre': {(e, c): {'T', 'ozet', 'c10_sayisi'}}, 'test': {(e, c, r): test sozlugu + 'C_n', 'x'}}"""
    env = envanter(veri_klasoru)
    hucre = {}
    for (e, c), (uye, T) in sorted(env["ozet"].items()):
        try:
            oz = ozet_oku(env["zip"][e], uye)
        except Exception as ex:
            oz = {"gecerli": False, "C": {}, "n_set": 0, "atilan_satir": 0, "hata_turu": type(ex).__name__}
        hucre[(e, c)] = {"T": T, "ozet": oz, "c10_sayisi": len(env["c10"].get((e, c), ()))}
    gorevler = []
    for (e, c, r), uyeler in sorted(env["gitt"].items()):
        if e not in env["zip"]:
            continue
        h = hucre.get((e, c))
        C_n = h["ozet"]["C"].get(r, float("nan")) if h else float("nan")
        gorevler.append(((e, c, r), env["zip"][e], uyeler, C_n))
    test = {}
    if is_sayisi and is_sayisi > 1:
        with ProcessPoolExecutor(max_workers=is_sayisi) as ex:
            for anahtar, o in ex.map(_isci, gorevler, chunksize=1):
                test[anahtar] = o
    else:
        for g in gorevler:
            anahtar, o = _isci(g)
            test[anahtar] = o
    for (e, c, r), o in test.items():
        h = hucre.get((e, c))
        C = h["ozet"]["C"] if h else {}
        C_n, C_0 = C.get(r, float("nan")), C.get(0, float("nan"))
        o["C_n"] = C_n
        o["x"] = float(1.0 - C_n / C_0) if (np.isfinite(C_n) and np.isfinite(C_0) and C_0 != 0) else float("nan")
    return {"env": env, "hucre": hucre, "test": test}
