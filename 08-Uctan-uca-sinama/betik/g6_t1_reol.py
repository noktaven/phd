# Uçtan uca sınama T1: direnç ölçütlü ömür sonu. Eşikler R/R0 = 1,25 ve 1,5.
# Ölçülen kapasite yörüngesi x(t) her CU'da girilir; dondurulmuş modellerle R̂(t_k) kestirilir; ölçülen ve kestirilen
# kesişme aynı kuralla (koşan en büyük, iki CU arasında zamanda doğrusal ara değer) bulunur.
# WLTC: yalnız direnç modeli çalışmasının dondurulmuş JSON'u (hiç uydurma yok). Eğitim (koşul 1-64): her koşul dışarıda bırakılarak, yalnız
# eğitim noktalarıyla yeniden uydurma (LOCO; direnç modeli çalışmasının nokta düzeyinde LOCO çıktısı yoktu).
# E3: ölçülen R 25 °C'ye çekilerek tekrar (modeller değişmez).
# İKİZ (ek istek, 18 Kasım ~00:12; sınıf d, sonradan): direnç modeli §0.0 tanımı ve 04-Direnc-modeli\cikti\ikiz_kosul.csv eşlemesi; sıfır parametre;
# ikiz koşulun eğitim çevrim hücrelerinin z(x) ortalaması; kapsam dışına taşıma yok.
# Kullanım: python g6_t1_reol.py <kit_cu_R.csv> <kit_kosul.csv> <dondurulmus_R_1s_soc50_ilk.json> <g3_kapasite.csv> <cikti> [ikiz_kosul.csv]
import os
import sys
import json
import datetime
import warnings
from concurrent.futures import ProcessPoolExecutor

warnings.filterwarnings("ignore", category=RuntimeWarning)   # D2f çok başlangıçlı uydurmada exp taşması (G2'de de var)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O
import g6_yardimci as Y

ESIKLER = (1.25, 1.5)
KAP_ESIK = {1.25: 0.20, 1.5: 0.30}     # sıra eşleri: 1,5 ↔ %70 kapasite (görev); 1,25 ↔ %80 kapasite (ek)
B_WLTC = 10000
B_LOCO = 5000
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 60)
pd.set_option("display.max_rows", 400)


# ------------------------------------------------------------------------------------------------------- LOCO uydurma
def loco_fit(args):
    ad, rec, P, pid = args
    Pt = P[P.parameter_id != pid]
    assert Pt.parameter_id.max() <= 64
    if ad == "US_YASASI":
        return pid, ad, list(Y.us_yasasi(Pt))
    mm = Y.model_kur(rec)
    th, _ = O.uydur(mm, Pt, baslangic=rec["theta"])
    return pid, ad, [float(v) for v in th]


def loco_hepsi(P, D, isci=8):
    pids = sorted(int(p) for p in P.parameter_id.unique())
    isler = []
    for pid in pids:
        for ad in Y.JSON_MODELLER:
            isler.append((ad, D["modeller"][ad], P, pid))
        isler.append(("US_YASASI", None, P, pid))
    out = {}
    with ProcessPoolExecutor(max_workers=isci) as ex:
        for pid, ad, th in ex.map(loco_fit, isler, chunksize=4):
            out[(pid, ad)] = th
    return out


# ------------------------------------------------------------------------------------------------- hücre düzeyi tablo
def dis_kestir(gun, efc, xs, xt, n_aralik=3):
    """x̂* son gözlenen x'ten büyükse: son n_aralik CU aralığının ortalama kayıp hızıyla doğrusal dışkestirim (gün, EFC)."""
    if not np.isfinite(xt) or len(xs) < 2:
        return np.nan, np.nan
    i0 = max(0, len(xs) - 1 - n_aralik)
    dx = xs[-1] - xs[i0]
    if dx <= 1e-4:
        return np.nan, np.nan
    kalan = max(xt - xs[-1], 0.0)
    return float(gun[-1] + kalan * (gun[-1] - gun[i0]) / dx), float(efc[-1] + kalan * (efc[-1] - efc[i0]) / dx)


def sira(tR, tK):
    """Hangi ölçüt önce: 'R' (direnç), 'K' (kapasite), '?' (ikisi de gözlenmedi)."""
    if np.isfinite(tR) and np.isfinite(tK):
        return "R" if tR <= tK else "K"
    if np.isfinite(tR):
        return "R"
    if np.isfinite(tK):
        return "K"
    return "?"


