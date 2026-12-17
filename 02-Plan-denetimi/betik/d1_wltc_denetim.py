# Plan denetimi — pilotun WLTC sonucunun denetimi (SONRADAN, zaten bakılmış sonuç; MODEL SEÇİMİ İÇİN KULLANILMAZ).
# Yalnız pilotun biçimi (T kategorik + soc_min + soc_max + chg + dch; her q'da ayrı OLS, çevrimden) ve tek eğri sınanır.
# Direnç modeli çalışmasının aday biçimleri burada WLTC'de DEĞERLENDİRİLMEZ (bkz. cikti\G2_oneriler_onkayit.md).
# Kullanım: python d1_wltc_denetim.py <kit_cu_R.csv> <kit_kosul.csv> <cikti klasörü>
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

from d1_ortak import rmse_pct, seviyeler, tablo, tasarim, yukle

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 40)
OUT = Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
print("başlangıç:", time.strftime("%Y-%m-%d %H:%M:%S"))
M, K = yukle(sys.argv[1], sys.argv[2])
QG = tuple(np.round(np.arange(0.05, 0.3001, 0.025), 3))
RNG = np.random.default_rng(20261117)


def modeller(L, q, dch_mod="ham"):
    """q dilimi: eğitim (takvim+çevrim) ve WLTC. Dönüş: te tablosu + tahminler."""
    tr = L[(L.q == q) & (L.tur != "WLTC")]
    cv = tr[tr.tur == "cevrim"]
    te = L[(L.q == q) & (L.tur == "WLTC")].copy()
    te = te[te.groupby("pid").z.transform("size") >= 2].copy()
    if len(te) < 6 or cv.pid.nunique() < 12:
        return None
    s = te.groupby("pid").z.transform("sum"); n = te.groupby("pid").z.transform("size")
    P = {}
    P["tek_egri"] = np.full(len(te), tr.z.mean())
    P["tek_egri_cevrim"] = np.full(len(te), cv.z.mean())
    for ad, des, dm in (("pilot", "pilot", dch_mod), ("pilot_dch033", "pilot", "kirp"), ("pilot_dchsiz", "pilot-d", "ham")):
        X = tasarim(cv, des)
        b = np.linalg.lstsq(X, cv.z.values, rcond=None)[0]
        tt = te.copy()
        if dm == "kirp":
            tt["dch"] = np.maximum(tt.dch, 0.33)
        P[ad] = tasarim(tt, des) @ b
    ikiz = []
    for r in te.itertuples():
        c = cv[(cv["T"] == r.T) & (cv.soc_min == r.soc_min) & (cv.soc_max == r.soc_max) & np.isclose(cv.chg, r.chg)]
        if len(c):
            c = c[(c.dch - r.dch).abs() == (c.dch - r.dch).abs().min()]
        ikiz.append(c.z.mean() if len(c) else np.nan)
    P["ikiz"] = np.array(ikiz)
    P["kopya_tabani"] = ((s - te.z) / (n - 1)).values
    # σw tabanı: WLTC koşul içi birleşik SD (mükemmel koşul ortalaması kestiriminin beklenen hatası)
    dev = te.z - te.groupby("pid").z.transform("mean")
    sw = np.sqrt((dev ** 2).sum() / (len(te) - te.pid.nunique()))
    return te, P, sw, cv, tr


def tablo_q(L, etiket):
    rows = []
    for q in QG:
        r = modeller(L, q)
        if r is None:
            continue
        te, P, sw, cv, tr = r
        row = dict(varyant=etiket, q=q, n_hucre=len(te), n_kosul=te.pid.nunique(), n_egitim_kosul=cv.pid.nunique(),
                   sigma_w_taban=float((np.exp(sw) - 1) * 100), dx_ortanca=float(te.dx.median()),
                   dx_gt05_pay=float((te.dx > 0.05).mean()))
        for ad, p in P.items():
            row[ad] = rmse_pct(te.z.values - p)
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------ A. Temel yeniden üretim + R0 + enterpolasyon varyantları
TUM = []
mm = tablo(M, K)
L_base = seviyeler(mm, qs=QG)
TUM.append(tablo_q(L_base, "temel (R0=ilk, dogrusal)"))
for r0 in ("erken_reg", "mutlak"):
    TUM.append(tablo_q(seviyeler(tablo(M, K, r0=r0), qs=QG), f"R0={r0}"))
