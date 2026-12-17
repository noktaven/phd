"""Adim 26 on denetim betigi (Kirkaldy ve ark. 2024, Zenodo 10637534 v1). Surum 2 (Y2 denetiminden sonra).

Kullanim:
  python on_denetim.py <veri klasoru> <record.json> <cikti.txt> [--is N] [--meta <experiment_metadata.xlsx>]

<veri klasoru>: Zenodo dosyalarinin indigi klasor (zip'ler ve experiment_metadata.xlsx).

Yalniz plan.md "On denetimin yazabilecekleri"ni (Y2'nin birinci turundan sonra eklenenler dahil) yazar:
  1. Envanter  2. Kontrol testleri  3. Darbeler  4. Kayip derinligi (yalniz esik sinifi; iki tanim)
  6. Deney 4 surus profili (ayar dosyasi)  5. Bicim denetimleri (GECTI / KALDI, deger yazmadan; en sonda)

Okunan sutunlar:
  - Performance Summary: yalniz "Ageing Sets" ve "C/10 Capacity [mA h]" (usecols).
  - Processed Timeseries: yalniz "Time (s)" ve "Current (mA)" (usecols).
  - experiment_metadata.xlsx: yalniz tasarim sutunlari (usecols).
  - Deney 4 Settings/*.txt: cihaza verilen surus profili (tasarim; yonetici izniyle). .mps okunmaz.
Gerilim, sicaklik, direnc ve bozunma modu sutunlari okunmaz. Ham (.mpr/.mpt) dosyalarin
yalniz adlari kullanilir. Zip'ler diske acilmaz; gecici dosya yazilmaz.

Saglamlik: her bolum kendi hatasini yakalar ve "KALDI (bolum hatasi: <tur>)" yazar; oteki
bolumler surer; cikti dosyasi her durumda yazilir. Hata iletilerinde yalniz istisna turu ve
(varsa) dosya adi bulunur, istisnanin iletisi yazilmaz.

Yazilmayanlar: direnc, gerilim, akim, sicaklik degerleri; hucre ya da kosul basina kapasite
ya da kayip degeri (esik sinifi disinda); bunlardan turetilmis sayilar.

Sinama kancasi: ON_DENETIM_SINAMA_HATA=<bolum kodu> ortam degiskeni, o bolumun basinda yapay
bir RuntimeError atar (yalniz sahte sinamada kullanilir; bolum kodlari: 1.1 1.2 1.3 1.4 1.5 2.1
2.2 3 4 6 5).
"""
import argparse
import io
import json
import math
import os
import re
import sys
import warnings
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd

warnings.simplefilter("ignore")  # uyari metinleri ciktiya ya da ekrana dusmesin

# ---------------------------------------------------------------- sabitler
# Belgedeki kosul tablosu: record.json metadata.description tablosu ve makale Tablo 1
# (kirkaldy2024_jps.txt#157-222). Anahtar: (deney, sicaklik degC) -> hucre sayisi.
BELGE_HUCRE = {
    ("1", 10): 3, ("1", 25): 3, ("1", 40): 3,
    ("2,2", 10): 2, ("2,2", 25): 2, ("2,2", 40): 2,
    ("3", 10): 3, ("3", 25): 3, ("3", 40): 3,
    ("4", 10): 3, ("4", 25): 2, ("4", 40): 3,
    ("5", 10): 3, ("5", 25): 2, ("5", 40): 3,
}
DENEYLER = ["1", "2,2", "3", "4", "5"]
SICAKLIKLAR = [10, 25, 40]
KLASOR_TURLERI = ["Summary Data", "Processed Timeseries Data", "Raw Data"]

# Akim sinifi icin baz kapasite: makale satir 240-243 (BoL C/10 ortalamasi 4,865 Ah).
C_NOM_MAH = 4865.0
DARBE_ESIK = 0.05 * C_NOM_MAH   # |I| >= C/20 : darbe ornegi
AKIMSIZ_ESIK = 0.01 * C_NOM_MAH  # |I| <= C/100 : akimsiz ornek
C_SINIFLARI = [0.05, 0.1, 0.2, 0.25, 0.3, 0.5, 1.0, 1.5, 2.0, 3.0]
NOKTALAR = [(0.1, 0.02), (1.0, 0.05), (10.0, 0.1)]  # (s, tolerans s)
KESIK_SURE = 10.0  # suresi bundan kisa darbe "kesilmis" sayilir
ESIKLER = [0.10, 0.20, 0.30, 0.40]
ESIK_TOL = 1e-9

ALT_TEST = {
    "0.1c discharge": "C/10 desarj",
    "0.1c charge": "C/10 sarj",
    "0.5c discharge": "C/2 desarj",
    "25-pulse gitt 0.5c discharge": "GITT-25",
    "5-pulse gitt 0.5c discharge": "GITT-5",
    "hybrid cc-pulse 0.5c discharge": "PUL 0,5C",
    "hybrid cc-pulse 1c discharge": "PUL 1C",
}
UZUN_DOSYALAR = ["C/2 desarj", "GITT-25", "GITT-5"]  # cift RPT
KISA_DOSYALAR = ["PUL 0,5C", "PUL 1C"]              # tek RPT
META_SUTUNLARI = ["Expt", "Cell", "Temp", "Rig", "Channel", "Age sets", "special_channel", "special_label"]

ZAMAN = "Time (s)"
AKIM = "Current (mA)"
OZET_SET = "Ageing Sets"
OZET_C10 = "C/10 Capacity [mA h]"

RE_ZS = re.compile(
    r"^Expt (?P<e>[\d,]+) - cell (?P<c>[A-Za-z]+) - RPT(?P<r>\d+) - (?P<t>.+?) data"
    r"(?:\s*\(part\s*(?P<p>\d+)[^)]*\))?\.csv$", re.I)
RE_OZET = re.compile(r"^Expt (?P<e>[\d,]+) - cell (?P<c>[A-Za-z]+) \((?P<T>-?\d+)degC\) - Processed Data\.csv$", re.I)
RE_HUCRE = re.compile(r" - cell (?P<c>[A-Za-z])(?![A-Za-z0-9])")
RE_RIG = re.compile(r" - rig (?P<r>\d+) - ", re.I)
RE_KANAL = re.compile(r"_(?P<k>C[A-Z]\d+)\.(?:mpr|mpt|mps)$", re.I)
RE_PART = re.compile(r"part\s*\d+", re.I)
RE_DENEY_KLASOR = re.compile(r"^Expt (?P<e>[\d,]+) - ")