def hucre_tablosu(m, D, kume, theta=None):
    rows = []
    for hc, d in m.groupby("hucre", sort=False):
        d = d.sort_values("cu").reset_index(drop=True)
        r0 = d.iloc[0]
        pid = int(r0.parameter_id)
        gun, efc, x = d.gun.values, d.efc.values, d.x.values
        xs = np.maximum.accumulate(x)
        cuk = d.cu_kuresel.values
        zh = {ad: Y.tahmin_z(ad, D, d, theta=None if theta is None or ad == "LUH_FORMUL" else theta[(pid, ad)])
              for ad in Y.MODELLER}
        base = dict(kume=kume, hucre=hc, parameter_id=pid, tur=r0.tur, T=r0["T"], chg=r0.chg, soc_min=r0.soc_min,
                    soc_max=r0.soc_max, n_cu=len(d), son_gun=gun[-1], son_efc=efc[-1], son_x=xs[-1])
        for esik in ESIKLER:
            lz = np.log(esik)
            xq = KAP_ESIK[esik]
            rk = Y.kesisme(xs, xq)
            kap_gun = Y.ara(gun, *rk) if rk else np.nan
            kap_efc = Y.ara(efc, *rk) if rk else np.nan
            olc = {}
            for olcum, zc in (("ham", "z"), ("T25", "z_T")):
                ro = Y.kesisme(d[zc].values, lz)
                if ro:
                    j, w = ro
                    olc[olcum] = dict(olc_ulasti=True, olc_gun=Y.ara(gun, j, w), olc_efc=Y.ara(efc, j, w), olc_x=Y.ara(x, j, w),
                                      olc_cu=int(cuk[j]) if np.isfinite(cuk[j]) else -1,
                                      olc_cu_once=int(cuk[j - 1]) if j > 0 and np.isfinite(cuk[j - 1]) else -1,
                                      olc_dx=float(x[j] - x[j - 1]) if j > 0 else 0.0)
                else:
                    olc[olcum] = dict(olc_ulasti=False, olc_gun=np.nan, olc_efc=np.nan, olc_x=np.nan, olc_cu=-1,
                                      olc_cu_once=-1, olc_dx=np.nan, olc_zmax=float(np.nanmax(d[zc].values)))
            for ad in Y.MODELLER:
                th = None if theta is None or ad == "LUH_FORMUL" else theta[(pid, ad)]
                xt = Y.x_ters(ad, D, r0, lz, theta=th)
                rp = Y.kesisme(zh[ad], lz)
                if rp:
                    j, w = rp
                    kes = dict(kes_ulasti=True, kes_gun=Y.ara(gun, j, w), kes_efc=Y.ara(efc, j, w), kes_x=Y.ara(x, j, w))
                else:
                    kes = dict(kes_ulasti=False, kes_gun=np.nan, kes_efc=np.nan, kes_x=np.nan)
                # B yolu: x̂* üzerinden zaman (denetim)
                rb = Y.kesisme(xs, xt) if np.isfinite(xt) else None
                kes["kesB_gun"] = Y.ara(gun, *rb) if rb else np.nan
                # sansürlü kestirim: test sonunda model eşiğe ulaşmadıysa son üç CU aralığının hızıyla dışkestirim
                if kes["kes_ulasti"]:
                    kes["kes_gun_dis"], kes["kes_efc_dis"], kes["dis"] = kes["kes_gun"], kes["kes_efc"], False
                else:
                    kes["kes_gun_dis"], kes["kes_efc_dis"] = dis_kestir(gun, efc, xs, xt)
                    kes["dis"] = True
                kes["kes_x_ters"] = xt
                kes["sira_kes"] = "R" if (np.isfinite(xt) and xt < xq) else "K"
                kes["sira_kes_t"] = sira(kes["kes_gun"], kap_gun)
                for olcum in ("ham", "T25"):
                    o = olc[olcum]
                    row = dict(base, olcum=olcum, model=ad, esik=esik, kap_esik=xq, kap_gun=kap_gun, kap_efc=kap_efc, **o, **kes)
                    row["sira_olc"] = sira(o["olc_gun"], kap_gun)
                    row["olc_cu27"] = bool(o["olc_cu"] == Y.CU27 or o["olc_cu_once"] == Y.CU27)
                    row["olc_cu27_tetik"] = bool(o["olc_cu"] == Y.CU27)        # eşiği ilk aşan ölçüm CU 28'de (22,7 °C)
                    if o["olc_ulasti"] and kes["kes_ulasti"]:
                        row["hata_gun"] = kes["kes_gun"] - o["olc_gun"]
                        row["hata_efc"] = kes["kes_efc"] - o["olc_efc"]
                        row["hata_pct_gun"] = 100 * row["hata_gun"] / o["olc_gun"]
                        row["hata_pct_efc"] = 100 * row["hata_efc"] / o["olc_efc"]
                    else:
                        row["hata_gun"] = row["hata_efc"] = row["hata_pct_gun"] = row["hata_pct_efc"] = np.nan
                    row["hata_x"] = xt - o["olc_x"] if o["olc_ulasti"] else np.nan
                    if o["olc_ulasti"] and np.isfinite(kes["kes_efc_dis"]):
                        row["hata_gun_dis"] = kes["kes_gun_dis"] - o["olc_gun"]
                        row["hata_efc_dis"] = kes["kes_efc_dis"] - o["olc_efc"]
                        row["hata_pct_efc_dis"] = 100 * row["hata_efc_dis"] / o["olc_efc"]
                    else:
                        row["hata_gun_dis"] = row["hata_efc_dis"] = row["hata_pct_efc_dis"] = np.nan
                    if not o["olc_ulasti"] and kes["kes_ulasti"]:
                        durum = "erken_alarm"          # model test içinde kesişme veriyor, hücre ulaşmadı
                    elif o["olc_ulasti"] and not kes["kes_ulasti"]:
                        durum = "kes_sansur"           # hücre ulaştı, model test sonuna kadar vermiyor
                    elif o["olc_ulasti"]:
                        durum = "ikisi"
                    else:
                        durum = "hicbiri"
                    row["durum"] = durum
                    rows.append(row)
    H = pd.DataFrame(rows)
    # kopya tabanı: aynı koşulun öbür kopyalarının ölçülen x* ortalaması, hücrenin KENDİ x(t) yörüngesine geçirilir
    # (modellerle aynı iş: x(t) verildiğinde eşik zamanı). Kopyaların zaman ortalaması kullanılmaz.
    yor = {hc: (np.maximum.accumulate(d.sort_values("cu").x.values), d.sort_values("cu").gun.values, d.sort_values("cu").efc.values)
           for hc, d in m.groupby("hucre")}
    kop = []
    for (olcum, esik, pid), g in H[H.model == "ANA_B2"].groupby(["olcum", "esik", "parameter_id"]):
        for i, r in g.iterrows():
            o = g[(g.hucre != r.hucre) & g.olc_ulasti]
            row = r.copy()
            row["model"] = "KOPYA"
            xs_, gun_, efc_ = yor[r.hucre]
            row["kesB_gun"] = np.nan
            row["sira_kes_t"] = "?"
            if len(o):
                xk = float(o.olc_x.mean())
                row["kes_x_ters"] = xk
                ss = o.sira_olc.value_counts()
                row["sira_kes"] = ss.index[0] if len(ss) == 1 or ss.iloc[0] > ss.iloc[1] else "?"
                rb = Y.kesisme(xs_, xk)
                if rb:
                    row["kes_ulasti"] = True
                    row["kes_gun"], row["kes_efc"], row["kes_x"] = Y.ara(gun_, *rb), Y.ara(efc_, *rb), xk
                    row["kes_gun_dis"], row["kes_efc_dis"], row["dis"] = row["kes_gun"], row["kes_efc"], False
                else:
                    row["kes_ulasti"] = False
                    row["kes_gun"] = row["kes_efc"] = row["kes_x"] = np.nan
                    row["kes_gun_dis"], row["kes_efc_dis"] = dis_kestir(gun_, efc_, xs_, xk)
                    row["dis"] = True
            else:
                row["kes_ulasti"] = False
                for c in ("kes_gun", "kes_efc", "kes_x_ters", "kes_x", "kes_gun_dis", "kes_efc_dis"):
                    row[c] = np.nan
                row["dis"] = False
                row["sira_kes"] = "?"
            if r.olc_ulasti and row["kes_ulasti"]:
                row["hata_gun"] = row["kes_gun"] - r.olc_gun
                row["hata_efc"] = row["kes_efc"] - r.olc_efc
                row["hata_pct_gun"] = 100 * row["hata_gun"] / r.olc_gun
                row["hata_pct_efc"] = 100 * row["hata_efc"] / r.olc_efc
                row["durum"] = "ikisi"
            else:
                row["hata_gun"] = row["hata_efc"] = row["hata_pct_gun"] = row["hata_pct_efc"] = np.nan
                if not len(o):
                    row["durum"] = "kopya_yok" if r.olc_ulasti else "hicbiri"
                elif r.olc_ulasti:
                    row["durum"] = "kes_sansur"
                else:
                    row["durum"] = "erken_alarm" if row["kes_ulasti"] else "hicbiri"
            row["hata_x"] = row["kes_x_ters"] - r.olc_x if (r.olc_ulasti and np.isfinite(row["kes_x_ters"])) else np.nan
            if r.olc_ulasti and np.isfinite(row["kes_efc_dis"]):
                row["hata_gun_dis"] = row["kes_gun_dis"] - r.olc_gun
                row["hata_efc_dis"] = row["kes_efc_dis"] - r.olc_efc
                row["hata_pct_efc_dis"] = 100 * row["hata_efc_dis"] / r.olc_efc
            else:
                row["hata_gun_dis"] = row["hata_efc_dis"] = row["hata_pct_efc_dis"] = np.nan
            kop.append(row)
    return pd.concat([H, pd.DataFrame(kop)], ignore_index=True)