TUM.append(tablo_q(seviyeler(mm, qs=QG, yontem="kati"), "enterpolasyon=kati (dx<=0,05)"))
TUM.append(tablo_q(seviyeler(mm, qs=QG, yontem="en_yakin", pencere=0.0125), "enterpolasyon=yok (en yakin CU, ±0,0125)"))
# rehberli: ortak eğri YALNIZ eğitim noktalarından
d = mm[(mm.tur != "WLTC") & (mm.x >= 0) & (mm.x <= 0.45)]
a3 = np.linalg.lstsq(np.column_stack([d.x, d.x ** 2, d.x ** 3]), d.z.values, rcond=None)[0]
f_tr = lambda x: a3[0] * x + a3[1] * x ** 2 + a3[2] * x ** 3
TUM.append(tablo_q(seviyeler(mm, qs=QG, yontem="rehberli", f_egri=f_tr), "enterpolasyon=rehberli (egri yalniz egitimden)"))
TUM.append(tablo_q(seviyeler(tablo(M, K, rd="Rd_1s"), qs=QG), "tanim=Rd_1s (bosaltim darbesi)"))
TUM.append(tablo_q(seviyeler(tablo(M, K, rd="Z_ref"), qs=QG), "tanim=Z_ref (EIS)"))
A = pd.concat(TUM, ignore_index=True)
A.to_csv(OUT / "wltc_varyant.csv", index=False)
kol = ["varyant", "q", "n_hucre", "n_kosul", "tek_egri", "pilot", "pilot_dchsiz", "pilot_dch033", "ikiz", "kopya_tabani", "sigma_w_taban", "dx_gt05_pay"]
print("\n=== A. WLTC hata (R'nin %'si, RMSE), varyantlar ===")
for v, g in A.groupby("varyant", sort=False):
    print("\n--", v)
    print(g[kol[1:]].round(2).to_string(index=False))

# ------------------------------------------------------------ B. Koşul düzeyinde eşli karşılaştırma (temel)
print("\n=== B. Koşul düzeyi: |yanlılık| ve MSE, tek eğri - pilot; işaret testi ve Wilcoxon ===")
BR = []; KB = []
for q in QG:
    r = modeller(L_base, q)
    if r is None:
        continue
    te, P, sw, cv, tr = r
    for ad in ("pilot", "pilot_dchsiz", "ikiz"):
        e1 = te.z.values - P["tek_egri"]; e2 = te.z.values - P[ad]
        g1 = pd.Series((np.exp(e1) - 1) ** 2).groupby(te.pid.values).mean()
        g2 = pd.Series((np.exp(e2) - 1) ** 2).groupby(te.pid.values).mean()
        b1 = pd.Series(e1).groupby(te.pid.values).mean(); b2 = pd.Series(e2).groupby(te.pid.values).mean()
        k = int((g2 < g1).sum()); n = len(g1)
        pw = wilcoxon(g1.values, g2.values).pvalue if n >= 6 else np.nan
        BR.append(dict(q=q, model=ad, n_kosul=n, model_daha_iyi_kosul=k, isaret_p=binomtest(k, n, 0.5).pvalue,
                       wilcoxon_p=pw, en_buyuk_yanlilik_tek=float(np.abs(np.exp(b1) - 1).max() * 100),
                       en_buyuk_yanlilik_model=float(np.abs(np.exp(b2) - 1).max() * 100)))
    if q in (0.1, 0.2, 0.25, 0.3):
        bb = pd.DataFrame(dict(pid=te.pid.values, T=te["T"].values, profil=te.age_profile.values, z=te.z.values,
                               e_tek=te.z.values - P["tek_egri"], e_pilot=te.z.values - P["pilot"], e_ikiz=te.z.values - P["ikiz"]))
        kb = bb.groupby("pid").agg(T=("T", "first"), profil=("profil", "first"), n=("z", "size"), RR0=("z", lambda s: np.exp(s.mean())),
                                    yan_tek=("e_tek", "mean"), yan_pilot=("e_pilot", "mean"), yan_ikiz=("e_ikiz", "mean"))
        for c in ("yan_tek", "yan_pilot", "yan_ikiz"):
            kb[c] = (np.exp(kb[c]) - 1) * 100
        kb["q"] = q
        KB.append(kb.reset_index())
