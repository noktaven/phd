# ortak.py — dondurulmus ortak kod (on isleme, kestiriciler, olcutler). sina.py ve uret_parametreler.py bunu kullanir.
#
# Bu dosya, gelistirme sirasinda egitim cozumlemelerinde kullanilan su parcalarin degistirilmeden art arda eklenmesiyle kuruldu:
#   betik/lib_v3.py        on isleme: okuma ve denetimler, sicaklik duzeltmesi, eksik/aykiri kurallari, normalizasyon,
#                          olculen egrilerde ara deger, sabit kayip duzeyi degeri, teyitli esik gecisi
#   betik/lib_model_v1.py  q tabanlari, tasarim ozellikleri, agirlikli ridge uydurma, kestirim, dilim dengeli kosul puani
#   betik/lib_s3_v1.py     S3: hucre gecisleri, kosul duzeyi, sansurlu uyum indeksi, sira uyumu
#   betik/lib_s2_v1.py     S2: bootstrap, isaret-cevirme p, kopya tabani, ikiz kestirimi, eslestirilmis karsilastirma, karar metinleri
#   betik/lib_son_v2.py    egitimden parametre uretimi, S3 esikleri, nokta tablosu (butun kestiriciler), S2 ve S3 tablolari
# Her parcanin basindaki dizge o parcanin belgesidir. Sabitler bu dosyadadir; sinama verisine gore hicbir sey ayarlanmaz.
# Tanimlar: secim_kurali.md, olcutler_egitim.md, olcutler.md, sinanacaklar.md.
"""Ortak islevler, surum 3 (v1 farki: hucre adi kalibinda bastaki sifir sayisi serbest; lib_v2 bu degisikligi icermiyor, kullanilmadi).

On isleme (eksik/aykiri kurallari, sicaklik duzeltmesi, normalizasyon), kopya egrilerinde ara deger,
sabit kayip duzeyi degeri, esik gecis ani. Egitim ve sinama verisine ayni islevler uygulanir.
Bu dosyada hicbir sey sinama verisine gore ayarlanmaz; sabitler asagida ve gerekceleri karar gunlugunde.
"""
import re
import numpy as np
import pandas as pd

GEREKLI_SUTUNLAR = ["hucre", "cu", "gun", "efc", "cap_Ah", "soc", "gecikme_h", "t_pls", "R_10ms", "R_100ms", "R_1s", "R_10s",
                    "Rd_1s", "r_ref_10ms", "r_ref_1s_kayit", "Z_ref", "t_eis", "parameter_id", "parameter_nr"]
KOSUL_SUTUNLARI = ["parameter_id", "tur", "T", "age_soc", "age_profile", "soc_min", "soc_max", "soc_ort", "dod", "chg", "dch", "dch_olcum"]

T_REF = 25.0          # darbe basvuru sicakligi (C)
T_SAPMA_MAX = 4.0     # |t - 25| bundan buyukse direnc olcumu gecersiz (duzeltme egitimde yalniz ~+-3 C icinde sinandi)
Q_MIN, Q_MAX = -0.05, 0.90   # bu araligin disindaki kapasite kaybi gecersiz sayilir
SICRAMA_ESIK = 0.15   # yalitilmis sicrama kurali: |y_i - ort(y_{i-1}, y_{i+1})| > 0.15
SICRAMA_KOMSU = 0.15  # ... ve |y_{i+1} - y_{i-1}| < 0.15
SICRAMA_QBOSLUK = 0.05  # ... ve q_{i+1} - q_{i-1} < 0.05
SK_DT_MIN = 1.0       # sicaklik katsayisi kestiriminde |dt| alt siniri (C)
SK_QBOSLUK = 0.05     # sicaklik katsayisi kestiriminde komsu CU'lar arasi en buyuk q boslugu
HUCRE_RE = re.compile(r"^P0*(\d+)-(\d+)$")   # P<kosul>-<kopya>; bastaki sifir sayisi serbest


class VeriHatasi(Exception):
    pass


def oku_cu(yol):
    d = pd.read_csv(yol)
    eksik = [c for c in GEREKLI_SUTUNLAR if c not in d.columns]
    if eksik:
        raise VeriHatasi(f"{yol}: eksik sutun(lar): {eksik}")
    fazla = [c for c in d.columns if c not in GEREKLI_SUTUNLAR]
    if fazla:
        raise VeriHatasi(f"{yol}: beklenmeyen sutun(lar): {fazla}")
    if len(d) == 0:
        raise VeriHatasi(f"{yol}: bos dosya")
    for c in ["hucre", "cu", "soc", "parameter_id", "parameter_nr", "gun", "efc"]:
        if d[c].isna().any():
            raise VeriHatasi(f"{yol}: {c} sutununda bos deger var")
    for c in GEREKLI_SUTUNLAR:
        if c != "hucre" and not pd.api.types.is_numeric_dtype(d[c]):
            raise VeriHatasi(f"{yol}: {c} sutunu sayisal degil")
    d = d.copy()
    d["hucre"] = d["hucre"].astype(str)
    for c in ["cu", "soc", "parameter_id", "parameter_nr"]:
        v = d[c].astype(float)
        if not np.all(np.isfinite(v)) or not np.all(v == np.round(v)):
            raise VeriHatasi(f"{yol}: {c} tam sayi degil")
        d[c] = np.round(v).astype(int)
    # hucre adi ile kosul/kopya numarasi tutarli mi
    for h, p, n in d[["hucre", "parameter_id", "parameter_nr"]].drop_duplicates().itertuples(index=False):
        m = HUCRE_RE.match(h)
        if not m or int(m.group(1)) != p or int(m.group(2)) != n:
            raise VeriHatasi(f"{yol}: hucre adi ile parameter_id/parameter_nr tutarsiz: {h}, {p}, {n}")
    if d.duplicated(["hucre", "cu", "soc"]).any():
        raise VeriHatasi(f"{yol}: yinelenen (hucre, cu, soc) satiri var")
    return d


def oku_kosul(yol):
    k = pd.read_csv(yol)
    eksik = [c for c in KOSUL_SUTUNLARI if c not in k.columns]
    if eksik:
        raise VeriHatasi(f"{yol}: eksik sutun(lar): {eksik}")
    k = k.copy()
    v = k["parameter_id"].astype(float)
    if not np.all(v == np.round(v)):
        raise VeriHatasi(f"{yol}: parameter_id tam sayi degil")
    k["parameter_id"] = np.round(v).astype(int)
    if k["parameter_id"].duplicated().any():
        raise VeriHatasi(f"{yol}: yinelenen parameter_id")
    return k.set_index("parameter_id", drop=False)


def sicaklik_sutunu(kol):
    return "t_eis" if kol == "Z_ref" else "t_pls"


def sicaklik_katsayisi(d, kol, soc):
    """b: d ln R / dT (1/C). Ic nokta i (ardisik CU'lar), dt = t_i - ort(t_{i-1}, t_{i+1}), dv ayni bicimde ln R icin;
    |dt| > SK_DT_MIN ve komsular arasi q boslugu < SK_QBOSLUK olan noktalarda b = sum(dv*dt)/sum(dt^2). Yalniz egitim verisiyle cagrilir."""
    tcol = sicaklik_sutunu(kol)
    s = d[d.soc == soc].sort_values(["hucre", "cu"])
    cap0 = s[s.cu == 0].set_index("hucre").cap_Ah
    dv, dt = [], []
    for h, g in s.groupby("hucre", sort=True):
        if h not in cap0.index:
            continue
        v = np.log(g[kol].values.astype(float)); t = g[tcol].values.astype(float); cu = g.cu.values
        q = 1 - g.cap_Ah.values / cap0[h]
        for i in range(1, len(g) - 1):
            if cu[i + 1] - cu[i - 1] != 2:
                continue
            if not np.isfinite(v[i - 1] + v[i] + v[i + 1] + t[i - 1] + t[i] + t[i + 1]):
                continue
            if max(abs(t[i - 1] - T_REF), abs(t[i] - T_REF), abs(t[i + 1] - T_REF)) > T_SAPMA_MAX:
                continue
            if not (q[i + 1] - q[i - 1] < SK_QBOSLUK):
                continue
            a = t[i] - 0.5 * (t[i - 1] + t[i + 1])
            if abs(a) > SK_DT_MIN:
                dt.append(a); dv.append(v[i] - 0.5 * (v[i - 1] + v[i + 1]))
    dv, dt = np.array(dv), np.array(dt)
    if len(dt) < 10:
        raise VeriHatasi(f"sicaklik katsayisi icin yeterli nokta yok: {kol} soc{soc} n={len(dt)}")
    b = float((dv * dt).sum() / (dt ** 2).sum())
    art = dv - b * dt
    se = float(np.sqrt((art ** 2).sum() / (len(dt) - 1) / (dt ** 2).sum()))
    return {"kol": kol, "soc": int(soc), "b": b, "se": se, "n": int(len(dt)), "dt_min": float(dt.min()), "dt_max": float(dt.max())}