# ------------------------------------------------------------------------------- İKİZ (sıfır parametreli; sonradan, sınıf d)
def ikiz_egri(mT, pid_t, zc):
    """G2 §0.0 tanımı: ikiz koşulun hücrelerinin aynı x'teki z'sinin ortalaması (koşan en büyük x, düz enterpolasyon).
    Bu x'e ulaşmayan hücre katılmaz; hiçbiri ulaşmıyorsa tanımsız (kapsam dışı). Yalnız eğitim çevrim hücreleri."""
    assert pid_t <= 64
    cells = []
    for hc, d in mT[mT.parameter_id == pid_t].groupby("hucre"):
        d = d.sort_values("cu")
        cells.append((np.maximum.accumulate(d.x.values), d[zc].values))
    kapsam = float(max(c[0].max() for c in cells))

    def f(x):
        x = np.atleast_1d(np.asarray(x, float))
        out = np.full(len(x), np.nan)
        for i, xv in enumerate(x):
            v = [np.interp(xv, xs, zs) for xs, zs in cells if xs.max() >= xv]
            if v:
                out[i] = float(np.mean(v))
        return out
    return f, kapsam, len(cells)


def ikiz_tablosu(mW, mT, ikiz_map, kume="WLTC"):
    """WLTC hücresinin ölçülen x(t)'si ile R̂(t_k) = R0·exp(z̄_ikiz(x_k)); x_k ikizin kapsamını (hücrelerinin ulaştığı en büyük x)
    aşarsa dışa taşıma yok: o CU'dan sonrası 'kapsam dışı'. Ölçülen kesişme kodu hucre_tablosu ile birebir aynı."""
    egri = {}
    for pid_t in sorted(set(ikiz_map.values())):
        for zc in ("z", "z_T"):
            egri[(pid_t, zc)] = ikiz_egri(mT, pid_t, zc)
    rows = []
    for hc, d in mW.groupby("hucre", sort=False):
        d = d.sort_values("cu").reset_index(drop=True)
        r0 = d.iloc[0]
        pid = int(r0.parameter_id)
        pid_t = int(ikiz_map[pid])
        gun, efc, x = d.gun.values, d.efc.values, d.x.values
        xs = np.maximum.accumulate(x)
        cuk = d.cu_kuresel.values
        base = dict(kume=kume, hucre=hc, parameter_id=pid, tur=r0.tur, T=r0["T"], chg=r0.chg, soc_min=r0.soc_min,
                    soc_max=r0.soc_max, n_cu=len(d), son_gun=gun[-1], son_efc=efc[-1], son_x=xs[-1])
        for esik in ESIKLER:
            lz = np.log(esik)
            xq = KAP_ESIK[esik]
            rk = Y.kesisme(xs, xq)
            kap_gun = Y.ara(gun, *rk) if rk else np.nan
            kap_efc = Y.ara(efc, *rk) if rk else np.nan
            for olcum, zc in (("ham", "z"), ("T25", "z_T")):
                ro = Y.kesisme(d[zc].values, lz)
                if ro:
                    j, w = ro
                    o = dict(olc_ulasti=True, olc_gun=Y.ara(gun, j, w), olc_efc=Y.ara(efc, j, w), olc_x=Y.ara(x, j, w),
                             olc_cu=int(cuk[j]) if np.isfinite(cuk[j]) else -1,
                             olc_cu_once=int(cuk[j - 1]) if j > 0 and np.isfinite(cuk[j - 1]) else -1,
                             olc_dx=float(x[j] - x[j - 1]) if j > 0 else 0.0)
                else:
                    o = dict(olc_ulasti=False, olc_gun=np.nan, olc_efc=np.nan, olc_x=np.nan, olc_cu=-1,
                             olc_cu_once=-1, olc_dx=np.nan, olc_zmax=float(np.nanmax(d[zc].values)))
                f, kapsam, nh = egri[(pid_t, zc)]
                kk = int((xs <= kapsam).sum())                       # kapsam içindeki ilk kk CU (xs azalmaz)
                zh = f(x[:kk]) if kk else np.array([])
                rp = Y.kesisme(zh, lz) if kk else None
                if rp:
                    j, w = rp
                    kes = dict(kes_ulasti=True, kes_gun=Y.ara(gun, j, w), kes_efc=Y.ara(efc, j, w), kes_x=Y.ara(x, j, w), kapsam_disi=False)
                else:
                    kes = dict(kes_ulasti=False, kes_gun=np.nan, kes_efc=np.nan, kes_x=np.nan, kapsam_disi=bool(kk < len(x)))
                xg = np.arange(0.0, kapsam + 1e-12, 0.0005)
                rg = Y.kesisme(f(xg), lz)
                xt = Y.ara(xg, *rg) if rg else np.nan
                rb = Y.kesisme(xs, xt) if np.isfinite(xt) else None
                kes["kesB_gun"] = Y.ara(gun, *rb) if rb else np.nan
                if kes["kes_ulasti"]:
                    kes["kes_gun_dis"], kes["kes_efc_dis"], kes["dis"] = kes["kes_gun"], kes["kes_efc"], False
                elif not kes["kapsam_disi"] and np.isfinite(xt):
                    kes["kes_gun_dis"], kes["kes_efc_dis"] = dis_kestir(gun, efc, xs, xt)
                    kes["dis"] = True
                else:
                    kes["kes_gun_dis"], kes["kes_efc_dis"], kes["dis"] = np.nan, np.nan, False
                kes["kes_x_ters"] = xt
                kes["sira_kes"] = ("R" if xt < xq else "K") if np.isfinite(xt) else ("K" if kapsam >= xq else "?")
                kes["sira_kes_t"] = sira(kes["kes_gun"], kap_gun)
                kes["ikiz_pid"], kes["ikiz_kapsam_x"], kes["ikiz_n_hucre"] = pid_t, kapsam, nh
                row = dict(base, olcum=olcum, model="IKIZ", esik=esik, kap_esik=xq, kap_gun=kap_gun, kap_efc=kap_efc, **o, **kes)
                row["sira_olc"] = sira(o["olc_gun"], kap_gun)
                row["olc_cu27"] = bool(o["olc_cu"] == Y.CU27 or o["olc_cu_once"] == Y.CU27)
                row["olc_cu27_tetik"] = bool(o["olc_cu"] == Y.CU27)
                if o["olc_ulasti"] and kes["kes_ulasti"]:
                    row["hata_gun"] = kes["kes_gun"] - o["olc_gun"]
                    row["hata_efc"] = kes["kes_efc"] - o["olc_efc"]
                    row["hata_pct_gun"] = 100 * row["hata_gun"] / o["olc_gun"]
                    row["hata_pct_efc"] = 100 * row["hata_efc"] / o["olc_efc"]
                else:
                    row["hata_gun"] = row["hata_efc"] = row["hata_pct_gun"] = row["hata_pct_efc"] = np.nan
                row["hata_x"] = xt - o["olc_x"] if (o["olc_ulasti"] and np.isfinite(xt)) else np.nan
                if o["olc_ulasti"] and np.isfinite(kes["kes_efc_dis"]):
                    row["hata_gun_dis"] = kes["kes_gun_dis"] - o["olc_gun"]
                    row["hata_efc_dis"] = kes["kes_efc_dis"] - o["olc_efc"]
                    row["hata_pct_efc_dis"] = 100 * row["hata_efc_dis"] / o["olc_efc"]
                else:
                    row["hata_gun_dis"] = row["hata_efc_dis"] = row["hata_pct_efc_dis"] = np.nan
                if not o["olc_ulasti"] and kes["kes_ulasti"]:
                    durum = "erken_alarm"
                elif o["olc_ulasti"] and kes["kes_ulasti"]:
                    durum = "ikisi"
                elif o["olc_ulasti"] and kes["kapsam_disi"]:
                    durum = "kapsam_disi"           # ikiz eğrisi bu x'e ulaşmıyor; dışa taşıma yapılmadı
                elif o["olc_ulasti"]:
                    durum = "kes_sansur"
                else:
                    durum = "hicbiri"
                row["durum"] = durum
                rows.append(row)
    return pd.DataFrame(rows), egri


