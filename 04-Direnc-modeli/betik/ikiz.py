# Direnç modeli çalışması ikiz koşul ek sınaması (SINIF d = sonradan; eşdeğerlik sınırı rapora hesaptan önce yazıldı, 23:54:16).
# Girdi: ek_sinama.py'nin nokta kestirimleri (wltc_nokta_ek_kestirim.csv) + veri (yaşlanma hızı için).
# Kullanım: python ikiz.py <kit_cu_R.csv> <kit_kosul.csv> <cikti>
import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O

cu, ks, out = sys.argv[1:4]
NB = 2000
SW = {"<=%10": 2.88, "%10-20": 2.47, "%20-30": 2.76, ">%30": 3.71, "hepsi": 2.73}   # rapora önceden yazılan sınır (ana_tablo_wltc_dilim.csv)
P = pd.read_csv(os.path.join(out, "wltc_nokta_ek_kestirim.csv"))
K = pd.read_csv(ks)
log = open(os.path.join(out, "ikiz.log"), "w", encoding="utf-8")


def p(*a):
    s = " ".join(str(x) for x in a); print(s); log.write(s + "\n"); log.flush()


p("ikiz.py:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
# ikiz eşlemesi (ek_sinama.py ile aynı kural)
ikiz = {}
for r in K[K.parameter_id >= 65].itertuples():
    c = K[(K.tur == "cevrim") & (K["T"] == r.T) & (K.soc_min == r.soc_min) & (K.soc_max == r.soc_max) & np.isclose(K.chg, r.chg)]
    d = (c.dch - r.dch).abs()
    sec = c[d == d.min()]
    ikiz[int(r.parameter_id)] = dict(ikiz_pid=[int(v) for v in sec.parameter_id], aday=[int(v) for v in c.parameter_id],
                                     aday_dch=[float(v) for v in c.dch], ikiz_dch=float(sec.dch.iloc[0]), wltc_dch=float(r.dch))
p("eşleme:", ikiz)

e = {m: P.z.values - P[f"z_{m}"].values for m in ("IKIZ", "KOPYA", "ANA_B2", "TEK_EGRI_fED")}
pe = {m: (np.exp(v) - 1) * 100 for m, v in e.items()}
ortak = np.isfinite(pe["IKIZ"]) & np.isfinite(pe["KOPYA"])
P["dl"] = P.dilim
gr = {dl: (P.dl.values == dl) for dl in SW if dl != "hepsi"}
gr["hepsi"] = np.ones(len(P), bool)
pids = np.array(sorted(P.parameter_id.unique()))
pidv = P.parameter_id.values
idx_p = {q: np.where(pidv == q)[0] for q in pids}
rng = np.random.default_rng(41)
secs = [rng.choice(pids, len(pids), replace=True) for _ in range(NB)]
sw_art = P.sigmaw_artik.values; sw_k = P.sigmaw_k.values


def sw_rmse(s2):
    return float(np.sqrt(np.exp(2 * s2) - 2 * np.exp(s2 / 2) + 1) * 100)


def ist(ii, okm):
    """ii: indeksler; okm: ortak maske. İkiz sapması, RMSE'ler, σw."""
    j = ii[okm[ii]]
    out_ = {}
    out_["sapma"] = np.mean(pe["IKIZ"][j]) if len(j) else np.nan
    for m in ("IKIZ", "KOPYA", "ANA_B2", "TEK_EGRI_fED"):
        out_[m] = np.sqrt(np.mean(pe[m][j] ** 2)) if len(j) else np.nan
    js = ii[sw_k[ii] >= 2]
    out_["SIGMA_W"] = sw_rmse(np.sum(sw_art[js] ** 2) / np.sum((sw_k[js] - 1) / sw_k[js])) if len(js) else np.nan
    return out_


rows = []
for dl, msk in gr.items():
    base = np.where(msk)[0]
    o0 = ist(base, ortak)
    bs = []
    for sec in secs:
        ii = np.concatenate([idx_p[q] for q in sec]); ii = ii[msk[ii]]
        bs.append(ist(ii, ortak))
    B = pd.DataFrame(bs)
    row = dict(dilim=dl, n_nokta_ortak=int((msk & ortak).sum()), n_kosul=int(P[msk & ortak].parameter_id.nunique()), esdeger_sinir_sigmaw=SW[dl],
               ikiz_sapma=o0["sapma"], ikiz_sapma_GA=np.nanpercentile(B.sapma, [2.5, 97.5]).round(2).tolist(),
               IKIZ=o0["IKIZ"], KOPYA=o0["KOPYA"], ANA_B2=o0["ANA_B2"], TEK_EGRI_fED=o0["TEK_EGRI_fED"], SIGMA_W=o0["SIGMA_W"])
    for m in ("KOPYA", "ANA_B2", "TEK_EGRI_fED", "SIGMA_W"):
        d = B["IKIZ"] - B[m]
        row[f"ikiz_eksi_{m}"] = o0["IKIZ"] - o0[m]
        row[f"ikiz_eksi_{m}_GA"] = np.nanpercentile(d, [2.5, 97.5]).round(2).tolist()
    lo, hi = row["ikiz_sapma_GA"]; s = SW[dl]
    lo2, hi2 = row["ikiz_eksi_KOPYA_GA"]; lo3, hi3 = row["ikiz_eksi_SIGMA_W_GA"]
    row["sapma_esdeger"] = bool(-s <= lo and hi <= s)
    row["kopya_farki_esdeger"] = bool(-s <= lo2 and hi2 <= s)
    row["sigmaw_farki_esdeger"] = bool(-s <= lo3 and hi3 <= s)
    rows.append(row)
R = pd.DataFrame(rows)
R.to_csv(os.path.join(out, "ikiz_dilim.csv"), index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
p("\n== İkiz: x dilimleri, CU noktaları (ikiz ve kopyanın ikisinin de tanımlı olduğu ortak alt küme); aralık: WLTC koşulları, 2000 ==")
p(R.round(2).to_string(index=False))

# koşul başına
kr = []
for pid, d in P.groupby("parameter_id"):
    ii = d.index.values; r = d.iloc[0]; t = ikiz[int(pid)]
    row = dict(parameter_id=int(pid), T=r["T"], profil=int(r.age_profile), soc=f"{int(r.soc_min)}-{int(r.soc_max)}", chg=r.chg, wltc_dch=round(t["wltc_dch"], 3),
               ikiz_pid=t["ikiz_pid"][0], ikiz_dch=t["ikiz_dch"], aday_pid=t["aday"], aday_dch=t["aday_dch"])
    for tag, msk in (("hepsi", np.ones(len(d), bool)), ("x>20", d.x.values > 0.20)):
        j = ii[msk]
        ok_ = np.isfinite(pe["IKIZ"][j])
        row[f"n_{tag}"] = int(ok_.sum())
        row[f"ikiz_rmse_{tag}"] = float(np.sqrt(np.mean(pe["IKIZ"][j][ok_] ** 2))) if ok_.any() else np.nan
        row[f"ikiz_sapma_{tag}"] = float(np.mean(pe["IKIZ"][j][ok_])) if ok_.any() else np.nan
        for m in ("KOPYA", "ANA_B2", "TEK_EGRI_fED"):
            k_ = np.isfinite(pe[m][j])
            row[f"{m}_rmse_{tag}"] = float(np.sqrt(np.mean(pe[m][j][k_] ** 2))) if k_.any() else np.nan
    row["ikiz_x_kapsam"] = float(d.x[np.isfinite(pe["IKIZ"][ii])].max())
    row["wltc_x_max"] = float(d.x.max())
    kr.append(row)
KR = pd.DataFrame(kr)
KR.to_csv(os.path.join(out, "ikiz_kosul.csv"), index=False)
p("\n== Koşul başına ikiz ==")
p(KR[["parameter_id", "T", "profil", "soc", "chg", "wltc_dch", "ikiz_pid", "ikiz_dch", "n_hepsi", "ikiz_rmse_hepsi", "ikiz_sapma_hepsi", "KOPYA_rmse_hepsi",
      "ANA_B2_rmse_hepsi", "TEK_EGRI_fED_rmse_hepsi", "ikiz_rmse_x>20", "ikiz_sapma_x>20", "ikiz_x_kapsam", "wltc_x_max"]].round(2).to_string(index=False))

# 4. yaşlanma hızı: x = 0,10 ve 0,20'ye ulaşma günü ve EFC
mt = O.yukle(cu, ks, egitim=True); mw = O.yukle(cu, ks, egitim=False)


def ulasma(m):
    out_ = []
    for hc, d in m.groupby("hucre"):
        xs = np.maximum.accumulate(d.x.values)
        for q in (0.10, 0.20):
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            w = (q - xs[j - 1]) / (xs[j] - xs[j - 1])
            out_.append(dict(hucre=hc, parameter_id=int(d.parameter_id.iloc[0]), q=q, gun=d.gun.values[j - 1] + w * (d.gun.values[j] - d.gun.values[j - 1]),
                             efc=d.efc.values[j - 1] + w * (d.efc.values[j] - d.efc.values[j - 1])))
    return pd.DataFrame(out_)


Ut = ulasma(mt); Uw = ulasma(mw)
yr = []
for pid in pids:
    t = ikiz[int(pid)]["ikiz_pid"][0]
    for q in (0.10, 0.20):
        a = Uw[(Uw.parameter_id == pid) & np.isclose(Uw.q, q)]; b = Ut[(Ut.parameter_id == t) & np.isclose(Ut.q, q)]
        r = dict(parameter_id=int(pid), ikiz_pid=t, q=q, n_wltc=len(a), n_ikiz=len(b),
                 gun_wltc=a.gun.mean() if len(a) else np.nan, gun_ikiz=b.gun.mean() if len(b) else np.nan,
                 efc_wltc=a.efc.mean() if len(a) else np.nan, efc_ikiz=b.efc.mean() if len(b) else np.nan)
        r["gun_orani_wltc_ikiz"] = r["gun_wltc"] / r["gun_ikiz"]; r["efc_orani_wltc_ikiz"] = r["efc_wltc"] / r["efc_ikiz"]
        r["gun_fark"] = r["gun_wltc"] - r["gun_ikiz"]; r["efc_fark"] = r["efc_wltc"] - r["efc_ikiz"]
        yr.append(r)
Y = pd.DataFrame(yr).merge(KR[["parameter_id", "T", "profil", "soc", "chg"]], on="parameter_id")
Y.to_csv(os.path.join(out, "ikiz_yaslanma_hizi.csv"), index=False)
p("\n== Aynı kayba ulaşma: WLTC ile ikiz (kopya ortalamaları) ==")
p(Y[["parameter_id", "ikiz_pid", "T", "profil", "chg", "q", "n_wltc", "n_ikiz", "gun_wltc", "gun_ikiz", "gun_orani_wltc_ikiz", "efc_wltc", "efc_ikiz", "efc_orani_wltc_ikiz"]].round(2).to_string(index=False))
for q in (0.10, 0.20):
    s = Y[np.isclose(Y.q, q)].dropna(subset=["gun_orani_wltc_ikiz"])
    p(f"q={q:.2f}: koşul {len(s)}; gün oranı ortanca {s.gun_orani_wltc_ikiz.median():.2f} (en az {s.gun_orani_wltc_ikiz.min():.2f}, en çok {s.gun_orani_wltc_ikiz.max():.2f}), "
      f"WLTC daha uzun: {(s.gun_orani_wltc_ikiz > 1).sum()}; EFC oranı ortanca {s.efc_orani_wltc_ikiz.median():.2f} (en az {s.efc_orani_wltc_ikiz.min():.2f}, en çok {s.efc_orani_wltc_ikiz.max():.2f}), "
      f"WLTC daha çok EFC: {(s.efc_orani_wltc_ikiz > 1).sum()}")
p("bitti:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