def hazirla(d, kol, soc, b, norm="N1", c_norm=None, b_norm=None):
    """On isleme. Girdi: oku_cu ciktisi. Cikti: (tablo, gunluk).

    tablo: hucre basina CU satirlari (cu=0 dahil): hucre, pid, nr, cu, gun, efc, cap, q, t, R, R25, y, gecerli, aykiri, kullan.
      R25 = R * exp(-b * (t - 25));  y = ln(R25 / R0);  q = 1 - cap / cap(CU0).
      gecerli: direnc olcumu gecerli (sonlu, > 0, sicaklik sonlu ve |t-25| <= T_SAPMA_MAX).
      aykiri: yalitilmis sicrama kurali (asagida). kullan = gecerli & ~aykiri & cu > 0 (uydurmaya ve hataya giren noktalar).
    Normalizasyon noktasi cu == 0 satiridir (tanim geregi y = 0; ne uydurmaya ne hataya girer).
      norm == "N1": R0 = R25(kol, CU0).
      norm == "N2": R0 = Rd_1s25(CU0) * exp(c_norm)  (yalniz kol == R_1s icin; b_norm: Rd_1s sicaklik katsayisi).
    Normalizasyon noktasi gecersiz olan hucre tumuyle disarida kalir ve gunluge yazilir.
    gunluk: (hucre, cu, neden) satirlari.
    """
    tcol = sicaklik_sutunu(kol)
    s = d[d.soc == soc].sort_values(["hucre", "cu"]).reset_index(drop=True)
    if len(s) == 0:
        raise VeriHatasi(f"soc == {soc} satiri yok")
    gunluk = []
    parcalar = []
    for h, g in s.groupby("hucre", sort=True):
        pid = int(g.parameter_id.iloc[0]); nr = int(g.parameter_nr.iloc[0])
        g0 = g[g.cu == 0]
        if len(g0) != 1:
            gunluk.append((h, 0, "normalizasyon noktasi (cu=0) yok; hucre disarida")); continue
        cap0 = float(g0.cap_Ah.iloc[0])
        if norm == "N1":
            r0 = float(g0[kol].iloc[0]); t0 = float(g0[tcol].iloc[0]); b0 = b
        elif norm == "N2":
            if kol != "R_1s" or c_norm is None or b_norm is None:
                raise VeriHatasi("N2 normalizasyonu yalniz R_1s icin ve c_norm, b_norm ile tanimli")
            r0 = float(g0["Rd_1s"].iloc[0]); t0 = float(g0["t_pls"].iloc[0]); b0 = b_norm
        else:
            raise VeriHatasi(f"bilinmeyen normalizasyon: {norm}")
        if not (np.isfinite(cap0) and cap0 > 0):
            gunluk.append((h, 0, "cu=0 kapasitesi gecersiz; hucre disarida")); continue
        if not (np.isfinite(r0) and r0 > 0 and np.isfinite(t0) and abs(t0 - T_REF) <= T_SAPMA_MAX):
            gunluk.append((h, 0, "cu=0 direnci ya da sicakligi gecersiz; hucre disarida")); continue
        lr0 = np.log(r0) - b0 * (t0 - T_REF) + (c_norm if norm == "N2" else 0.0)
        cap = g.cap_Ah.values.astype(float)
        capok = np.isfinite(cap) & (cap > 0)
        q = np.where(capok, 1 - cap / cap0, np.nan)
        qok = capok & (q >= Q_MIN) & (q <= Q_MAX)
        for cu_, ok in zip(g.cu.values, qok):
            if not ok:
                gunluk.append((h, int(cu_), "kapasite gecersiz ya da kayip aralik disi; satir disarida"))
        R = g[kol].values.astype(float); t = g[tcol].values.astype(float)
        gec = np.isfinite(R) & (R > 0) & np.isfinite(t)
        gec2 = gec & (np.abs(np.where(np.isfinite(t), t, T_REF) - T_REF) <= T_SAPMA_MAX)
        for cu_, a, c, ok in zip(g.cu.values, gec, gec2, qok):
            if not ok:
                continue
            if not a:
                gunluk.append((h, int(cu_), "direnc ya da sicaklik eksik; olcum gecersiz"))
            elif not c:
                gunluk.append((h, int(cu_), "darbe sicakligi 25 C'den 4 C'den fazla sapmis; olcum gecersiz"))
        with np.errstate(invalid="ignore", divide="ignore"):
            lR25 = np.where(gec2, np.log(np.where(gec2, R, 1.0)) - b * (np.where(gec2, t, T_REF) - T_REF), np.nan)
        y = lR25 - lr0
        p = pd.DataFrame({"hucre": h, "pid": pid, "nr": nr, "cu": g.cu.values.astype(int), "gun": g.gun.values.astype(float),
                          "efc": g.efc.values.astype(float), "cap": cap, "q": q, "t": t, "R": R, "R25": np.exp(lR25), "y": y,
                          "gecerli": gec2})
        p = p[qok].reset_index(drop=True)
        if norm == "N1":
            p.loc[p.cu == 0, "y"] = 0.0
        # yalitilmis sicrama kurali (gecerli noktalar dizisinde, bir kez)
        ayk = np.zeros(len(p), dtype=bool)
        idx = np.where(p.gecerli.values)[0]
        yy = p.y.values; qq = p.q.values
        for j in range(1, len(idx) - 1):
            i0, i1, i2 = idx[j - 1], idx[j], idx[j + 1]
            if (abs(yy[i1] - 0.5 * (yy[i0] + yy[i2])) > SICRAMA_ESIK and abs(yy[i2] - yy[i0]) < SICRAMA_KOMSU
                    and (qq[i2] - qq[i0]) < SICRAMA_QBOSLUK):
                ayk[i1] = True
                gunluk.append((h, int(p.cu.values[i1]), "yalitilmis sicrama; aykiri isaretlendi"))
        p["aykiri"] = ayk
        p["kullan"] = p.gecerli & ~p.aykiri & (p.cu > 0)
        parcalar.append(p)
    if not parcalar:
        raise VeriHatasi("on islemeden sonra hic hucre kalmadi")
    tablo = pd.concat(parcalar, ignore_index=True)
    gunluk = pd.DataFrame(gunluk, columns=["hucre", "cu", "neden"])
    return tablo, gunluk


def hucre_egrisi(g):
    """Bir hucrenin olculen egrisi: CU0 (q=0, y=0) ile kullanilan noktalar, CU sirasinda. Donus: (q, y)."""
    m = (g.cu.values == 0) | g.kullan.values
    return g.q.values[m].astype(float), g.y.values[m].astype(float)


def egride_aradeger(qq, q, y):
    """Olculen egride q ekseninde dogrusal ara deger (ln oran). Egri CU sirasindadir; q tekduze olmayabilir.
    Kural: qq'yu saran ilk ardisik nokta cifti (q[i-1] <= qq <= q[i] ya da tersi) kullanilir; dis deger yok.
    Donus: (deger, bosluk) ya da (nan, nan)."""
    n = len(q)
    for i in range(1, n):
        a, b_ = q[i - 1], q[i]
        lo, hi = (a, b_) if a <= b_ else (b_, a)
        if lo <= qq <= hi:
            if hi == lo:
                return 0.5 * (y[i - 1] + y[i]), 0.0
            w = (qq - a) / (b_ - a)
            return y[i - 1] + w * (y[i] - y[i - 1]), hi - lo
    return np.nan, np.nan


def kopyalardan_kestir(qq, egriler):
    """Parametresiz kestirim: verilen egrilerin (kopyalarin) qq'daki ara degerlerinin ortalamasi.
    Yalniz qq'yu kapsayan egriler katilir. Donus: (ortalama ln oran, katilan egri sayisi, en buyuk bosluk)."""
    v, g = [], []
    for (q, y) in egriler:
        a, b_ = egride_aradeger(qq, q, y)
        if np.isfinite(a):
            v.append(a); g.append(b_)
    if not v:
        return np.nan, 0, np.nan
    return float(np.mean(v)), len(v), float(np.max(g))