def sayi(x, nd=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "yok"
    return f"{x:.{nd}f}".replace(".", ",")


def oran(a, b):
    return "yok" if b == 0 else f"{a}/{b} ({sayi(100.0 * a / b, 1)} %)"


def ozet3(degerler):
    """en az / ortanca / en cok (tamsayi sayimlar icin)."""
    if not degerler:
        return "yok"
    v = sorted(degerler)
    return f"en az {v[0]}, ortanca {sayi(float(np.median(v)), 1)}, en cok {v[-1]}"


def sinif_adi(r):
    return (f"{r:g}".replace(".", ",")) + "C"


def esik_sinifi(kayip):
    s = "<10"
    for e in ESIKLER:
        if kayip >= e - ESIK_TOL:
            s = f">={int(round(e * 100))}"
    return s


def _int(v):
    try:
        if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
            return None
        return int(float(v))
    except Exception:
        return None


def _sinama_kancasi(kod):
    if os.environ.get("ON_DENETIM_SINAMA_HATA") == kod:
        raise RuntimeError("sinama")


def _csv_oku(f, sutunlar):
    """Yalniz istenen sutunlar; fazla alanli satir sutun kaydirmasin (index_col=False)."""
    return pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), usecols=sutunlar, index_col=False)


def _baslik(z, uye):
    with z.open(uye) as f:
        bas = f.readline().decode("utf-8", "replace").strip().lstrip("﻿")
    return [s.strip() for s in bas.split(",")]


# ---------------------------------------------------------------- isci (zaman serisi)
_ZIP_ONBELLEK = {}


def _zip(yol):
    z = _ZIP_ONBELLEK.get(yol)
    if z is None:
        z = zipfile.ZipFile(yol)
        _ZIP_ONBELLEK[yol] = z
    return z


def _oku_zs(zyol, uyeler):
    """Uyeleri (parca sirasiyla) okur; yalniz zaman ve akim. (t, i) ya da hata dizgesi."""
    z = _zip(zyol)
    parcalar = []
    for u in uyeler:
        sut = _baslik(z, u)
        if ZAMAN not in sut or AKIM not in sut:
            return "BASLIK: zaman ya da akim sutunu yok"
        with z.open(u) as f:
            parcalar.append(_csv_oku(f, [ZAMAN, AKIM]))
    df = pd.concat(parcalar, ignore_index=True)
    t = pd.to_numeric(df[ZAMAN], errors="coerce").to_numpy(float)
    i = pd.to_numeric(df[AKIM], errors="coerce").to_numpy(float)
    ok = np.isfinite(t) & np.isfinite(i)
    return t[ok], i[ok]


def _sinif(oran_c):
    j = int(np.argmin([abs(math.log(oran_c / s)) for s in C_SINIFLARI]))
    s = C_SINIFLARI[j]
    return s, abs(oran_c / s - 1.0) <= 0.10


def darbe_cozumle(t, i):
    """GITT dosyasindaki darbeleri bulur. Yalniz sayim, sure ve ornekleme bilgisi dondurur."""
    n = len(t)
    if n < 2:
        return {"hata": "BOS"}
    monoton = bool(np.all(np.diff(t) >= 0))
    maske = np.abs(i) >= DARBE_ESIK
    isaret = np.sign(i) * maske
    degisim = np.flatnonzero(np.diff(isaret) != 0) + 1
    baslar = np.concatenate([[0], degisim])
    sonlar = np.concatenate([degisim, [n]])
    gruplar = defaultdict(list)
    tek_ornek = 0
    for a, b in zip(baslar, sonlar):
        if isaret[a] == 0:
            continue
        if b - a < 2:
            tek_ornek += 1
            continue
        oran_c = float(np.median(np.abs(i[a:b]))) / C_NOM_MAH
        s, sinif_ici = _sinif(oran_c)
        yon = "eksi" if isaret[a] < 0 else "arti"
        t0 = t[a]
        sure = (t[b] - t0) if b < n else (t[b - 1] - t0)
        rel = t[a:b] - t0
        ilk2 = t[a:b][rel <= 2.0 + 1e-9]
        dt2 = float(np.median(np.diff(ilk2))) if len(ilk2) >= 2 else float("nan")
        nokta = [bool(np.any(np.abs(rel - p) <= tol + 1e-9)) for p, tol in NOKTALAR]
        once_akimsiz = bool(a > 0 and abs(i[a - 1]) <= AKIMSIZ_ESIK)
        bosluk = float(t0 - t[a - 1]) if once_akimsiz else float("nan")
        gruplar[(yon, s, sinif_ici)].append(
            {"sure": float(sure), "dt2": dt2, "nokta": nokta, "once": once_akimsiz, "bosluk": bosluk})
    if not gruplar:
        return {"monoton": monoton, "baskin": None, "darbeler": [], "diger": 0, "tek": tek_ornek}
    baskin = max(gruplar, key=lambda k: len(gruplar[k]))
    diger = sum(len(v) for k, v in gruplar.items() if k != baskin)
    return {"monoton": monoton, "baskin": baskin, "darbeler": gruplar[baskin], "diger": diger, "tek": tek_ornek}


def isci(gorev):
    zyol, anahtar, tur, uyeler = gorev
    try:
        r = _oku_zs(zyol, uyeler)
        if isinstance(r, str):
            return anahtar, tur, {"hata": r}
        t, i = r
        if tur == "GITT-25":
            return anahtar, tur, darbe_cozumle(t, i)
        if len(t) < 2:
            return anahtar, tur, {"hata": "BOS"}
        d = np.diff(t)
        return anahtar, tur, {"monoton": bool(np.all(d >= 0)), "dt": float(np.median(d))}
    except Exception as e:  # deger icermez
        return anahtar, tur, {"hata": type(e).__name__}