# ---------------------------------------------------------------------------------------------- koşul düzeyi + sıra
def cogunluk(s):
    s = [v for v in s if v in ("R", "K")]
    if not s:
        return "?"
    nR, nK = s.count("R"), s.count("K")
    return "R" if nR > nK else ("K" if nK > nR else "?")


def kosul_tablosu(H):
    rows = []
    for (kume, olcum, model, esik, pid), g in H.groupby(["kume", "olcum", "model", "esik", "parameter_id"]):
        r = g.iloc[0]
        ik = g[g.durum == "ikisi"]
        uo = g[g.olc_ulasti]
        row = dict(kume=kume, olcum=olcum, model=model, esik=esik, parameter_id=pid, tur=r.tur, T=r["T"], chg=r.chg,
                   soc=f"{int(r.soc_min)}-{int(r.soc_max)}", n_hucre=len(g), n_olc_ulasti=int(g.olc_ulasti.sum()),
                   n_kes_ulasti=int(g.kes_ulasti.sum()), n_ikisi=len(ik), n_kes_sansur=int((g.durum == "kes_sansur").sum()),
                   n_erken_alarm=int((g.durum == "erken_alarm").sum()), n_kapsam_disi=int((g.durum == "kapsam_disi").sum()),
                   olc_gun=uo.olc_gun.mean(), olc_efc=uo.olc_efc.mean(), olc_x=uo.olc_x.mean(), olc_x_sd=uo.olc_x.std(),
                   kes_gun=g.kes_gun.mean(), kes_efc=g.kes_efc.mean(), kes_x_ters=g.kes_x_ters.mean(),
                   hata_gun=ik.hata_gun.mean(), hata_efc=ik.hata_efc.mean(), hata_pct_efc=ik.hata_pct_efc.mean(),
                   hata_pct_gun=ik.hata_pct_gun.mean(), hata_x=uo.hata_x.mean(),
                   sira_olc=cogunluk(list(g.sira_olc)),
                   sira_olc_D1=("R" if uo.olc_x.mean() <= r.kap_esik else "K") if len(uo) >= 2 else "?",
                   sira_kes=cogunluk(list(g.sira_kes)) if model == "KOPYA" else g.sira_kes.mode().iloc[0])
        row["sira_dogru"] = (row["sira_olc"] == row["sira_kes"]) if row["sira_olc"] in ("R", "K") and row["sira_kes"] in ("R", "K") else np.nan
        row["sira_dogru_D1"] = (row["sira_olc_D1"] == row["sira_kes"]) if row["sira_olc_D1"] in ("R", "K") and row["sira_kes"] in ("R", "K") else np.nan
        row["olc_cu27_hucre"] = ";".join(g[g.olc_cu27].hucre.tolist())
        row["olc_cu27_tetik_hucre"] = ";".join(g[g.olc_cu27_tetik == True].hucre.tolist())
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------- özet + GA
def ozet(H, K, B, seed=7):
    rows = []
    for (kume, olcum, esik), Hk in H.groupby(["kume", "olcum", "esik"]):
        pids = np.array(sorted(Hk.parameter_id.unique()))
        idx = Y.boot_idx(len(pids), B, seed)
        istat = {}
        # ortak alt küme: ölçülen ve altı modelin hepsinin test içinde eşiğe ulaştığı hücreler
        hm = Hk[Hk.model.isin(Y.MODELLER)]
        ortak = set(Hk.hucre.unique())
        for ad in Y.MODELLER:
            ortak &= set(hm[(hm.model == ad) & (hm.durum == "ikisi")].hucre)
        for model, g in Hk.groupby("model"):
            ik = g[g.durum == "ikisi"]
            ox = g[g.olc_ulasti & np.isfinite(g.hata_x)]
            od = g[g.olc_ulasti & np.isfinite(g.hata_efc_dis)]
            oo = g[g.hucre.isin(ortak) & np.isfinite(g.hata_efc)]
            row = dict(kume=kume, olcum=olcum, esik=esik, model=model, n_kosul=len(pids), n_olc_ulasti=int(g.olc_ulasti.sum()),
                       n_ikisi=len(ik), n_kes_sansur=int((g.durum == "kes_sansur").sum()),
                       n_erken_alarm=int((g.durum == "erken_alarm").sum()), n_kapsam_disi=int((g.durum == "kapsam_disi").sum()),
                       n_ortak=len(oo), n_dis=len(od),
                       n_dis_kullanilan=int((od.dis == True).sum()))
            st = {}
            for ad, col, src in (("gun", "hata_gun", ik), ("efc", "hata_efc", ik), ("pct", "hata_pct_efc", ik), ("x", "hata_x", ox),
                                 ("gun_dis", "hata_gun_dis", od), ("efc_dis", "hata_efc_dis", od), ("pct_dis", "hata_pct_efc_dis", od),
                                 ("gun_ortak", "hata_gun", oo), ("efc_ortak", "hata_efc", oo), ("pct_ortak", "hata_pct_efc", oo)):
                e = src.groupby("parameter_id")[col]
                n = e.size().reindex(pids).fillna(0).values
                s1 = e.sum().reindex(pids).fillna(0).values
                sa = e.apply(lambda v: np.abs(v).sum()).reindex(pids).fillna(0).values
                s2 = e.apply(lambda v: (v ** 2).sum()).reindex(pids).fillna(0).values
                N = n.sum()
                row[f"yan_{ad}"] = s1.sum() / N if N else np.nan
                row[f"mae_{ad}"] = sa.sum() / N if N else np.nan
                row[f"rmse_{ad}"] = np.sqrt(s2.sum() / N) if N else np.nan
                nb = n[idx].sum(1)
                with np.errstate(invalid="ignore", divide="ignore"):
                    bm = sa[idx].sum(1) / nb
                    by = s1[idx].sum(1) / nb
                    br = np.sqrt(s2[idx].sum(1) / nb)
                row[f"mae_{ad}_GA"] = "%.3g–%.3g" % Y.ga(bm)
                row[f"yan_{ad}_GA"] = "%.3g–%.3g" % Y.ga(by)
                row[f"rmse_{ad}_GA"] = "%.3g–%.3g" % Y.ga(br)
                st[ad] = bm
            # sıra (koşul düzeyi)
            kk = K[(K.kume == kume) & (K.olcum == olcum) & (K.esik == esik) & (K.model == model)].set_index("parameter_id").reindex(pids)
            dog = kk.sira_dogru.astype(float).values
            ok = np.isfinite(dog)
            row["sira_n_belirli"] = int(ok.sum())
            row["sira_n_dogru"] = int(np.nansum(dog))
            row["sira_yanlis_kosul"] = ";".join(str(int(p)) for p, v in zip(pids, dog) if np.isfinite(v) and v == 0)
            dd = np.where(ok, dog, 0.0)
            with np.errstate(invalid="ignore", divide="ignore"):
                bs = dd[idx].sum(1) / ok[idx].sum(1)
            row["sira_pay"] = row["sira_n_dogru"] / row["sira_n_belirli"] if row["sira_n_belirli"] else np.nan
            row["sira_pay_GA"] = "%.2f–%.2f" % Y.ga(bs)
            dog1 = kk.sira_dogru_D1.astype(float).values
            row["sira_D1_n_belirli"] = int(np.isfinite(dog1).sum())
            row["sira_D1_n_dogru"] = int(np.nansum(dog1))
            st["sira"] = bs
            istat[model] = st
            rows.append(row)
        # tek eğriye göre eşli fark (pozitif = model iyi)
        if "TEK_EGRI_fED" in istat:
            for row in rows:
                if row["kume"] == kume and row["olcum"] == olcum and row["esik"] == esik and row["model"] in istat:
                    for ad in ("gun", "efc", "pct", "x", "gun_dis", "efc_dis", "pct_dis", "gun_ortak", "efc_ortak", "pct_ortak"):
                        dfb = istat["TEK_EGRI_fED"][ad] - istat[row["model"]][ad]
                        row[f"mae_{ad}_kazanc_GA"] = "%.3g–%.3g" % Y.ga(dfb)
                        row[f"mae_{ad}_P_iyi"] = float(np.nanmean(dfb > 0))
                    dfs = istat[row["model"]]["sira"] - istat["TEK_EGRI_fED"]["sira"]
                    row["sira_pay_fark_GA"] = "%.2f–%.2f" % Y.ga(dfs)
    return pd.DataFrame(rows)