def duzey_degeri(q, y, qs, bosluk_max=None):
    """Hucre egrisinin sabit kayip duzeyi qs'teki degeri: qs'i ilk asan ardisik cift (q[i-1] < qs <= q[i]) arasinda dogrusal.
    bosluk_max verilmisse q[i] - q[i-1] bunu asarsa deger yok. Dis deger yok."""
    for i in range(1, len(q)):
        if q[i - 1] < qs <= q[i]:
            gap = q[i] - q[i - 1]
            if bosluk_max is not None and gap > bosluk_max:
                return np.nan
            return y[i - 1] + (qs - q[i - 1]) / gap * (y[i] - y[i - 1])
    return np.nan


def gecis_ani(t, v, esik):
    """Teyitli esik gecisi. t: zaman, v: deger (CU sirasinda, yalniz gecerli noktalar; NaN yok).
    Gecis indisi: v[i] >= esik olan ve (i son nokta ya da v[i+1] >= esik) ilk i >= 1. Gecis ani t ekseninde dogrusal ara deger.
    Donus: (ulasti: bool, an ya da son gozlem zamani)."""
    n = len(v)
    if n == 0:
        return False, np.nan
    for i in range(1, n):
        if v[i] >= esik and (i == n - 1 or v[i + 1] >= esik):
            if v[i - 1] >= esik:   # onceki nokta teyitsiz bir asimdi; gecis o noktada sayilir
                return True, float(t[i - 1])
            w = (esik - v[i - 1]) / (v[i] - v[i - 1])
            return True, float(t[i - 1] + w * (t[i] - t[i - 1]))
    return False, float(t[n - 1])
"""Model islevleri, surum 1 (dondurmada ortak.py icine alinacak): q tabanlari, tasarim ozellikleri, agirlikli ridge uydurma,
kestirim, dilim dengeli puan. Butun adaylar katsayilarinda dogrusaldir (dondurma/secim_kurali.md)."""
import numpy as np
import pandas as pd

DILIM = 0.05
BIRINCIL_UST = 0.30
DERIN_UST = 0.50
DCH_ARALIK = (0.33, 1.0)
T_DUZEYLERI = (0.0, 10.0, 25.0, 40.0)
CHG_DUZEYLERI = (0.33, 1.0, 1.67)
TABANLAR = ("P1", "P2", "H3", "P3", "P4", "H5")
KUMELER = {"M0": (), "M1": ("Tk",), "M2": ("Tk", "cn"), "M3": ("Tk", "ck"), "M4": ("Tk", "cn", "W"), "M5": ("Tk", "ck", "W"),
           "M6": ("Tk", "cn", "W", "dn"), "M7": ("Tk", "ck", "W", "dn"), "M8": ("Tk", "cn", "W", "TkXcn"),
           "M9": ("Tk", "cn", "W", "dn", "TkXcn"), "M10": ("Tn2", "cn", "W"), "M11": ("cn", "W"), "M12": ("Tk", "W"),
           "M13": ("Tk", "cn", "TkXcn")}


class ModelHatasi(Exception):
    pass


def dilim_no(q):
    """0.05'lik dilim numarasi: (0, 0.05] -> 1, (0.05, 0.10] -> 2, ...; q <= 0 -> 0."""
    q = np.asarray(q, float)
    return np.maximum(0, np.ceil(np.round(q / DILIM, 9))).astype(int)


def taban(q, ad):
    q = np.asarray(q, float)
    if ad in ("P1", "P2", "P3", "P4"):
        return np.column_stack([q ** k for k in range(1, int(ad[1]) + 1)])
    if ad == "H3":
        return np.column_stack([q, np.maximum(0, q - 0.15), np.maximum(0, q - 0.30)])
    if ad == "H5":
        return np.column_stack([q, np.maximum(0, q - 0.10), np.maximum(0, q - 0.20), np.maximum(0, q - 0.30), np.maximum(0, q - 0.40)])
    raise ModelHatasi(f"bilinmeyen taban: {ad}")


def _yakin(a, b):
    return abs(float(a) - float(b)) < 1e-6


def ozellik_vektoru(satir, kume):
    """Bir tasarim satirindan (T, soc_min, soc_max, chg, dch) ozellik vektoru. Yalniz sayisal tasarim degerleri kullanilir.
    Donus: (deger listesi, ad listesi). Kategorik kodlanan bir degiskende egitimde olmayan deger -> ModelHatasi."""
    bloklar = KUMELER[kume]
    T = float(satir["T"]); chg = float(satir["chg"]); dch = float(satir["dch"])
    smin = float(satir["soc_min"]); smax = float(satir["soc_max"])
    v, ad = [], []
    tk = None; cn = None
    if "Tk" in bloklar or "TkXcn" in bloklar:
        if not any(_yakin(T, t) for t in T_DUZEYLERI):
            raise ModelHatasi(f"sicaklik egitim duzeylerinde degil: {T}")
        tk = [1.0 if _yakin(T, t) else 0.0 for t in T_DUZEYLERI[1:]]
    if "cn" in bloklar or "TkXcn" in bloklar:
        if not (CHG_DUZEYLERI[0] - 1e-6 <= chg <= CHG_DUZEYLERI[-1] + 1e-6):
            raise ModelHatasi(f"sarj akimi egitim araliginin disinda: {chg}")
        cn = (chg - 0.33) / 1.34
    if "Tk" in bloklar:
        v += tk; ad += ["T10", "T25", "T40"]
    if "Tn2" in bloklar:
        if not (T_DUZEYLERI[0] - 1e-6 <= T <= T_DUZEYLERI[-1] + 1e-6):
            raise ModelHatasi(f"sicaklik egitim araliginin disinda: {T}")
        v += [T / 40.0, (T / 40.0) ** 2]; ad += ["t", "t2"]
    if "cn" in bloklar:
        v += [cn]; ad += ["cn"]
    if "ck" in bloklar:
        if not any(_yakin(chg, c) for c in CHG_DUZEYLERI):
            raise ModelHatasi(f"sarj akimi egitim duzeylerinde degil: {chg}")
        v += [1.0 if _yakin(chg, 1.0) else 0.0, 1.0 if _yakin(chg, 1.67) else 0.0]; ad += ["c1.0", "c1.67"]
    if "W" in bloklar:
        if not (_yakin(smax, 100) or _yakin(smax, 90)) or not (_yakin(smin, 0) or _yakin(smin, 10)):
            raise ModelHatasi(f"pencere egitim duzeylerinde degil: {smin}-{smax}")
        v += [1.0 if _yakin(smax, 100) else 0.0, 1.0 if _yakin(smin, 0) else 0.0]; ad += ["smax100", "smin0"]
    if "dn" in bloklar:
        dk = min(max(dch, DCH_ARALIK[0]), DCH_ARALIK[1])
        v += [(dk - 0.33) / 0.67]; ad += ["dn"]
    if "TkXcn" in bloklar:
        v += [t_ * cn for t_ in tk]; ad += ["T10xcn", "T25xcn", "T40xcn"]
    return v, ad


def ozellik_tablosu(kosul, kume):
    """kosul: tasarim tablosu (index parameter_id). Donus: (sozluk pid -> np.array, ad listesi)."""
    X = {}; ad = []
    for pid, s in kosul.iterrows():
        v, ad = ozellik_vektoru(s, kume)
        X[int(pid)] = np.array(v, float)
    return X, ad


def tasarim_matrisi(q, X, tb, sabit):
    """q: (n,), X: (n, f) ozellik satirlari. Sutun sirasi: [a0], taban_j (j=1..J), sonra her j icin taban_j*x_f.
    Donus: (Z, cezali maske)."""
    B = taban(q, tb); n, J = B.shape
    cols = []; pen = []
    if sabit:
        cols.append(np.ones(n)); pen.append(False)
    for j in range(J):
        cols.append(B[:, j]); pen.append(False)
    f = X.shape[1] if X.ndim == 2 else 0
    for j in range(J):
        for k in range(f):
            cols.append(B[:, j] * X[:, k]); pen.append(True)
    return np.column_stack(cols), np.array(pen, bool)