# ---------------------------------------------------------------- bolumler
def b11_record(K):
    Y = K.Y
    Y.append("== 1. ENVANTER ==")
    Y.append("-- 1.1 Beklenen dosyalar (record.json) --")
    rec = json.load(open(K.a.record, encoding="utf-8"))
    eksik, boyut_yanlis = 0, 0
    for f in rec["files"]:
        ad, boy = f["key"], int(f["size"])
        yol = os.path.join(K.a.veri, ad)
        if os.path.exists(yol):
            gercek = os.path.getsize(yol)
            durum = "VAR, boyut tutuyor" if gercek == boy else "VAR, BOYUT TUTMUYOR"
            if gercek != boy:
                boyut_yanlis += 1
            elif ad.lower().endswith(".zip"):
                K.ziplar[ad] = yol
        elif os.path.exists(yol + ".part"):
            durum = "YOK (yalniz .part var; indirme surmus olabilir)"
            eksik += 1
        else:
            durum = "YOK"
            eksik += 1
        Y.append(f"  {ad}: {durum}")
    K.den("B1", "record.json'daki butun dosyalar var ve boyutlari tutuyor", eksik == 0 and boyut_yanlis == 0,
          f"{eksik} dosya yok, {boyut_yanlis} dosyanin boyutu tutmuyor" if (eksik or boyut_yanlis) else "")


def b12_meta(K):
    meta_yol = K.a.meta or os.path.join(K.a.veri, "experiment_metadata.xlsx")
    meta_alan_eksik = 0
    try:
        xl = pd.ExcelFile(meta_yol)
        for sayfa in xl.sheet_names:
            df = pd.read_excel(xl, sheet_name=sayfa, usecols=lambda c: c in META_SUTUNLARI)
            var = [c for c in META_SUTUNLARI if c in df.columns]
            if "Cell" not in var or "Expt" not in var:
                meta_alan_eksik += 1
                continue
            for _, r in df.iterrows():
                if pd.isna(r.get("Cell")):
                    continue
                e = str(r["Expt"]).strip()
                K.META[(e, str(r["Cell"]).strip())] = {k: r.get(k) for k in var}
            for alan in ("Rig", "Channel", "Temp", "Age sets"):
                if alan not in df.columns:
                    meta_alan_eksik += 1
                else:
                    meta_alan_eksik += int(df.loc[df["Cell"].notna(), alan].isna().sum())
        meta_ok = True
    except Exception as e:
        meta_ok = False
        K.Y.append(f"  meta veri okunamadi ({type(e).__name__})")
    K.den("B2", "Meta veride duzenek, kanal, sicaklik ve set sayisi alanlari her hucre icin var",
          meta_ok and meta_alan_eksik == 0, f"{meta_alan_eksik} bos ya da eksik alan" if meta_alan_eksik else
          ("" if meta_ok else "meta veri okunamadi"))


def b13_zipler(K):
    Y = K.Y
    Y.append("")
    Y.append("-- 1.2 Zip basina klasor turleri ve dosya sayilari --")
    tanimsiz_zs = Counter()
    klasor_eksik = []
    for zad, zyol in sorted(K.ziplar.items()):
        K.dosya = zad
        try:
            z = zipfile.ZipFile(zyol)
        except Exception as e:
            Y.append(f"  {zad}: ACILAMADI ({type(e).__name__})")
            klasor_eksik.append(zad)
            continue
        m = RE_DENEY_KLASOR.match(zad)
        e = m.group("e") if m else "?"
        K.ZIP_YOL[e] = zyol
        say, alt = Counter(), Counter()
        for inf in z.infolist():
            if inf.is_dir():
                continue
            p = inf.filename.split("/")
            if len(p) < 2:
                say["(kok)"] += 1
                continue
            tur = p[1] if len(p) > 2 else "(ust klasor)"
            say[tur] += 1
            ad = p[-1]
            if tur == "Processed Timeseries Data":
                mm = RE_ZS.match(ad)
                at = ALT_TEST.get(mm.group("t").strip().lower()) if mm else None
                if at is None:
                    tanimsiz_zs[e] += 1
                    continue
                alt[at] += 1
                parca = int(mm.group("p") or 1)
                K.ZS[(e, mm.group("c").upper(), int(mm.group("r")), at)].append((parca, inf.filename))
            elif tur == "Summary Data":
                alt["ozet: " + (p[2] if len(p) > 3 else "?")] += 1
                mm = RE_OZET.match(ad)
                if mm and len(p) > 2 and p[2] == "Performance Summary":
                    K.OZET[(e, mm.group("c").upper())] = (inf.filename, int(mm.group("T")))
            elif tur == "Raw Data":
                alt["ham: " + (p[2] if len(p) > 3 else "?")] += 1
                mh = RE_HUCRE.search(ad)
                if not mh:
                    continue
                c = mh.group("c").upper()
                if RE_PART.search(ad):
                    K.HAM_PARCA[e] += 1
                if len(p) > 3 and p[2] == "Performance Checks":
                    rpt = "RPT0" if p[3] == "BoL" else p[3]
                    K.HAM_RPT[(e, c)].add(rpt)
                md = K.META.get((e, c))
                if md is not None:
                    mk = RE_KANAL.search(ad)
                    kabul = {str(md.get("Channel")).strip(), str(md.get("special_channel")).strip()}
                    if mk and mk.group("k").upper() not in kabul:
                        K.HAM_KANAL_UYMAZ[e] += 1
                    mr = RE_RIG.search(ad)
                    if mr and str(md.get("Rig")).strip() not in (mr.group("r"), mr.group("r") + ".0"):
                        K.HAM_RIG_UYMAZ[e] += 1
        eksikler = [k for k in KLASOR_TURLERI if say.get(k, 0) == 0]
        if eksikler:
            klasor_eksik.append(zad)
        Y.append(f"  {zad}: " + ", ".join(f"{k}={v}" for k, v in sorted(say.items()))
                 + (f"  [EKSIK KLASOR: {', '.join(eksikler)}]" if eksikler else ""))
        for k, v in sorted(alt.items()):
            Y.append(f"      {k}: {v}")
        if tanimsiz_zs[e]:
            Y.append(f"      tanimsiz zaman serisi dosyasi: {tanimsiz_zs[e]}")
    K.dosya = None
    K.den("B3", "Her zip'te Summary Data, Processed Timeseries Data ve Raw Data var",
          not klasor_eksik and len(K.ziplar) > 0,
          f"{len(klasor_eksik)} zip'te eksik klasor ya da acilamadi" if klasor_eksik else
          ("hic zip yok" if not K.ziplar else ""))
    K.den("B4", "Zaman serisi dosya adlarinin hepsi bilinen kaliba uyuyor", sum(tanimsiz_zs.values()) == 0,
          f"{sum(tanimsiz_zs.values())} dosya kaliba uymuyor" if sum(tanimsiz_zs.values()) else "")