def xstar_tablosu(Kos, D, theta, kume, pids):
    """Her koşul için modelin x̂*(eşik) değeri (eşiğe ulaşmayan koşullar dahil)."""
    rows = []
    for pid in pids:
        r = Kos[Kos.parameter_id == pid].iloc[0].copy()
        r["C0"] = 2.92
        for esik in ESIKLER:
            for ad in Y.MODELLER:
                th = None if theta is None or ad == "LUH_FORMUL" else theta[(int(pid), ad)]
                rows.append(dict(kume=kume, parameter_id=int(pid), tur=r.tur, T=r["T"], chg=r.chg, soc_min=r.soc_min,
                                 soc_max=r.soc_max, esik=esik, model=ad, x_yildiz=Y.x_ters(ad, D, r, np.log(esik), theta=th)))
    return pd.DataFrame(rows)


def main():
    cu, ks, js, g3k, out = sys.argv[1:6]
    ikiz_csv = sys.argv[6] if len(sys.argv) > 6 else None
    t0 = datetime.datetime.now()
    D = json.load(open(js, encoding="utf-8"))
    print("G6 T1 başlangıç:", t0.strftime("%Y-%m-%d %H:%M:%S"))
    print("dondurulmuş JSON:", js, "SHA256", Y.sha(js), "| dondurma zamanı", D["zaman"])
    print("ortak.py SHA256:", Y.sha(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ortak.py")))
    # ---- eğitim: LOCO (yalnız koşul 1-64)
    mT = O.yukle(cu, ks, rd=D["rd"], soc=D["soc"], egitim=True, r0=D["r0"])
    assert mT.parameter_id.max() <= 64
    PT = O.uydurma_noktalari(mT)
    print("eğitim noktası (uydurma):", len(PT), "| hücre", mT.hucre.nunique(), "| koşul", mT.parameter_id.nunique())
    assert len(PT) == D["egitim_nokta"], "eğitim noktası sayısı dondurmayla aynı olmalı"
    theta = loco_hepsi(PT, D)
    json.dump({f"{k[0]}|{k[1]}": v for k, v in theta.items()}, open(os.path.join(out, "loco_theta.json"), "w", encoding="utf-8"), indent=0)
    print("LOCO uydurma bitti:", datetime.datetime.now().strftime("%H:%M:%S"), "| kat:", len({k[0] for k in theta}))
    for ad in Y.JSON_MODELLER + ["US_YASASI"]:
        A = np.array([theta[(p, ad)] for p in sorted({k[0] for k in theta})])
        f0 = np.array(D["modeller"][ad]["theta"] if ad != "US_YASASI" else [D["us_yasasi"]["a"], D["us_yasasi"]["b"]])
        print(f"  LOCO {ad}: parametre katlar arası en az/en çok (dondurulmuş):",
              "; ".join(f"{lo:.4g}/{hi:.4g} ({v:.4g})" for lo, hi, v in zip(A.min(0), A.max(0), f0)))
    # ---- WLTC: yalnız kestirim
    mW = O.yukle(cu, ks, rd=D["rd"], soc=D["soc"], egitim=False, r0=D["r0"])
    assert mW.parameter_id.min() >= 65
    print("WLTC hücre:", mW.hucre.nunique(), "koşul:", mW.parameter_id.nunique(), "(yalnız kestirim; uydurma yok)")
    allm = []
    for m in (mT, mW):
        m = Y.kuresel_cu(m, g3k)
        m = Y.sicaklik_duz(m, rd=D["rd"])
        allm.append(m)
    mT, mW = allm
    print("küresel CU eşleşmeyen satır:", int(mT.cu_kuresel.isna().sum() + mW.cu_kuresel.isna().sum()),
          "| t_pls eksik:", int(mT.t_pls.isna().sum() + mW.t_pls.isna().sum()))
    HW = hucre_tablosu(mW, D, "WLTC")
    HT = hucre_tablosu(mT, D, "LOCO_egitim", theta=theta)
    parts = [HW, HT]
    egri = None
    if ikiz_csv:
        IK = pd.read_csv(ikiz_csv)
        ikiz_map = dict(zip(IK.parameter_id.astype(int), IK.ikiz_pid.astype(int)))
        print("İKİZ eşlemesi (G2 cikti\\ikiz_kosul.csv, SHA256 %s):" % Y.sha(ikiz_csv), ikiz_map)
        HI, egri = ikiz_tablosu(mW, mT, ikiz_map)
        parts.append(HI)
    H = pd.concat(parts, ignore_index=True)
    H.to_csv(os.path.join(out, "reol_hucre.csv"), index=False)
    K = kosul_tablosu(H)
    K.to_csv(os.path.join(out, "reol_kosul.csv"), index=False)
    S = pd.concat([ozet(H[H.kume == "WLTC"], K, B_WLTC), ozet(H[H.kume == "LOCO_egitim"], K, B_LOCO)], ignore_index=True)
    S.to_csv(os.path.join(out, "reol_ozet.csv"), index=False)
    # x* tablosu: WLTC (dondurulmuş), eğitim (LOCO ve dondurulmuş)
    kosW = mW.groupby("parameter_id").first().reset_index()
    kosT = mT.groupby("parameter_id").first().reset_index()
    X = pd.concat([xstar_tablosu(kosW, D, None, "WLTC", sorted(kosW.parameter_id.unique())),
                   xstar_tablosu(kosT, D, theta, "LOCO_egitim", sorted(kosT.parameter_id.unique())),
                   xstar_tablosu(kosT, D, None, "egitim_dondurulmus", sorted(kosT.parameter_id.unique()))], ignore_index=True)
    if egri is not None:
        xr = []
        for pid in sorted(kosW.parameter_id.unique()):
            r = kosW[kosW.parameter_id == pid].iloc[0]
            f, kapsam, nh = egri[(ikiz_map[int(pid)], "z")]
            xg = np.arange(0.0, kapsam + 1e-12, 0.0005)
            zg = f(xg)
            for esik in ESIKLER:
                rg = Y.kesisme(zg, np.log(esik))
                xr.append(dict(kume="WLTC", parameter_id=int(pid), tur=r.tur, T=r["T"], chg=r.chg, soc_min=r.soc_min, soc_max=r.soc_max,
                               esik=esik, model="IKIZ", x_yildiz=Y.ara(xg, *rg) if rg else np.nan, ikiz_pid=ikiz_map[int(pid)],
                               ikiz_kapsam_x=kapsam))
        X = pd.concat([X, pd.DataFrame(xr)], ignore_index=True)
        print("\n== İKİZ: koşul başına kapsam ve durum (ham) ==")
        hi = H[(H.model == "IKIZ") & (H.olcum == "ham")]
        print(hi.groupby(["esik", "parameter_id", "ikiz_pid"]).agg(kapsam_x=("ikiz_kapsam_x", "first"), x_yildiz=("kes_x_ters", "first"),
                                                                     son_x_wltc=("son_x", "max"),
                                                                     durum=("durum", lambda s: ",".join(sorted(s)))).round(3).to_string())
    X.to_csv(os.path.join(out, "reol_xstar_kosul.csv"), index=False)

    # ------------------------------------------------------------------------------------------------ log
    for kume in ("WLTC", "LOCO_egitim"):
        print(f"\n######## {kume} ########")
        for esik in ESIKLER:
            s = S[(S.kume == kume) & (S.olcum == "ham") & (S.esik == esik)]
            print(f"\n== R/R0 = {esik} (ham ölçüm) — kesişme zamanı hatası (kestirilen − ölçülen; yalnız ikisi de gözlenen hücreler) ==")
            print(s[["model", "n_olc_ulasti", "n_ikisi", "n_kes_sansur", "n_erken_alarm", "n_kapsam_disi", "yan_gun", "mae_gun", "mae_gun_GA", "rmse_gun",
                     "yan_efc", "mae_efc", "mae_efc_GA", "yan_pct", "mae_pct", "mae_pct_GA", "yan_x", "mae_x", "mae_x_GA"]].round(3).to_string(index=False))
            print(s[["model", "mae_gun_kazanc_GA", "mae_gun_P_iyi", "mae_efc_kazanc_GA", "mae_efc_P_iyi", "mae_x_kazanc_GA", "mae_x_P_iyi"]].to_string(index=False))
            print("-- ortak alt küme (ölçülen + altı model test içinde) ve dışkestirimli (sansürlü kestirim son hızla uzatıldı) --")
            print(s[["model", "n_ortak", "yan_efc_ortak", "mae_efc_ortak", "mae_efc_ortak_GA", "mae_efc_ortak_kazanc_GA", "mae_efc_ortak_P_iyi",
                     "mae_pct_ortak", "n_dis", "n_dis_kullanilan", "yan_efc_dis", "mae_efc_dis", "mae_efc_dis_GA", "mae_efc_dis_kazanc_GA",
                     "mae_efc_dis_P_iyi", "yan_pct_dis", "mae_pct_dis", "mae_gun_dis"]].round(3).to_string(index=False))
            print(f"-- sıra: %{int(100 * (1 - KAP_ESIK[esik]))} kapasite mi, R/R0 = {esik} mi önce? (koşul düzeyi, çoğunluk kuralı) --")
            print(s[["model", "sira_n_belirli", "sira_n_dogru", "sira_pay", "sira_pay_GA", "sira_pay_fark_GA", "sira_yanlis_kosul",
                     "sira_D1_n_belirli", "sira_D1_n_dogru"]].to_string(index=False))
        if kume == "WLTC":
            for esik in ESIKLER:
                k = K[(K.kume == kume) & (K.olcum == "ham") & (K.esik == esik)]
                print(f"\n== WLTC koşul başına, R/R0 = {esik} ==")
                pv = k.pivot_table(index=["parameter_id", "T", "chg", "soc"], columns="model",
                                   values=["hata_efc"], aggfunc="first").round(0)
                print(k[k.model == "ANA_B2"][["parameter_id", "T", "chg", "soc", "n_olc_ulasti", "olc_gun", "olc_efc", "olc_x", "olc_x_sd", "sira_olc", "sira_olc_D1", "olc_cu27_hucre", "olc_cu27_tetik_hucre"]].round(3).to_string(index=False))
                print(pv.to_string())
                pv2 = k.pivot_table(index=["parameter_id"], columns="model", values=["kes_x_ters"], aggfunc="first").round(3)
                print(pv2.to_string())
                pv3 = k.pivot_table(index=["parameter_id"], columns="model", values=["sira_kes"], aggfunc="first")
                print(pv3.to_string())
    # E3
    print("\n######## E3: ölçülen R 25 °C'ye çekildi (ln R25 = ln R + 0,0196·(T − 25)); modeller değişmedi ########")
    for kume in ("WLTC", "LOCO_egitim"):
        for esik in ESIKLER:
            a = S[(S.kume == kume) & (S.esik == esik)].pivot_table(index="model", columns="olcum", values=["mae_gun", "mae_efc", "mae_x", "sira_n_dogru", "sira_n_belirli"], aggfunc="first")
            print(f"\n-- {kume}, R/R0 = {esik} --")
            print(a.round(3).to_string())
            h = H[(H.kume == kume) & (H.esik == esik) & (H.model == "ANA_B2")]
            hh = h[h.olcum == "ham"].set_index("hucre")
            ht = h[h.olcum == "T25"].set_index("hucre")
            ok = hh.olc_ulasti & ht.olc_ulasti
            dg = (ht.olc_gun - hh.olc_gun)[ok]
            print(f"   ölçülen kesişme kayması (T25 − ham), gün: ortanca {dg.median():.2f}, en çok |{dg.abs().max():.1f}|; "
                  f"ulaşan hücre ham {int(hh.olc_ulasti.sum())}, T25 {int(ht.olc_ulasti.sum())}; sıra değişen hücre "
                  f"{int((hh.sira_olc != ht.sira_olc).sum())}")
            c27 = hh[hh.olc_cu27]
            print(f"   ham ölçümde kesişme parantezi CU 28'i (küresel cu 27) içeren hücre: {len(c27)} -> {', '.join(c27.index)}")
            c27 = hh[hh.olc_cu27_tetik == True]
            print(f"   ham ölçümde eşiği ilk aşan ölçüm CU 28 olan hücre: {len(c27)} -> {', '.join(c27.index)}")
            c27t = ht[ht.olc_cu27]
            print(f"   T25'te parantez CU 28'i içeren: {len(c27t)} -> {', '.join(c27t.index)}")
            c27t = ht[ht.olc_cu27_tetik == True]
            print(f"   T25'te eşiği ilk aşan ölçüm CU 28 olan: {len(c27t)} -> {', '.join(c27t.index)}")
            sd = hh.index[(hh.sira_olc != ht.sira_olc.reindex(hh.index))]
            if len(sd):
                print("   sırası değişen hücreler (ham -> T25):", ", ".join(f"{h}:{hh.sira_olc[h]}->{ht.sira_olc[h]}" for h in sd))
    # A/B yolu farkı
    hb = H[(H.olcum == "ham") & np.isfinite(H.kes_gun) & np.isfinite(H.kesB_gun) & (H.model != "KOPYA")]
    print("\nA (R̂ CU'da, zamanda ara değer) − B (x̂* üzerinden) farkı, gün: ortanca |fark|",
          round(float((hb.kes_gun - hb.kesB_gun).abs().median()), 2), "| %95", round(float((hb.kes_gun - hb.kesB_gun).abs().quantile(0.95)), 2))
    print("\nx̂* (model), koşullar arası yayılım:")
    for kume in ("WLTC", "LOCO_egitim"):
        xx = X[(X.kume == kume)]
        if kume == "LOCO_egitim":
            xx = xx[xx.tur == "cevrim"]
        for esik in ESIKLER:
            g = xx[xx.esik == esik].groupby("model").x_yildiz.agg(["min", "max", "std"]).round(3)
            ko = K[(K.kume == kume) & (K.olcum == "ham") & (K.esik == esik) & (K.model == "ANA_B2") & (K.n_olc_ulasti >= 2)]
            if kume == "LOCO_egitim":
                ko = ko[ko.tur == "cevrim"]
            print(f"  {kume}, R/R0={esik}: ölçülen koşul ort. x* en az {ko.olc_x.min():.3f}, en çok {ko.olc_x.max():.3f}, SD {ko.olc_x.std():.3f} (n={len(ko)})")
            xm = xx[xx.esik == esik].pivot_table(index="parameter_id", columns="model", values="x_yildiz")
            xo = ko.set_index("parameter_id").olc_x
            ek = []
            for ad in xm.columns:
                a = xm[ad].reindex(xo.index)
                r = np.corrcoef(a.values, xo.values)[0, 1] if a.std() > 1e-9 else np.nan
                ek.append(dict(model=ad, r_kosul=r, mae_kosul=float(np.mean(np.abs(a.values - xo.values))),
                               yan_kosul=float(np.mean(a.values - xo.values))))
            g = g.join(pd.DataFrame(ek).set_index("model"))
            print(g.round(3).to_string())
    print("\nbitiş:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