def uydur(Z, y, w, pen, lam):
    """Agirlikli ridge: min sum w (y - Z b)^2 / sum w + lam * sum_j s_j^2 b_j^2 (yalniz cezali sutunlar); s_j^2 = agirlikli kare ortalama."""
    w = np.asarray(w, float); W = w / w.sum()
    sw = np.sqrt(W)
    A = Z * sw[:, None]; r = y * sw
    if lam > 0 and pen.any():
        s2 = (W[:, None] * Z ** 2).sum(0)
        D = np.sqrt(lam * s2) * pen
        A = np.vstack([A, np.diag(D)[pen]]); r = np.concatenate([r, np.zeros(int(pen.sum()))])
    beta, *_ = np.linalg.lstsq(A, r, rcond=None)
    if not np.all(np.isfinite(beta)):
        raise ModelHatasi("sonlu olmayan katsayi")
    return beta


def nokta_agirliklari(pid, q):
    """Her noktaya 1/(kendi kosulunun kendi dilimindeki nokta sayisi)."""
    df = pd.DataFrame({"pid": np.asarray(pid), "b": dilim_no(q)})
    n = df.groupby(["pid", "b"]).b.transform("size").values
    return 1.0 / n


def model_uydur(noktalar, kosul, kume, tb, sabit, lam):
    """noktalar: DataFrame(pid, q, y) (yalniz kullanilan noktalar). Donus: parametre sozlugu."""
    Xs, ad = ozellik_tablosu(kosul.loc[sorted(noktalar.pid.unique())], kume)
    X = np.array([Xs[int(p)] for p in noktalar.pid.values]).reshape(len(noktalar), -1)
    Z, pen = tasarim_matrisi(noktalar.q.values, X, tb, sabit)
    w = nokta_agirliklari(noktalar.pid.values, noktalar.q.values)
    beta = uydur(Z, noktalar.y.values.astype(float), w, pen, lam)
    return {"kume": kume, "taban": tb, "sabit": bool(sabit), "lam": float(lam), "ozellik_adlari": list(ad),
            "beta": [float(b) for b in beta], "n_param": int(len(beta)), "n_nokta": int(len(noktalar)), "n_kosul": int(noktalar.pid.nunique())}


def model_kestir(par, q, satir, q_max=None):
    """Bir tasarim satiri icin q dizisinde y kestirimi. q, [0, q_max] araligina kirpilir (q_max verilmisse)."""
    q = np.asarray(q, float)
    qk = np.clip(q, 0.0, q_max if q_max is not None else np.inf)
    v, ad = ozellik_vektoru(satir, par["kume"])
    if list(ad) != list(par["ozellik_adlari"]):
        raise ModelHatasi("ozellik adlari parametre dosyasiyla uyusmuyor")
    X = np.tile(np.array(v, float), (len(qk), 1)) if len(v) else np.zeros((len(qk), 0))
    Z, _ = tasarim_matrisi(qk, X, par["taban"], par["sabit"])
    beta = np.array(par["beta"], float)
    if Z.shape[1] != len(beta):
        raise ModelHatasi("katsayi sayisi tasarim matrisiyle uyusmuyor")
    return Z @ beta


def kosul_puani(pid, q, e, alt=0.0, ust=BIRINCIL_UST):
    """Dilim dengeli puan. Donus: DataFrame index=pid: E (dilim RMSE ortalamasi), yan (dilim ortalama hatalarinin ortalamasi),
    n_dilim, n_nokta. Yalniz alt < q <= ust ve sonlu e."""
    pid = np.asarray(pid); q = np.asarray(q, float); e = np.asarray(e, float)
    m = np.isfinite(e) & (q > alt) & (q <= ust + 1e-12)
    df = pd.DataFrame({"pid": pid[m], "b": dilim_no(q[m]), "e": e[m]})
    if len(df) == 0:
        return pd.DataFrame(columns=["E", "yan", "n_dilim", "n_nokta"])
    g = df.groupby(["pid", "b"]).e.agg(rmse=lambda v: float(np.sqrt(np.mean(v ** 2))), ort="mean", n="size").reset_index()
    o = g.groupby("pid").agg(E=("rmse", "mean"), yan=("ort", "mean"), n_dilim=("b", "size"), n_nokta=("n", "sum"))
    return o


def tekduze_mi(par, satirlar, q_max, tolerans=0.02):
    """Tekduzelik denetimi: q = 0..0.50 (0.01 adim) izgarasinda, q >= 0.05 bolgesinde y, daha kucuk q'daki en buyuk degerinden
    tolerans'tan fazla dusuyor mu. Donus: (bool, en buyuk dusus)."""
    qg = np.round(np.arange(0, 0.5001, 0.01), 2)
    enb = 0.0
    for _, s in satirlar.iterrows():
        y = model_kestir(par, qg, s, q_max)
        cm = np.maximum.accumulate(y)
        d = (cm - y)[qg >= 0.05]
        enb = max(enb, float(d.max()))
    return enb <= tolerans, enb
"""S3 islevleri, surum 1 (dondurmada ortak.py icine alinacak): hucre gecis anlari, kosul duzeyi, sansurlu uyum olculeri."""
import numpy as np
import pandas as pd
from scipy import stats


def hucre_gecisi(g, tur, esik, eksen, gecis_ani, y_sutun="y", maske=None):
    """Bir hucrenin (on islenmis satirlari, CU sirasinda) esik gecisi.
    tur == "q": dizi kapasitesi gecerli butun CU'lar, v = q. tur == "y": dizi CU0 ile kullanilan noktalar, v = y_sutun.
    maske verilirse (bool dizi) dizi ayrica onunla sinirlanir. Donus: (ulasti, an, nokta_sayisi)."""
    if tur == "q":
        m = np.ones(len(g), dtype=bool)
        v = g.q.values.astype(float)
    else:
        m = (g.cu.values == 0) | g.kullan.values
        v = g[y_sutun].values.astype(float)
    if maske is not None:
        m = m & maske
    m = m & np.isfinite(v)
    t = g[eksen].values.astype(float)[m]; v = v[m]
    ul, an = gecis_ani(t, v, esik)
    return ul, an, int(m.sum())


def kosul_duzeyi(hucre_tab):
    """hucre_tab: sutunlar pid, ulasti (bool), an (gecis ani ya da sansur zamani). Donus: index=pid: ulasti, t (ortanca; sansurlu=inf),
    L (alt sinir: ortanca(gecis ani ya da sansur zamani)), n_hucre, n_ulasan."""
    rows = []
    for pid, g in hucre_tab.groupby("pid", sort=True):
        g = g[np.isfinite(g.an.values)]
        if len(g) == 0:
            continue
        tt = np.where(g.ulasti.values, g.an.values, np.inf)
        med = float(np.median(tt))
        rows.append((pid, bool(np.isfinite(med)), med, float(np.median(g.an.values)), len(g), int(g.ulasti.sum())))
    return pd.DataFrame(rows, columns=["pid", "ulasti", "t", "L", "n_hucre", "n_ulasan"]).set_index("pid")


def _sira(u1, t1, L1, u2, t2, L2):
    """Iki kosulun bir olcutteki sirasi: -1 (birinci once), +1 (ikinci once), 0 (belirsiz)."""
    if u1 and u2:
        return -1 if t1 < t2 else (1 if t1 > t2 else 0)
    if u1 and not u2:
        return -1 if L2 > t1 else 0
    if u2 and not u1:
        return 1 if L1 > t2 else 0
    return 0


def uyum_indeksi(A, B):
    """A, B: kosul_duzeyi ciktilari (ortak pid'ler kullanilir). Donus: sozluk (C, uyumlu, karsilastirilabilir, toplam_cift)."""
    ort = [p for p in A.index if p in B.index]
    uy = kar = top = 0
    for i in range(len(ort)):
        for j in range(i + 1, len(ort)):
            a1, a2 = A.loc[ort[i]], A.loc[ort[j]]; b1, b2 = B.loc[ort[i]], B.loc[ort[j]]
            top += 1
            sa = _sira(a1.ulasti, a1.t, a1.L, a2.ulasti, a2.t, a2.L)
            sb = _sira(b1.ulasti, b1.t, b1.L, b2.ulasti, b2.t, b2.L)
            if sa != 0 and sb != 0:
                kar += 1
                if sa == sb:
                    uy += 1
    return {"C": (uy / kar) if kar else np.nan, "uyumlu": uy, "karsilastirilabilir": kar, "toplam_cift": top, "n_kosul": len(ort)}