def b14_hucreler(K):
    Y = K.Y
    Y.append("")
    Y.append("-- 1.3 Kosul basina hucre sayisi (belge / meta veri / ozet dosyasi bulunan / zaman serisi bulunan) --")
    hucre_zs = defaultdict(set)
    for (e, c, r, tur) in K.ZS:
        hucre_zs[e].add(c)
    tutmayan = 0
    for e in DENEYLER:
        for T in SICAKLIKLAR:
            meta_h = sorted(c for (ee, c), md in K.META.items() if ee == e and _int(md.get("Temp")) == T)
            ozet_h = sorted(c for (ee, c), (_, TT) in K.OZET.items() if ee == e and TT == T)
            zs_h = sorted(c for c in hucre_zs.get(e, set()) if c in meta_h)
            b = BELGE_HUCRE[(e, T)]
            ok = len(meta_h) == b and len(ozet_h) == b and len(zs_h) == b
            tutmayan += 0 if ok else 1
            Y.append(f"  deney {e:>3}, {T} degC: belge {b} / meta {len(meta_h)} ({''.join(meta_h)}) / "
                     f"ozet {len(ozet_h)} ({''.join(ozet_h)}) / zaman serisi {len(zs_h)}  {'TUTUYOR' if ok else 'TUTMUYOR'}")
    K.den("B5", "Kosul basina hucre sayisi belge, meta veri ve dosyalarda ayni", tutmayan == 0,
          f"{tutmayan} kosulda tutmuyor" if tutmayan else "")


def b15_ham(K):
    Y = K.Y
    Y.append("")
    Y.append("-- 1.4 Ham veri adlarindan: parca ('part') dosyalari, duzenek ve kanal uyumu --")
    for e in DENEYLER:
        if e in K.ZIP_YOL:
            Y.append(f"  deney {e}: parca dosyasi {K.HAM_PARCA[e]}; meta veriyle kanali uymayan ham dosya "
                     f"{K.HAM_KANAL_UYMAZ[e]}; duzenegi uymayan {K.HAM_RIG_UYMAZ[e]}")
    kan = sum(K.HAM_KANAL_UYMAZ.values()) + sum(K.HAM_RIG_UYMAZ.values())
    K.den("B6", "Ham dosya adlarindaki duzenek ve kanal meta veriyle uyumlu (Channel ya da special_channel)", kan == 0,
          f"{kan} ham dosya adinda uyumsuzluk" if kan else "")


def b21_ozet_oku(K):
    K.Y.append("")
    K.Y.append("== 2. KONTROL TESTLERI ==")
    K.HUCRELER = sorted(set(K.META.keys()) | set(K.OZET.keys()))
    ozet_bicim_hata = 0
    for k in K.HUCRELER:
        if k not in K.OZET or k[0] not in K.ZIP_YOL:
            continue
        uye = K.OZET[k][0]
        try:
            z = _zip(K.ZIP_YOL[k[0]])
            sut = _baslik(z, uye)
            if OZET_SET not in sut or OZET_C10 not in sut:
                ozet_bicim_hata += 1
                continue
            with z.open(uye) as f:
                K.OZ[k] = _csv_oku(f, [OZET_SET, OZET_C10])
        except Exception:
            ozet_bicim_hata += 1
    K.den("B7", "Ozet dosyalari okunuyor ve set ile C/10 kapasite sutunlari var", ozet_bicim_hata == 0,
          f"{ozet_bicim_hata} ozet dosyasinda sorun" if ozet_bicim_hata else "")


def _setler(df):
    s = pd.to_numeric(df[OZET_SET], errors="coerce").to_numpy(float)
    return s[np.isfinite(s)].astype(int).tolist()