BR = pd.DataFrame(BR)
# Holm düzeltmesi (pilot, işaret testi, q ızgarası)
bp = BR[BR.model == "pilot"].sort_values("isaret_p").copy()
mh = len(bp); bp["holm_p"] = np.minimum(1, np.maximum.accumulate((mh - np.arange(mh)) * bp.isaret_p.values))
BR = BR.merge(bp[["q", "model", "holm_p"]], on=["q", "model"], how="left")
BR.to_csv(OUT / "wltc_kosul_esli.csv", index=False)
print(BR.round(4).to_string(index=False))
KB = pd.concat(KB, ignore_index=True)
KB.to_csv(OUT / "wltc_kosul_yanlilik.csv", index=False)
print("\nKoşul başına yanlılık (ölçülen − kestirilen, R'nin %'si; + = model düşük kestiriyor):")
print(KB.round(1).to_string(index=False))

# ------------------------------------------------------------ C. Kesişme noktası: eğitim + WLTC koşulları birlikte yeniden örneklenerek
print("\n=== C. Kesişme q*: pilot modelin tek eğriyi bu q'dan itibaren hep geçtiği en küçük ızgara düzeyi (B=2000) ===")
trp = L_base[L_base.tur != "WLTC"].pid.unique(); tep = L_base[L_base.tur == "WLTC"].pid.unique()
PRE = {}
for q in QG:
    D = L_base[L_base.q == q]
    PRE[q] = dict(
        tr_z={p: g.z.values for p, g in D[D.tur != "WLTC"].groupby("pid")},
        cv={p: (tasarim(g, "pilot"), g.z.values) for p, g in D[D.tur == "cevrim"].groupby("pid")},
        te={p: (tasarim(g, "pilot"), g.z.values) for p, g in D[D.tur == "WLTC"].groupby("pid")})


def _rm(e):
    return float(np.sqrt(np.mean((np.exp(e) - 1) ** 2)) * 100)


qstar = []; oran_bs = {q: [] for q in QG}; delta_bs = {q: [] for q in QG}
for bi in range(2000):
    s_tr = RNG.choice(trp, len(trp), replace=True); s_te = RNG.choice(tep, len(tep), replace=True)
    dl = []
    for q in QG:
        P_ = PRE[q]
        trz = [P_["tr_z"][p] for p in s_tr if p in P_["tr_z"]]
        cvl = [P_["cv"][p] for p in s_tr if p in P_["cv"]]
        tel = [P_["te"][p] for p in s_te if p in P_["te"]]
        nte = sum(len(t[1]) for t in tel)
        if nte < 6 or len(cvl) < 12:
            dl.append(np.nan); continue
        X = np.vstack([c[0] for c in cvl]); zc = np.concatenate([c[1] for c in cvl])
        b = np.linalg.lstsq(X, zc, rcond=None)[0]
        Xe = np.vstack([t[0] for t in tel]); ze = np.concatenate([t[1] for t in tel])
        e1 = _rm(ze - np.concatenate(trz).mean()); e2 = _rm(ze - Xe @ b)
        dl.append(e1 - e2); delta_bs[q].append(e1 - e2)
        # tek eğri / kopya tabanı (aynı yeniden örneklemde)
        ek = []
        for t in tel:
            zt = t[1]
            if len(zt) >= 2:
                ek.append(zt - (zt.sum() - zt) / (len(zt) - 1))
        e3 = _rm(np.concatenate(ek)) if ek else np.nan
        oran_bs[q].append(e1 / e3 if e3 and e3 > 0 else np.nan)
    dl = np.array(dl)
    qs_ok = [i for i in range(len(QG)) if not np.isnan(dl[i])]
    qq = np.nan
    for i in qs_ok:
        if all(dl[j] > 0 for j in qs_ok if j >= i):
            qq = QG[i]; break
    qstar.append(qq)