def sira_uyumu(A, B, B_boot, tohum, min_kosul):
    """Ikisine de ulasan kosullarda Spearman/Kendall (+ bootstrap), ln(tB/tA) dagilimi, sayim tablosu, sansurlu uyum indeksi."""
    ort = [p for p in A.index if p in B.index]
    A = A.loc[ort]; B = B.loc[ort]
    iki = A.ulasti.values & B.ulasti.values
    o = {"n_kosul": len(ort), "ikisi": int(iki.sum()), "yalniz_A": int((A.ulasti.values & ~B.ulasti.values).sum()),
         "yalniz_B": int((~A.ulasti.values & B.ulasti.values).sum()), "hicbiri": int((~A.ulasti.values & ~B.ulasti.values).sum())}
    ta = A.t.values[iki]; tb = B.t.values[iki]
    if iki.sum() >= 3:
        o["spearman"] = float(stats.spearmanr(ta, tb).statistic)
        o["kendall"] = float(stats.kendalltau(ta, tb).statistic)
        rng = np.random.default_rng(tohum); rs = []; ks = []
        n = len(ta)
        for _ in range(B_boot):
            idx = rng.integers(0, n, n)
            if len(np.unique(ta[idx])) < 3 or len(np.unique(tb[idx])) < 3:
                continue
            rs.append(stats.spearmanr(ta[idx], tb[idx]).statistic); ks.append(stats.kendalltau(ta[idx], tb[idx]).statistic)
        rs = np.array(rs); ks = np.array(ks)
        o["spearman_alt"], o["spearman_ust"] = (float(np.nanpercentile(rs, 2.5)), float(np.nanpercentile(rs, 97.5))) if len(rs) else (np.nan, np.nan)
        o["kendall_alt"], o["kendall_ust"] = (float(np.nanpercentile(ks, 2.5)), float(np.nanpercentile(ks, 97.5))) if len(ks) else (np.nan, np.nan)
        lr = np.log(tb / ta)
        o.update({"lnBA_ort": float(lr.mean()), "lnBA_sd": float(lr.std(ddof=1)), "lnBA_min": float(lr.min()), "lnBA_max": float(lr.max()),
                  "lnBA_mutlak_ortanca": float(np.median(np.abs(lr)))})
    else:
        for k in ["spearman", "kendall", "spearman_alt", "spearman_ust", "kendall_alt", "kendall_ust", "lnBA_ort", "lnBA_sd", "lnBA_min", "lnBA_max", "lnBA_mutlak_ortanca"]:
            o[k] = np.nan
    o["durum_sira"] = "yeterli" if iki.sum() >= min_kosul else "yetersiz"
    o.update({"C_" + k if k != "C" else "C": v for k, v in uyum_indeksi(A, B).items() if k != "n_kosul"})
    return o
"""S2 olcut islevleri, surum 1 (dondurmada ortak.py icine alinacak): kosul puani, bootstrap, eslestirilmis karsilastirma,
kopya tabani ve ikiz kestirimi. Nokta hatasi e = y_kestirim - y (ln birimi)."""
import itertools
import numpy as np
import pandas as pd


def boot_ortalama(v, B, tohum, duzey=0.95):
    """Kosul degerlerinin ortalamasi ve kosullar yeniden orneklenerek yuzdelik guven araligi."""
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    n = len(v)
    if n == 0:
        return np.nan, np.nan, np.nan, 0
    if n == 1:
        return float(v[0]), np.nan, np.nan, 1
    rng = np.random.default_rng(tohum)
    idx = rng.integers(0, n, size=(B, n))
    m = v[idx].mean(1)
    a = (1 - duzey) / 2
    return float(v.mean()), float(np.quantile(m, a)), float(np.quantile(m, 1 - a)), n


def isaret_p(v):
    """Ortalama icin iki yanli isaret-cevirme (sign-flip) p degeri; n <= 16 ise tam sayim, degilse 20000 rastgele cevirme."""
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    n = len(v)
    if n == 0:
        return np.nan
    t0 = abs(v.mean())
    if n <= 16:
        s = np.array(list(itertools.product([1.0, -1.0], repeat=n)))
        return float((np.abs((s * v).mean(1)) >= t0 - 1e-15).mean())
    rng = np.random.default_rng(20261120)
    s = rng.choice([1.0, -1.0], size=(20000, n))
    return float((1 + (np.abs((s * v).mean(1)) >= t0 - 1e-15).sum()) / 20001)


def kopya_tabani(tablo, hucre_egrisi, kopyalardan_kestir):
    """Kopya tabani: her hucrenin her kullanilan noktasi, ayni kosulun OBUR hucrelerinin olculen egrilerinden kestirilir.
    Donus: tablo ile ayni sirada (yalniz kullan satirlari icin dolu) y_kestirim, katilan kopya sayisi, en buyuk bosluk dizileri."""
    yk = np.full(len(tablo), np.nan); nk = np.zeros(len(tablo), int); gk = np.full(len(tablo), np.nan)
    for pid, gp in tablo.groupby("pid", sort=True):
        egr = {h: hucre_egrisi(g) for h, g in gp.groupby("hucre", sort=True)}
        for h, g in gp.groupby("hucre", sort=True):
            obur = [e for hh, e in egr.items() if hh != h and len(e[0]) >= 2]
            for i, (qq, kul) in zip(g.index, zip(g.q.values, g.kullan.values)):
                if not kul or not obur:
                    continue
                a, n, b_ = kopyalardan_kestir(float(qq), obur)
                pos = tablo.index.get_loc(i)
                yk[pos] = a; nk[pos] = n; gk[pos] = b_
    return yk, nk, gk


def ikiz_kestirimi(tablo, ikiz_egrileri, kopyalardan_kestir):
    """Ikiz: her nokta, ikiz kosul(lar)in butun kopyalarinin olculen egrilerinden kestirilir. ikiz_egrileri: sozluk pid -> egri listesi.
    Donus: y_kestirim, katilan kopya sayisi, en buyuk bosluk, kapsam ust siniri (her nokta icin)."""
    yk = np.full(len(tablo), np.nan); nk = np.zeros(len(tablo), int); gk = np.full(len(tablo), np.nan); kap = np.full(len(tablo), np.nan)
    pidv = tablo.pid.values; qv = tablo.q.values
    for j in range(len(tablo)):
        egr = ikiz_egrileri.get(int(pidv[j]), [])
        if not egr:
            continue
        kap[j] = max(float(np.max(e[0])) for e in egr)
        a, n, b_ = kopyalardan_kestir(float(qv[j]), egr)
        yk[j] = a; nk[j] = n; gk[j] = b_
    return yk, nk, gk, kap


def karsilastir(pid, q, eA, eB, kosul_puani, B, tohum, duzey, alt, ust, min_kosul):
    """Eslestirilmis karsilastirma A - B, ortak destekte (iki hatanin da sonlu oldugu noktalar).
    Donus: sozluk (fark ortalamasi, guven araligi, kosul sayisi, A'nin daha iyi oldugu kosul sayisi, isaret p, E_A, E_B)."""
    pid = np.asarray(pid); q = np.asarray(q, float); eA = np.asarray(eA, float); eB = np.asarray(eB, float)
    m = np.isfinite(eA) & np.isfinite(eB)
    EA = kosul_puani(pid[m], q[m], eA[m], alt=alt, ust=ust); EB = kosul_puani(pid[m], q[m], eB[m], alt=alt, ust=ust)
    ort = [p for p in EA.index if p in EB.index]
    o = {"n_kosul": len(ort), "n_nokta_ortak": int(EA.n_nokta.sum()) if len(EA) else 0}
    if len(ort) == 0:
        o.update({"fark": np.nan, "alt": np.nan, "ust": np.nan, "E_A": np.nan, "E_B": np.nan, "A_iyi": 0, "isaret_p": np.nan, "durum": "yetersiz"})
        return o, pd.DataFrame(columns=["E_A", "E_B", "fark"])
    dfk = pd.DataFrame({"E_A": EA.E.loc[ort], "E_B": EB.E.loc[ort]}); dfk["fark"] = dfk.E_A - dfk.E_B
    f, lo, hi, n = boot_ortalama(dfk.fark.values, B, tohum, duzey)
    o.update({"fark": f, "alt": lo, "ust": hi, "E_A": float(dfk.E_A.mean()), "E_B": float(dfk.E_B.mean()), "A_iyi": int((dfk.fark < 0).sum()),
              "isaret_p": isaret_p(dfk.fark.values), "durum": "yeterli" if len(ort) >= min_kosul else "yetersiz"})
    return o, dfk