def b22_kontrol(K):
    Y, ZS = K.Y, K.ZS
    uzun_say, kisa_say = {}, {}
    satir_tutmaz, set_sira_bozuk, ham_tutmaz, meta_set_tutmaz, sonlu_olmayan = 0, 0, 0, 0, 0
    eksik_uzun, eksik_kisa, testsiz = 0, 0, []
    for k in K.HUCRELER:
        e, c = k
        if e not in K.ZIP_YOL:
            continue
        rptler = sorted({r for (ee, cc, r, t) in ZS if ee == e and cc == c})
        c10 = {r for (ee, cc, r, t) in ZS if ee == e and cc == c and t == "C/10 desarj"}
        uzun = {r for (ee, cc, r, t) in ZS if ee == e and cc == c and t == "GITT-25"}
        kisa = {r for (ee, cc, r, t) in ZS if ee == e and cc == c and t in KISA_DOSYALAR}
        uzun_say[k], kisa_say[k] = len(uzun), len(kisa)
        if not rptler:
            testsiz.append(k)
        for r in rptler:
            if r % 2 == 0:
                eksik_uzun += sum(1 for t in UZUN_DOSYALAR if (e, c, r, t) not in ZS)
            else:
                eksik_kisa += sum(1 for t in KISA_DOSYALAR if (e, c, r, t) not in ZS)
        if k in K.OZ:
            ham_s = pd.to_numeric(K.OZ[k][OZET_SET], errors="coerce").to_numpy(float)
            sonlu_olmayan += int(np.sum(~np.isfinite(ham_s)))
            setler = _setler(K.OZ[k])
            if len(setler) != len(c10):
                satir_tutmaz += 1
            if sorted(setler) != list(range(len(setler))):
                set_sira_bozuk += 1
            if K.HAM_RPT.get(k) is not None and len(K.HAM_RPT[k]) != len(setler):
                ham_tutmaz += 1
            md = K.META.get(k)
            if md is not None and _int(md.get("Age sets")) is not None and setler \
                    and max(setler) != _int(md.get("Age sets")):
                meta_set_tutmaz += 1
        elif rptler:
            satir_tutmaz += 1
    for e in DENEYLER:
        hk = [k for k in uzun_say if k[0] == e]
        if not hk:
            Y.append(f"  deney {e}: veri yok")
            continue
        Y.append(f"  deney {e}: uzun (25 darbeli GITT) hucre basina {ozet3([uzun_say[k] for k in hk])}; "
                 f"kisa (PUL) {ozet3([kisa_say[k] for k in hk])}")
    hk = list(uzun_say)
    Y.append(f"  butun hucreler ({len(hk)}): uzun {ozet3([uzun_say[k] for k in hk])}; kisa {ozet3([kisa_say[k] for k in hk])}")
    Y.append(f"  kontrol testi dosyasi hic olmayan hucre: {len(testsiz)}"
             + (f" ({', '.join(f'{e}/{c}' for e, c in testsiz)})" if testsiz else ""))
    Y.append(f"  cift RPT'de eksik uzun test dosyasi (C/2, GITT-25, GITT-5): {eksik_uzun}; "
             f"tek RPT'de eksik PUL dosyasi: {eksik_kisa}")
    Y.append(f"  ozet satir sayisi C/10 dosya sayisini tutmayan hucre: {satir_tutmaz}; set numarasi 0..x sirali olmayan: "
             f"{set_sira_bozuk}; ham RPT klasoru sayisi ozeti tutmayan: {ham_tutmaz}; "
             f"son set numarasi meta verideki 'Age sets' ile tutmayan: {meta_set_tutmaz}; "
             f"set sutununda bos ya da sonlu olmayan satir: {sonlu_olmayan}")
    K.den("B8", "Ozet satir sayisi her hucrede C/10 dosya sayisini tutuyor; set numaralari 0..x",
          satir_tutmaz == 0 and set_sira_bozuk == 0,
          f"{satir_tutmaz} hucrede satir sayisi, {set_sira_bozuk} hucrede set sirasi tutmuyor"
          if (satir_tutmaz + set_sira_bozuk) else "")
    K.den("B8b", "Ham RPT klasoru sayisi her hucrede ozet satir sayisini tutuyor", ham_tutmaz == 0,
          f"{ham_tutmaz} hucrede tutmuyor" if ham_tutmaz else "")
    K.den("B9", "Son set numarasi meta verideki 'Age sets' ile tutuyor", meta_set_tutmaz == 0,
          f"{meta_set_tutmaz} hucrede tutmuyor" if meta_set_tutmaz else "")
    K.den("B10", "Her cift RPT'de uzun test dosyalari, her tek RPT'de PUL dosyalari tam", eksik_uzun == 0 and eksik_kisa == 0,
          f"{eksik_uzun + eksik_kisa} dosya eksik" if (eksik_uzun + eksik_kisa) else "")


def b3_darbeler(K):
    Y = K.Y
    Y.append("")
    Y.append("== 3. DARBELER ==")
    gorevler = []
    for (e, c, r, t), uyeler in sorted(K.ZS.items()):
        if t in ("GITT-25",) + tuple(KISA_DOSYALAR) and e in K.ZIP_YOL:
            sirali = [u for _, u in sorted(uyeler)]
            gorevler.append((K.ZIP_YOL[e], (e, c, r), t, sirali))
    if K.a.is_ > 1 and gorevler:
        with ProcessPoolExecutor(max_workers=K.a.is_) as ex:
            sonuc = list(ex.map(isci, gorevler, chunksize=4))
    else:
        sonuc = [isci(g) for g in gorevler]
    gitt = [(k, s) for k, t, s in sonuc if t == "GITT-25"]
    hatali = Counter(s["hata"] for k, s in gitt if "hata" in s)
    gitt_ok = [(k, s) for k, s in gitt if "hata" not in s]
    darbe_sayi = [len(s["darbeler"]) for k, s in gitt_ok]
    baskinlar = Counter(s["baskin"] for k, s in gitt_ok if s["baskin"] is not None)
    tum = [d for k, s in gitt_ok for d in s["darbeler"]]
    Y.append(f"-- 3.1 25 darbeli GITT: {len(gitt)} test dosyasi (parcalar birlestirilmis), okunamayan {len(gitt) - len(gitt_ok)}"
             + (f" ({', '.join(f'{h}: {n}' for h, n in hatali.items())})" if hatali else ""))
    Y.append(f"  test basina darbe sayisi: {ozet3(darbe_sayi)}")
    Y.append(f"  25'ten az: {sum(1 for n in darbe_sayi if n < 25)}, tam 25: {sum(1 for n in darbe_sayi if n == 25)}, "
             f"25'ten cok: {sum(1 for n in darbe_sayi if n > 25)}")
    for (yon, s, ici), n in baskinlar.most_common():
        Y.append(f"  baskin darbe grubu: {yon} isaretli, {sinif_adi(s)} sinifi{'' if ici else ' (sinifa %10 icinde uymuyor)'}"
                 f" -> {n} test")
    Y.append(f"  baskin grup disinda kalan darbe benzeri parca: toplam {sum(s['diger'] for k, s in gitt_ok)} "
             f"({sum(1 for k, s in gitt_ok if s['diger'] > 0)} testte)")
    Y.append(f"  tek ornekli darbe benzeri parca (darbe sayilmadi): toplam {sum(s['tek'] for k, s in gitt_ok)} "
             f"({sum(1 for k, s in gitt_ok if s['tek'] > 0)} testte)")
    Y.append("  (isaret kurali: dosya adi 'discharge' oldugundan baskin isaret desarj akiminin isaretidir)")
    if tum:
        kesik = [d for d in tum if d["sure"] < KESIK_SURE]
        tam = [d for d in tum if d["sure"] >= KESIK_SURE]
        Y.append(f"  darbe sayisi (baskin grup, butun testler): {len(tum)}")
        Y.append(f"  suresi {sayi(KESIK_SURE, 0)} s'den kisa (kesilmis) darbe: {oran(len(kesik), len(tum))}")
        Y.append(f"  ortanca darbe suresi: {sayi(float(np.median([d['sure'] for d in tum])), 1)} s")
        dt2 = [d["dt2"] for d in tum if not math.isnan(d["dt2"])]
        Y.append(f"  darbe baslangicindan sonraki ilk 2 s'de ornekleme araliginin ortancasi: "
                 f"{sayi(float(np.median(dt2)), 3) if dt2 else 'yok'} s")
        for j, (p, tol) in enumerate(NOKTALAR):
            Y.append(f"  {sayi(p, 1)} s (+-{sayi(tol, 2)} s) noktasinda ornegi olan darbe: butun darbelerde "
                     f"{oran(sum(1 for d in tum if d['nokta'][j]), len(tum))}; kesilmemis darbelerde "
                     f"{oran(sum(1 for d in tam if d['nokta'][j]), len(tam))}")
        Y.append(f"  hemen oncesinde akimsiz ornek (|I| <= C/100) bulunan darbe: {oran(sum(1 for d in tum if d['once']), len(tum))}")
        bos = [d["bosluk"] for d in tum if not math.isnan(d["bosluk"])]
        Y.append(f"  son akimsiz ornek ile darbenin ilk ornegi arasindaki surenin ortancasi: "
                 f"{sayi(float(np.median(bos)), 3) if bos else 'yok'} s")
    monoton_degil = sum(1 for k, s in gitt_ok if not s["monoton"])
    K.den("B11", "25 darbeli GITT dosyalari okunuyor, zaman sutunu artan", len(gitt) > 0 and not hatali and monoton_degil == 0,
          f"{len(gitt) - len(gitt_ok)} okunamayan, {monoton_degil} zaman sirasi bozuk dosya" if (hatali or monoton_degil)
          else ("hic dosya yok" if not gitt else ""))
    K.den("B12", "Her 25 darbeli GITT testinde 25 darbe bulundu", bool(darbe_sayi) and all(n == 25 for n in darbe_sayi),
          f"{sum(1 for n in darbe_sayi if n != 25)} testte 25 degil" if any(n != 25 for n in darbe_sayi)
          else ("hic test yok" if not darbe_sayi else ""))

    Y.append("")
    Y.append("-- 3.2 Yuk altinda darbe (PUL, kisa kontrol testi) --")
    pul_sorun = 0
    for t in KISA_DOSYALAR:
        ss = [s for k, tt, s in sonuc if tt == t]
        ok = [s for s in ss if "hata" not in s]
        pul_sorun += (len(ss) - len(ok)) + sum(1 for s in ok if not s["monoton"])
        Y.append(f"  {t}: {len(ss)} dosya, okunamayan {len(ss) - len(ok)}; ornekleme araliginin ortancasi "
                 f"{sayi(float(np.median([s['dt'] for s in ok])), 3) if ok else 'yok'} s")
    K.den("B13", "PUL dosyalari okunuyor, zaman sutunu artan", pul_sorun == 0, f"{pul_sorun} dosyada sorun" if pul_sorun else "")