qstar = np.array(qstar, float)
vc = pd.Series(qstar).value_counts(dropna=False).sort_index()
print("q* dağılımı (pay):"); print((vc / len(qstar)).round(3).to_string())
CC = pd.DataFrame([dict(q=q, delta_ort=np.nanmean(delta_bs[q]), delta_GA_alt=np.nanpercentile(delta_bs[q], 2.5),
                        delta_GA_ust=np.nanpercentile(delta_bs[q], 97.5), P_pilot_iyi=np.nanmean(np.array(delta_bs[q]) > 0),
                        tek_bolu_kopya_ort=np.nanmean(oran_bs[q]), tek_bolu_kopya_GA_alt=np.nanpercentile(oran_bs[q], 2.5),
                        tek_bolu_kopya_GA_ust=np.nanpercentile(oran_bs[q], 97.5)) for q in QG if len(delta_bs[q])])
CC.to_csv(OUT / "wltc_kesisme_bootstrap.csv", index=False)
pd.DataFrame(dict(qstar=qstar)).to_csv(OUT / "wltc_qstar_bootstrap.csv", index=False)
print(CC.round(3).to_string(index=False))

# ------------------------------------------------------------ D. Pilot model katsayıları (dch dahil) — dışa taşıma etkisi
print("\n=== D. Pilot modelin dch katsayısı (her q; ln birimi / C) ve WLTC'de dch'nin katkısı ===")
rows = []
for q in QG:
    r = modeller(L_base, q)
    if r is None:
        continue
    te, P, sw, cv, tr = r
    X = tasarim(cv, "pilot"); b = np.linalg.lstsq(X, cv.z.values, rcond=None)[0]
    res = cv.z.values - X @ b
    cov = np.linalg.inv(X.T @ X) * (res @ res) / (len(cv) - X.shape[1])
    rows.append(dict(q=q, b_dch=b[-1], se_dch=np.sqrt(cov[-1, -1]), b_chg=b[-2], se_chg=np.sqrt(cov[-2, -2]),
                     wltc_dch_ort=te.dch.mean(), dch_katkisi_ort_pct=float((np.exp(b[-1] * (te.dch.mean() - 0.33)) - 1) * 100)))
D = pd.DataFrame(rows); D.to_csv(OUT / "wltc_dch_katsayi.csv", index=False)
print(D.round(4).to_string(index=False))

# ------------------------------------------------------------ E. Luh tezinin 0 °C, %10-90, +1/3C/−1C (koşul 26) sözü: Z_ref ve R_1s son değerler
print("\n=== E. Koşul 26 (0 °C, %10-90, 1/3C şarj, 1C boşaltım) ve öbürleri: son CU'da Z_ref/Z0 ve R_1s/R0 (eğitim) ===")
rows = []
for rd in ("Z_ref", "R_1s"):
    t = tablo(M, K, rd=rd)
    t = t[t.tur != "WLTC"]
    son = t.groupby("hucre").agg(pid=("parameter_id", "first"), tur=("tur", "first"), xson=("x", "last"), zson=("z", "last"), R0=(rd, "first"), Rson=(rd, "last"))
    son["tanim"] = rd
    rows.append(son)
E = pd.concat(rows)
E["oran_son"] = np.exp(E.zson)
e26 = E[E.pid == 26]
print(e26.round(3).to_string())
print("son CU oranı en büyük 6 eğitim koşulu (Z_ref; kopya ortalaması):")
zz = E[E.tanim == "Z_ref"].groupby("pid").agg(xson=("xson", "mean"), oran=("oran_son", "mean"), R0=("R0", "mean"), Rson=("Rson", "mean"))
print(zz.sort_values("oran", ascending=False).head(6).round(3).to_string())
E.to_csv(OUT / "egitim_son_cu.csv")
print("bitiş:", time.strftime("%Y-%m-%d %H:%M:%S"))