def karar_metni(o, delta):
    """Karar kurali: guven araligina gore."""
    if o["durum"] == "yetersiz" or not np.isfinite(o.get("alt", np.nan)):
        return "yetersiz"
    if o["ust"] < 0:
        return "A daha iyi"
    if o["alt"] > 0:
        return "B daha iyi"
    if o["alt"] > -delta and o["ust"] < delta:
        return "esdeger (aralik +-delta icinde)"
    return "kararsiz (fark gosterilemedi, esdegerlik de gosterilemedi)"


def taban_metni(o, delta):
    """Kopya tabanina gore okuma: o = karsilastir(A=kestirici, B=taban)."""
    if o["durum"] == "yetersiz" or not np.isfinite(o.get("alt", np.nan)):
        return "yetersiz"
    if o["ust"] < delta:
        return "tabana ulasti (fark < delta)"
    if o["alt"] > delta:
        return "tabandan uzak (fark > delta)"
    return "kararsiz"
"""Dondurma ve sinama islevleri, surum 2 (v1 farki: S3 karsilastirmalarinda esdegerlik siniri yok, delta=0) (ortak.py icinde, onceki bolumlerin adlarini dogrudan kullanir):
egitimden parametre uretimi, S3 esikleri, nokta tablosu (butun kestiriciler), S2 ve S3 tablolari."""
import hashlib

TOHUM = 20261120
DELTA = 0.010
B_BOOT = 10000
B_BOOT_SIRA = 5000
DUZEYLER = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40)
DUZEY_BOSLUK = 0.10
MIN_KOSUL_SINAMA = 6
MIN_CIFT_SINAMA = 15
TANIMLAR = {"ana": ("R_1s", 50, "N1"), "D1": ("Rd_1s", 50, "N1"), "D2": ("R_10s", 50, "N1"), "D3": ("R_10ms", 50, "N1"),
            "D4": ("R_1s", 30, "N1"), "D5": ("R_1s", 70, "N1"), "D6": ("R_1s", 50, "N2")}
MODEL_KODLARI = ("a", "a2", "b", "b2")
ARALIKLAR = {"birincil": (0.0, BIRINCIL_UST), "derin": (BIRINCIL_UST, DERIN_UST), "butun": (0.0, 1.0)}