TANIMLAR = [("max", "en buyuk kayip"), ("son", "son kontrol testindeki kayip")]


def b4_kayip(K):
    Y, ZS = K.Y, K.ZS
    Y.append("")
    Y.append("== 4. KAYIP DERINLIGI (hucrenin kendi 0. set C/10 kapasitesine gore; yalniz esik sinifi) ==")
    Y.append("  Tanim A: hucrenin butun setlerdeki en buyuk kaybi. Tanim B: hucrenin son kontrol testindeki (en buyuk set")
    Y.append("  numarasi) kaybi. Kosul degeri: hucre degerlerinin ortancasi (iki hucrede ikisinin ortalamasi).")
    HK = {}  # (e,c) -> {"max", "son", "ilk": {es: set}, "kalici": {es: set}}  [yalniz bellekte]
    giris_yok, hucre_hata, sonlu_degil = 0, 0, 0
    for k, df in K.OZ.items():
        try:
            s = pd.to_numeric(df[OZET_SET], errors="coerce").to_numpy(float)
            c = pd.to_numeric(df[OZET_C10], errors="coerce").to_numpy(float)
            ok = np.isfinite(s) & np.isfinite(c)
            sonlu_degil += int(np.sum(~ok))
            s, c = s[ok], c[ok]
            sira = np.argsort(s, kind="stable")
            s, c = s[sira].astype(int), c[sira]
            c0 = c[s == 0]
            if len(c0) == 0 or not (c0[0] > 0):
                giris_yok += 1
                continue
            kayip = (c0[0] - c) / c0[0]
            ilk, kalici = {}, {}
            for es in ESIKLER:
                ulas = kayip >= es - ESIK_TOL
                idx = np.flatnonzero(ulas)
                ilk[es] = int(s[idx[0]]) if len(idx) else None
                # kalici: bu setten sonuna kadar hep esikte ya da ustunde
                kal = None
                for j in range(len(ulas) - 1, -1, -1):
                    if not ulas[j]:
                        break
                    kal = int(s[j])
                kalici[es] = kal
            HK[k] = {"max": float(np.max(kayip)), "son": float(kayip[-1]), "ilk": ilk, "kalici": kalici}
        except Exception:
            hucre_hata += 1
    Y.append(f"  kayip hesaplanan hucre: {len(HK)}; giris (0. set) kapasitesi bulunmayan: {giris_yok}; "
             f"hesap hatasi: {hucre_hata}; atilan bos ya da sonlu olmayan ozet satiri: {sonlu_degil}")

    def kosullar(tn):
        KOS = {}
        for e in DENEYLER:
            for T in SICAKLIKLAR:
                hc = [k for k in HK if k[0] == e and _int(K.META.get(k, {}).get("Temp")) == T]
                if not hc:
                    hc = [k for k in HK if k[0] == e and K.OZET.get(k, (None, None))[1] == T]
                KOS[(e, T)] = (float(np.median([HK[k][tn] for k in hc])) if hc else None, hc)
        return KOS
    KOSLAR = {tn: kosullar(tn) for tn, _ in TANIMLAR}
    for es in ESIKLER:
        p = int(round(es * 100))
        Y.append(f"  esik %{p}:              tanim A (en buyuk) | tanim B (son test)")
        sat = defaultdict(list)
        for tn, _ in TANIMLAR:
            KOS = KOSLAR[tn]
            kos_ok = [kt for kt, (m, hc) in KOS.items() if m is not None and m >= es - ESIK_TOL]
            hucre_ok = [k for k in HK if HK[k][tn] >= es - ESIK_TOL]
            iki = [kt for kt, (m, hc) in KOS.items() if sum(1 for k in hc if HK[k][tn] >= es - ESIK_TOL) >= 2]
            bas = "ilk" if tn == "max" else "kalici"
            uzun_sonra = 0
            for k in hucre_ok:
                r0 = HK[k][bas][es]
                if r0 is not None and any(ee == k[0] and cc == k[1] and t == "GITT-25" and r >= r0
                                          for (ee, cc, r, t) in ZS):
                    uzun_sonra += 1
            sat["ulasan kosul"].append(f"{len(kos_ok)} / {sum(1 for v in KOS.values() if v[0] is not None)}")
            sat["  deneye gore"].append(", ".join(f"{e}: {sum(1 for kt in kos_ok if kt[0] == e)}" for e in DENEYLER))
            sat["  sicakliga gore"].append(", ".join(f"{T}: {sum(1 for kt in kos_ok if kt[1] == T)}" for T in SICAKLIKLAR))
            sat["ulasan hucre"].append(f"{len(hucre_ok)} / {len(HK)}")
            sat["en az iki hucresi ulasan kosul"].append(f"{len(iki)}")
            sat["esikten sonra uzun test bulunan hucre"].append(f"{uzun_sonra} / {len(hucre_ok)}")
        for ad, v in sat.items():
            Y.append(f"    {ad:<38} {v[0]} | {v[1]}")
    Y.append("    (esikten sonra uzun test: tanim A'da esige ilk ulasilan RPT, tanim B'de sonuna kadar esikte kalinan ilk RPT;")
    Y.append("     o RPT dahil sonrasinda 25 darbeli GITT dosyasi var)")
    Y.append("  15 kosulun ulastigi en yuksek esik sinifi (ortanca hucre; % kayip), tanim A / tanim B:")
    Y.append("    deney   " + "   ".join(f"{f'{T} degC':<20}" for T in SICAKLIKLAR))
    ayrisan = 0
    for e in DENEYLER:
        hucre = []
        for T in SICAKLIKLAR:
            mA, hc = KOSLAR["max"][(e, T)]
            mB, _ = KOSLAR["son"][(e, T)]
            if mA is None:
                hucre.append("veri yok")
                continue
            sA, sB = esik_sinifi(mA), esik_sinifi(mB)
            ayrisan += int(sA != sB)
            hucre.append(f"{sA} / {sB} (n={len(hc)})")
        Y.append(f"    {e:>5}   " + "   ".join(f"{h:<20}" for h in hucre))
    Y.append(f"  iki tanimin sinifinin ayristigi kosul: {ayrisan}")


def b6_profil(K):
    Y = K.Y
    Y.append("")
    Y.append("== 6. DENEY 4 SURUS PROFILI (ayar dosyasi) ==")
    Y.append("  (plan.md'de izinli: Settings/*.txt cihaza verilen profil tanimidir; .mps okunmaz)")
    if "4" not in K.ZIP_YOL:
        Y.append("  deney 4 zip'i yok")
        return
    z = _zip(K.ZIP_YOL["4"])
    ayarlar = [i for i in z.infolist() if "/Settings/" in i.filename and i.filename.lower().endswith(".txt")]
    if not ayarlar:
        Y.append("  Settings/*.txt bulunamadi")
    for inf in ayarlar:
        Y.append(f"  -- {inf.filename.split('/')[-1]}")
        try:
            with z.open(inf) as f:
                metin = f.read().decode("latin-1")
            Y.extend("    " + s for s in profil_cozumle(metin))
        except Exception as e:
            Y.append(f"    okunamadi ({type(e).__name__})")


def b5_bicim(K):
    K.Y.append("")
    K.Y.append("== 5. BICIM DENETIMLERI ==")
    for kod, ad, ok, neden in K.DEN:
        K.Y.append(f"  {kod} {'GECTI' if ok else 'KALDI'}: {ad}" + (f" -- {neden}" if (not ok and neden) else ""))


RE_SAYI_SATIR = re.compile(r"^\s*[-+]?[\d.,]+(?:[eE][-+]?\d+)?\s*[\t;, ]\s*[-+]?[\d.,]+(?:[eE][-+]?\d+)?\s*$")


def _sayiya(s):
    s = s.strip()
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    return float(s)


def _yazdirilir(s, n=80):
    return "".join(ch if (ch.isprintable() and ord(ch) < 128) else "?" for ch in s)[:n]