def sha256_dosya(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


def cevrim_pidleri(kos):
    return [int(p) for p in kos.index[kos.tur == "cevrim"]]


def n2_sabitleri(d):
    """N2 normalizasyonu icin egitim sabitleri: b_norm (Rd_1s@50 sicaklik katsayisi) ve c_norm."""
    b1 = sicaklik_katsayisi(d, "R_1s", 50)["b"]; bd = sicaklik_katsayisi(d, "Rd_1s", 50)["b"]
    s0 = d[(d.soc == 50) & (d.cu == 0)]
    v = np.log(s0.R_1s.values.astype(float)) - b1 * (s0.t_pls.values - T_REF) - (np.log(s0.Rd_1s.values.astype(float)) - bd * (s0.t_pls.values - T_REF))
    v = v[np.isfinite(v)]
    return float(bd), float(v.mean())


def tanim_hazirla(d, tanim_adi, tp):
    """Bir tanim icin on isleme (dondurulmus sicaklik katsayisi ve N2 sabitleriyle). tp: parametreler.json'daki tanim sozlugu."""
    return hazirla(d, tp["kol"], tp["soc"], tp["b"], norm=tp["norm"], c_norm=tp.get("c_norm"), b_norm=tp.get("b_norm"))


def egitim_parametreleri(d, kos, yapilar):
    """Butun dondurulan sayilar, yalniz egitim verisinden. yapilar: {kod: {kume, taban, sabit, lam, veri}}."""
    cev = cevrim_pidleri(kos)
    b_norm, c_norm = n2_sabitleri(d)
    cikti = {}
    for ad, (kol, soc, norm) in TANIMLAR.items():
        sk = sicaklik_katsayisi(d, kol, soc)
        tp = {"kol": kol, "soc": int(soc), "norm": norm, "b": sk["b"], "b_se": sk["se"], "b_n": sk["n"]}
        if norm == "N2":
            tp["b_norm"] = b_norm; tp["c_norm"] = c_norm
        tab, gun = tanim_hazirla(d, ad, tp)
        N = tab[tab.kullan][["pid", "q", "y"]]
        tp["Q_EGITIM_MAX"] = float(N[N.pid.isin(cev)].q.max())
        tp["n_hucre"] = int(tab.hucre.nunique()); tp["n_nokta"] = int(len(N))
        tp["modeller"] = {}
        for k in MODEL_KODLARI:
            y = yapilar[k]
            veri = N if y["veri"] == "hepsi" else N[N.pid.isin(cev)]
            tp["modeller"][k] = model_uydur(veri, kos, y["kume"], y["taban"], y["sabit"], y["lam"])
        cikti[ad] = tp
    return cikti


def duzey_tablosu(tab, bosluk=DUZEY_BOSLUK):
    """Hucre x duzey olculen degerler (S1 kurali). Donus: DataFrame(pid, hucre, duzey, y)."""
    rows = []
    for h, g in tab.groupby("hucre", sort=True):
        q, y = hucre_egrisi(g)
        for qs in DUZEYLER:
            v = duzey_degeri(q, y, qs, bosluk)
            if np.isfinite(v):
                rows.append((int(g.pid.iloc[0]), h, qs, float(v)))
    return pd.DataFrame(rows, columns=["pid", "hucre", "duzey", "y"])


def s3_esikleri(tab):
    """S3 direnc esikleri (olcutler_egitim.md 2.1): egitim kosullarinin (en az 2 hucresi degerli) q*=0.20 ve 0.30 duzeyindeki
    kosul ortalamalarinin ortancasi (ln) ve sabit 1.5."""
    hd = duzey_tablosu(tab)
    o = {}
    for qs, ad in [(0.20, "theta20"), (0.30, "theta30")]:
        x = hd[hd.duzey == qs].groupby("pid").y.agg(["size", "mean"])
        m = x[x["size"] >= 2]["mean"].values
        o[ad] = {"ln": float(np.median(m)), "oran": float(np.exp(np.median(m))), "k": int(len(m))}
    o["sabit15"] = {"ln": float(np.log(1.5)), "oran": 1.5}
    return o


def sozluk_farki(a, b, yol="", tol=1e-9):
    """Iki ic ice sozluk/liste/sayi yapisi arasindaki farklarin listesi (sayilarda bagil+mutlak tolerans)."""
    f = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                f.append(f"{yol}/{k}: bir tarafta yok")
            else:
                f += sozluk_farki(a[k], b[k], f"{yol}/{k}", tol)
    elif isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            f.append(f"{yol}: uzunluk {len(a)} != {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                f += sozluk_farki(x, y, f"{yol}[{i}]", tol)
    elif isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str) or a is None or b is None:
        if a != b:
            f.append(f"{yol}: {a!r} != {b!r}")
    else:
        x, y = float(a), float(b)
        if not (abs(x - y) <= tol * max(1.0, abs(x), abs(y))):
            f.append(f"{yol}: {x!r} != {y!r}")
    return f


def ikiz_egri_sozlugu(tab_egitim, ikiz_df):
    """sinama_pid -> ikiz kosul(lar)in butun hucrelerinin olculen egrileri (en az 2 noktali)."""
    egri = {}
    for p, gp in tab_egitim.groupby("pid", sort=True):
        egri[int(p)] = [hucre_egrisi(g) for h, g in gp.groupby("hucre", sort=True)]
    o = {}
    for sp, g in ikiz_df.groupby("sinama_pid"):
        lst = []
        for ip in g.ikiz_pid.values:
            if pd.isna(ip) or str(ip) == "":
                continue
            lst += [e for e in egri.get(int(ip), []) if len(e[0]) >= 2]
        o[int(sp)] = lst
    return o


def nokta_tablosu(tab_s, kos_s, tp, tab_e, ikiz_df):
    """Sinama (ya da deneme) tablosuna butun kestiricilerin y kestirimlerini ekler.
    Sutunlar: y_a, y_a2, y_b, y_b2, y_sifir, y_c (+ c_n, c_bosluk, c_kap), y_c2, y_d (+ d_n, d_bosluk), q_disi."""
    T = tab_s.reset_index(drop=True).copy()
    QM = tp["Q_EGITIM_MAX"]
    for k in MODEL_KODLARI:
        v = np.full(len(T), np.nan)
        for pid, g in T.groupby("pid", sort=True):
            if int(pid) not in kos_s.index:
                raise VeriHatasi(f"tasarim satiri yok: kosul {pid}")
            v[g.index.values] = model_kestir(tp["modeller"][k], g.q.values, kos_s.loc[int(pid)], QM)
        T["y_" + k] = v
    T["y_sifir"] = 0.0
    ie = ikiz_egri_sozlugu(tab_e, ikiz_df)
    yi, ni, gi, kap = ikiz_kestirimi(T, ie, kopyalardan_kestir)
    T["y_c"] = yi; T["c_n"] = ni; T["c_bosluk"] = gi; T["c_kap"] = kap
    # c2: kapsam otesinde ikizin son degeri + tek egrinin (a) artisi
    y2 = yi.copy()
    for pid, g in T.groupby("pid", sort=True):
        egr = ie.get(int(pid), [])
        if not egr:
            continue
        qk = max(float(np.max(e[0])) for e in egr)
        yk, _, _ = kopyalardan_kestir(qk, egr)
        m = g.index.values[(g.q.values > qk) & ~np.isfinite(yi[g.index.values])]
        if len(m) and np.isfinite(yk):
            s = kos_s.loc[int(pid)]
            fa = model_kestir(tp["modeller"]["a"], T.q.values[m], s, QM); fk = model_kestir(tp["modeller"]["a"], np.array([qk]), s, QM)[0]
            y2[m] = yk + fa - fk
    T["y_c2"] = y2
    yd, nd, gd = kopya_tabani(T, hucre_egrisi, kopyalardan_kestir)
    T["y_d"] = yd; T["d_n"] = nd; T["d_bosluk"] = gd
    T["q_disi"] = T.q.values > QM
    return T


def hata_sutunu(T, kod, aykiri_dahil=False, ek_maske=None):
    """e = y_kestirim - y; yalniz degerlendirmeye giren noktalarda (kullan; q_disi degil), gerisi NaN."""
    m = (T.gecerli.values & (T.cu.values > 0)) if aykiri_dahil else T.kullan.values
    m = m & ~T.q_disi.values
    if ek_maske is not None:
        m = m & ek_maske
    return np.where(m, T["y_" + kod].values - T.y.values, np.nan)


def s2_ozet(T, kodlar, aralik, aykiri_dahil=False, maskeler=None, etiket=""):
    """Kestirici basina kosullar arasi ortalama E, %95 bootstrap, yan, sayilar."""
    alt, ust = aralik
    rows = []
    for k in kodlar:
        e = hata_sutunu(T, k, aykiri_dahil, None if maskeler is None else maskeler.get(k))
        E = kosul_puani(T.pid.values, T.q.values, e, alt=alt, ust=ust)
        m, lo, hi, n = boot_ortalama(E.E.values if len(E) else [], B_BOOT, TOHUM)
        rows.append({"cozumleme": etiket, "kestirici": k, "alt_q": alt, "ust_q": ust, "E": m, "E_alt": lo, "E_ust": hi,
                     "yan": float(E.yan.mean()) if len(E) else np.nan, "n_kosul": n, "n_nokta": int(E.n_nokta.sum()) if len(E) else 0,
                     "durum": "yeterli" if n >= MIN_KOSUL_SINAMA else "yetersiz"})
    return pd.DataFrame(rows)


def s2_karsilastirmalar(T, ciftler, aralik, duzey, aykiri_dahil=False, maskeler=None, etiket="", tur="karsilastirma"):
    """ciftler: [(ad, A, B)]. tur == "karsilastirma": karar_metni; tur == "taban": taban_metni. Donus: (tablo, kosul farklari)."""
    alt, ust = aralik
    rows = []; kf = []
    for ad, A, Bk in ciftler:
        eA = hata_sutunu(T, A, aykiri_dahil, None if maskeler is None else maskeler.get(A))
        eB = hata_sutunu(T, Bk, aykiri_dahil, None if maskeler is None else maskeler.get(Bk))
        o, dk = karsilastir(T.pid.values, T.q.values, eA, eB, kosul_puani, B_BOOT, TOHUM, duzey, alt, ust, MIN_KOSUL_SINAMA)
        o["karar"] = karar_metni(o, DELTA) if tur == "karsilastirma" else taban_metni(o, DELTA)
        # ortak destek disinda kalan nokta sayilari
        ar = (T.q.values > alt) & (T.q.values <= ust + 1e-12)
        o["n_nokta_A"] = int((np.isfinite(eA) & ar).sum()); o["n_nokta_B"] = int((np.isfinite(eB) & ar).sum())
        rows.append({"cozumleme": etiket, "karsilastirma": ad, "A": A, "B": Bk, "alt_q": alt, "ust_q": ust, "guven_duzeyi": duzey, **o})
        if len(dk):
            x = dk.reset_index().rename(columns={"index": "pid"}); x.insert(0, "karsilastirma", ad); x.insert(0, "cozumleme", etiket); kf.append(x)
    return pd.DataFrame(rows), (pd.concat(kf, ignore_index=True) if kf else pd.DataFrame())


def s2_duz_ortalama(T, kodlar):
    """Dilimsiz: kosul icinde butun noktalarin RMSE'si, kosullar uzerinde ortalama (birincil aralik)."""
    rows = []
    for k in kodlar:
        e = hata_sutunu(T, k)
        m = np.isfinite(e) & (T.q.values > 0) & (T.q.values <= BIRINCIL_UST + 1e-12)
        if m.sum() == 0:
            rows.append({"kestirici": k, "E_duz": np.nan, "n_kosul": 0}); continue
        r = pd.DataFrame({"pid": T.pid.values[m], "e": e[m]}).groupby("pid").e.apply(lambda v: float(np.sqrt(np.mean(v ** 2))))
        mm, lo, hi, n = boot_ortalama(r.values, B_BOOT, TOHUM)
        rows.append({"kestirici": k, "E_duz": mm, "E_duz_alt": lo, "E_duz_ust": hi, "n_kosul": n, "n_nokta": int(m.sum())})
    return pd.DataFrame(rows)


def s2_duzeyler(T, kos_s, tp, tab_e, ikiz_df):
    """Esit kayip duzeyleri: olculen deger hucre egrisinde ara degerle (bosluk <= 0.10), kestirim q*'da."""
    ie = ikiz_egri_sozlugu(tab_e, ikiz_df); QM = tp["Q_EGITIM_MAX"]
    rows = []
    for pid, gp in T.groupby("pid", sort=True):
        egr = {h: hucre_egrisi(g) for h, g in gp.groupby("hucre", sort=True)}
        s = kos_s.loc[int(pid)]
        for h, (q, y) in egr.items():
            for qs in DUZEYLER:
                if qs > QM:
                    continue
                v = duzey_degeri(q, y, qs, DUZEY_BOSLUK)
                if not np.isfinite(v):
                    continue
                r = {"pid": int(pid), "hucre": h, "duzey": qs, "y": float(v)}
                for k in MODEL_KODLARI:
                    r["e_" + k] = float(model_kestir(tp["modeller"][k], np.array([qs]), s, QM)[0] - v)
                r["e_sifir"] = float(-v)
                r["e_c"] = float(kopyalardan_kestir(qs, ie.get(int(pid), []))[0] - v)
                obur = [e for hh, e in egr.items() if hh != h and len(e[0]) >= 2]
                r["e_d"] = float(kopyalardan_kestir(qs, obur)[0] - v) if obur else np.nan
                rows.append(r)
    H = pd.DataFrame(rows)
    oz = []
    if len(H):
        for qs, g in H.groupby("duzey"):
            for k in ["a", "a2", "b", "b2", "c", "d", "sifir"]:
                x = g[["pid", "e_" + k]].dropna()
                if len(x) == 0:
                    oz.append({"duzey": qs, "kestirici": k, "n_kosul": 0, "durum": "yetersiz"}); continue
                kr = x.groupby("pid")["e_" + k].agg(rmse=lambda v: float(np.sqrt(np.mean(v ** 2))), ort="mean")
                m, lo, hi, n = boot_ortalama(kr.rmse.values, B_BOOT, TOHUM)
                oz.append({"duzey": qs, "kestirici": k, "RMSE": m, "RMSE_alt": lo, "RMSE_ust": hi, "yan": float(kr.ort.mean()), "n_kosul": n,
                           "n_hucre": int(len(x)), "durum": "yeterli" if n >= MIN_KOSUL_SINAMA else "yetersiz"})
    return H, pd.DataFrame(oz)


def s3_hucre_tablosu(T, kodlar, esikler, eksenler=("gun", "efc")):
    """Hucre x eksen x esik: olculen kapasite ve direnc gecisleri; kestirici basina kestirilen gecis, sinif, eps = ln(t_kest/t_olc)."""
    kap = {"Q20": 0.20, "Q30": 0.30}
    dir_ = {"E1": esikler["theta20"]["ln"], "E2": esikler["theta30"]["ln"], "E3": esikler["sabit15"]["ln"]}
    olc = []; kes = []
    for h, g in T.groupby("hucre", sort=True):
        pid = int(g.pid.iloc[0])
        destek = (g.cu.values == 0) | g.kullan.values
        for eksen in eksenler:
            for ad, e in kap.items():
                ul, an, n = hucre_gecisi(g, "q", e, eksen, gecis_ani)
                olc.append((h, pid, eksen, ad, ul, an, n))
            for ad, e in dir_.items():
                ul, an, n = hucre_gecisi(g, "y", e, eksen, gecis_ani)
                olc.append((h, pid, eksen, ad, ul, an, n))
                for k in kodlar:
                    v = np.where(g.cu.values == 0, 0.0, g["y_" + k].values.astype(float))
                    var = destek & np.isfinite(v)
                    eksik = bool((destek & ~np.isfinite(v)).any())
                    t = g[eksen].values.astype(float)[var]
                    ulk, ank = gecis_ani(t, v[var], e) if var.sum() else (False, np.nan)
                    if ul and ulk:
                        sinif = "ikisi"; eps = float(np.log(ank / an)) if (ank > 0 and an > 0) else np.nan
                    elif ulk and not ul:
                        sinif = "erken_alarm"; eps = np.nan
                    elif eksik and not ulk:
                        sinif = "kapsam_disi"; eps = np.nan
                    elif ul and not ulk:
                        sinif = "kacirildi"; eps = np.nan
                    else:
                        sinif = "hicbiri"; eps = np.nan
                    kes.append((h, pid, eksen, ad, k, ul, an, ulk, ank, sinif, eps))
    O = pd.DataFrame(olc, columns=["hucre", "pid", "eksen", "olcut", "ulasti", "an", "n_nokta"])
    K = pd.DataFrame(kes, columns=["hucre", "pid", "eksen", "olcut", "kestirici", "olc_ulasti", "olc_an", "ulasti", "an", "sinif", "eps"])
    return O, K


def s3_ozet(K, kodlar):
    """Kestirici x eksen x esik: sinif sayilari; eps ve |eps| kosul ortalamalarinin ortalamasi + bootstrap; sira uyumu."""
    rows = []
    for (eksen, olcut), g0 in K.groupby(["eksen", "olcut"], sort=True):
        for k in kodlar:
            g = g0[g0.kestirici == k]
            r = {"eksen": eksen, "olcut": olcut, "kestirici": k}
            for s in ["ikisi", "kacirildi", "erken_alarm", "hicbiri", "kapsam_disi"]:
                r["n_" + s] = int((g.sinif == s).sum())
            x = g[(g.sinif == "ikisi") & np.isfinite(g.eps)]
            kr = x.groupby("pid").eps.agg(ort="mean", mutlak=lambda v: float(np.mean(np.abs(v)))) if len(x) else pd.DataFrame(columns=["ort", "mutlak"])
            m, lo, hi, n = boot_ortalama(kr.mutlak.values if len(kr) else [], B_BOOT, TOHUM)
            r.update({"mutlak_eps": m, "mutlak_eps_alt": lo, "mutlak_eps_ust": hi})
            m, lo, hi, n = boot_ortalama(kr.ort.values if len(kr) else [], B_BOOT, TOHUM)
            r.update({"eps": m, "eps_alt": lo, "eps_ust": hi, "n_kosul_eps": n, "durum_eps": "yeterli" if n >= MIN_KOSUL_SINAMA else "yetersiz"})
            # kosul duzeyi sira uyumu: olculen ile kestirilen
            A = kosul_duzeyi(g.rename(columns={"olc_ulasti": "u_", "olc_an": "a_"})[["pid", "u_", "a_"]].rename(columns={"u_": "ulasti", "a_": "an"}))
            Bk = kosul_duzeyi(g[["pid", "ulasti", "an"]])
            su = sira_uyumu(A, Bk, B_BOOT_SIRA, TOHUM, MIN_KOSUL_SINAMA)
            r.update({"sira_n_ikisi": su["ikisi"], "spearman": su["spearman"], "spearman_alt": su["spearman_alt"], "spearman_ust": su["spearman_ust"],
                      "kendall": su["kendall"], "durum_sira": su["durum_sira"], "C": su["C"], "C_karsilastirilabilir": su["C_karsilastirilabilir"],
                      "durum_C": "yeterli" if su["C_karsilastirilabilir"] >= MIN_CIFT_SINAMA else "yetersiz"})
            if r["durum_sira"] == "yetersiz" or r["durum_C"] == "yetersiz":
                r["okuma"] = "yetersiz"
            elif su["spearman_alt"] > 0.9 and su["C"] > 0.9:
                r["okuma"] = "uyusuyor"
            elif su["spearman_ust"] < 0.9:
                r["okuma"] = "uyusmuyor"
            else:
                r["okuma"] = "kismen; kararsiz"
            rows.append(r)
    return pd.DataFrame(rows)


def s3_karsilastirmalar(K, ciftler, duzey):
    """Kosul ortalamasi |eps| farki (A - B), iki kestiricinin de 'ikisi' sinifinda hucresi olan kosullarda."""
    rows = []
    for (eksen, olcut), g0 in K.groupby(["eksen", "olcut"], sort=True):
        for ad, A, Bk in ciftler:
            def km(k):
                x = g0[(g0.kestirici == k) & (g0.sinif == "ikisi") & np.isfinite(g0.eps)]
                return x.groupby("pid").eps.apply(lambda v: float(np.mean(np.abs(v)))) if len(x) else pd.Series(dtype=float)
            a, b_ = km(A), km(Bk)
            ort = [p for p in a.index if p in b_.index]
            f = (a.loc[ort] - b_.loc[ort]).values if ort else np.array([])
            m, lo, hi, n = boot_ortalama(f, B_BOOT, TOHUM, duzey)
            o = {"fark": m, "alt": lo, "ust": hi, "durum": "yeterli" if n >= MIN_KOSUL_SINAMA else "yetersiz"}
            rows.append({"eksen": eksen, "olcut": olcut, "karsilastirma": ad, "A": A, "B": Bk, "n_kosul": n, "fark": m, "alt": lo, "ust": hi,
                         "A_iyi": int((f < 0).sum()), "isaret_p": isaret_p(f) if n else np.nan, "guven_duzeyi": duzey, "karar": karar_metni(o, 0.0) if n else "yetersiz"})
    return pd.DataFrame(rows)


def s3_olculen_uyum(O, eksenler=("gun", "efc")):
    """Olculen kapasite olcutu ile olculen direnc olcutu arasindaki sira uyumu (egitimdeki tablonun aynisi)."""
    rows = []; kos_rows = []
    for eksen in eksenler:
        Kd = {ad: kosul_duzeyi(g[["pid", "ulasti", "an"]]) for ad, g in O[O.eksen == eksen].groupby("olcut")}
        for ad, kd in Kd.items():
            x = kd.reset_index(); x.insert(0, "olcut", ad); x.insert(0, "eksen", eksen); kos_rows.append(x)
        for rol, qa, ra in [("birincil", "Q20", "E1"), ("ikincil", "Q30", "E2"), ("ikincil", "Q20", "E3")]:
            if qa not in Kd or ra not in Kd:
                continue
            su = sira_uyumu(Kd[qa], Kd[ra], B_BOOT_SIRA, TOHUM, MIN_KOSUL_SINAMA)
            su["durum_C"] = "yeterli" if su["C_karsilastirilabilir"] >= MIN_CIFT_SINAMA else "yetersiz"
            if su["durum_sira"] == "yetersiz" or su["durum_C"] == "yetersiz":
                ok = "yetersiz"
            elif su["spearman_alt"] > 0.9 and su["C"] > 0.9:
                ok = "ayni siraya diziyor"
            elif su["spearman_ust"] < 0.9:
                ok = "ayni siraya dizmiyor"
            else:
                ok = "kismen; kararsiz"
            rows.append({"rol": rol, "eksen": eksen, "kapasite": qa, "direnc": ra, **su, "okuma": ok})
    return pd.DataFrame(rows), (pd.concat(kos_rows, ignore_index=True) if kos_rows else pd.DataFrame())