def profil_cozumle(metin):
    """Surus profili ayar dosyasi (zaman, akim). Her satirin akimi bir sonraki satira kadar
    uygulanir sayilir; son satirin suresi satir araliklarinin ortancasi alinir.
    Birim yalniz sutun adindan alinir; isaret kurali dosyada yazmiyorsa BELIRSIZ."""
    basliklar, veri = [], []
    for s in metin.splitlines():
        if not s.strip():
            continue
        if RE_SAYI_SATIR.match(s):
            p = re.split(r"[\t;]", s.strip()) if ("\t" in s or ";" in s) else s.split()
            p = [x.strip() for x in p if x.strip() != ""]
            if len(p) == 2:
                veri.append((_sayiya(p[0]), _sayiya(p[1])))
                continue
        basliklar.append(s.strip())
    out = [f"veri satiri: {len(veri)}; baslik/aciklama satiri: {len(basliklar)}"]
    # sutun basligi: "ad/birim" bicimli iki alanli ilk satir
    sut = []
    for b in basliklar:
        alan = [x.strip() for x in re.split(r"\t|;", b.lstrip("#").strip())]
        if len(alan) == 2 and all("/" in x for x in alan):
            sut = alan
            break
    out.append("sutun adlari: " + (" | ".join(_yazdirilir(x, 40) for x in sut) if sut else "YOK"))
    zb = sut[0].split("/", 1)[1].strip().lower() if sut else None
    ab = sut[1].split("/", 1)[1].strip().lower() if sut else None
    carpan = {"a": 1000.0, "ma": 1.0}.get(ab)
    if len(veri) < 2:
        out.append("yeterli veri satiri yok")
        return out
    t = np.array([v[0] for v in veri])
    i = np.array([v[1] for v in veri])
    if not (np.all(np.isfinite(t)) and np.all(np.isfinite(i))):
        out.append("sonlu olmayan deger var; hesap yapilmadi")
        return out
    dt = np.diff(t)
    if np.any(dt <= 0):
        out.append("zaman sutunu artan degil; hesap yapilmadi")
        return out
    w = np.concatenate([dt, [float(np.median(dt))]])
    T = float(w.sum())
    out.append(f"profil suresi: {sayi(T, 1)} s" if zb == "s" else f"profil suresi: {sayi(T, 1)} (zaman birimi BELIRSIZ)")
    eksi, arti, sifir = i < 0, i > 0, i == 0
    out.append(f"zaman payi: eksi akimli {sayi(100 * w[eksi].sum() / T, 1)} %, arti akimli "
               f"{sayi(100 * w[arti].sum() / T, 1)} %, sifir {sayi(100 * w[sifir].sum() / T, 1)} %")
    aciklama = " ".join(basliklar).lower()
    if re.search(r"(discharg\w*|desarj)\s*(is|=|:)?\s*(negative|negatif|eksi|<\s*0)", aciklama):
        isaret = "eksi = desarj (dosyadaki aciklamaya gore)"
    elif re.search(r"(discharg\w*|desarj)\s*(is|=|:)?\s*(positive|pozitif|arti|>\s*0)", aciklama):
        isaret = "arti = desarj (dosyadaki aciklamaya gore)"
    else:
        isaret = "BELIRSIZ (dosyada yazmiyor); desarj/sarj kesimleri isarete gore 'eksi' ve 'arti' diye verildi"
    out.append(f"isaret kurali: {isaret}")
    if carpan is None:
        out.append("akim birimi BELIRSIZ; C cinsinden degerler hesaplanmadi")
        return out
    c = carpan / C_NOM_MAH

    def ort(m, f=lambda x: x):
        return float((f(i[m]) * w[m]).sum() / w[m].sum()) * c if w[m].sum() > 0 else float("nan")
    out.append(f"eksi akimli kesimler: ortalama akim {sayi(ort(eksi), 4)} C, ortalama |I| {sayi(ort(eksi, np.abs), 4)} C")
    out.append(f"arti akimli kesimler: ortalama akim {sayi(ort(arti), 4)} C")
    out.append(f"butun profil: ortalama akim {sayi(float((i * w).sum() / T) * c, 4)} C, karekok ortalama "
               f"{sayi(math.sqrt(float((i ** 2 * w).sum() / T)) * c, 4)} C  (C = {sayi(C_NOM_MAH, 0)} mAh)")
    return out


# ---------------------------------------------------------------- ana akis
BOLUMLER = [
    ("1.1", "envanter: record.json", b11_record),
    ("1.2", "envanter: meta veri", b12_meta),
    ("1.3", "envanter: zip icerikleri", b13_zipler),
    ("1.4", "envanter: kosul basina hucre", b14_hucreler),
    ("1.5", "envanter: ham adlar", b15_ham),
    ("2.1", "kontrol testleri: ozet okuma", b21_ozet_oku),
    ("2.2", "kontrol testleri: sayimlar", b22_kontrol),
    ("3", "darbeler", b3_darbeler),
    ("4", "kayip derinligi", b4_kayip),
    ("6", "surus profili", b6_profil),
    ("5", "bicim denetimleri", b5_bicim),
]


def _calistir(K, kod, ad, fn):
    K.dosya = None
    try:
        _sinama_kancasi(kod)
        fn(K)
    except Exception as e:  # yalniz istisna turu ve dosya adi; ileti yazilmaz
        yer = f", dosya: {K.dosya}" if K.dosya else ""
        K.Y.append(f"  KALDI (bolum hatasi: {type(e).__name__}{yer}) -- bolum {kod} ({ad}) yarim kaldi")
        if kod != "5":
            K.DEN.append((f"BH{kod}", f"Bolum {kod} ({ad}) hatasiz tamamlandi", False,
                          f"bolum hatasi: {type(e).__name__}"))


def _yaz(yol, Y):
    with open(yol, "w", encoding="utf-8") as f:
        f.write("\n".join(Y) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("veri")
    ap.add_argument("record")
    ap.add_argument("cikti")
    ap.add_argument("--is", dest="is_", type=int, default=1)
    ap.add_argument("--meta", default=None)
    a = ap.parse_args()
    _yaz(a.cikti, ["ON DENETIM BITMEDI (betik calisiyor ya da beklenmedik bicimde durdu)"])  # yol yazilabilir mi

    K = SimpleNamespace(a=a, Y=[], DEN=[], dosya=None, ziplar={}, META={}, ZS=defaultdict(list), OZET={},
                        HAM_RPT=defaultdict(set), HAM_PARCA=Counter(), HAM_KANAL_UYMAZ=Counter(),
                        HAM_RIG_UYMAZ=Counter(), ZIP_YOL={}, HUCRELER=[], OZ={})
    K.den = lambda kod, ad, gecti, neden="": K.DEN.append((kod, ad, gecti, neden))
    K.Y.append("ON DENETIM: Kirkaldy ve ark. 2024 (Zenodo 10637534 v1); betik surumu 2")
    K.Y.append("Yalniz sayim, sinif ve bicim sonucu; olcum degeri yazilmaz. Bolum sirasi: 1, 2, 3, 4, 6, 5.")
    K.Y.append("")
    try:
        for kod, ad, fn in BOLUMLER:
            _calistir(K, kod, ad, fn)
    except BaseException as e:  # KeyboardInterrupt vb.: yine de yaz
        K.Y.append(f"BETIK DURDU: {type(e).__name__}; buraya kadarki bolumler yazildi")
        _yaz(a.cikti, K.Y)
        raise
    _yaz(a.cikti, K.Y)
    print("yazildi:", a.cikti)


if __name__ == "__main__":
    main()
