# Plan denetimi — YALNIZ EĞİTİM HÜCRELERİ (koşul 1-64). WLTC satırları okunduktan hemen sonra atılır.
# Amaç: direnç modeli çalışmasına bağlayıcı önerileri WLTC'ye bakmadan kurmak (R0 gürültüsü, ilk düşüş, model biçimi LOCO/LOTO).
# Kullanım: python d1_egitim.py <kit_cu_R.csv> <kit_kosul.csv> <cikti klasörü>
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from d1_ortak import QS, rmse_pct, seviyeler, tablo, tasarim, yukle

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 40)
OUT = Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
print("başlangıç:", time.strftime("%Y-%m-%d %H:%M:%S"))
M, K = yukle(sys.argv[1], sys.argv[2])
M = M[M.parameter_id <= 64].copy()
K = K[K.parameter_id <= 64].copy()
assert M.parameter_id.max() <= 64
m = tablo(M, K)
print("eğitim hücresi:", m.hucre.nunique(), "nokta:", len(m))

# ---------------------------------------------------------------- 1. R0 gürültüsü ve ilk düşüş
print("\n=== 1. R0 gürültüsü (yavaş takvim hücreleri: 0-10 °C, %10-50 SOC; koşul 1,2,5,6) ===")
yv = m[m.parameter_id.isin([1, 2, 5, 6])]
fd = yv.groupby("hucre").lnR.apply(lambda s: s.diff().dropna())
print("ardışık CU farkı ln R: SD =", round(float(fd.std()), 4), " (tek ölçüm gürültüsü ≈ SD/√2 =", round(float(fd.std() / np.sqrt(2)), 4), ")")
print("bu hücrelerde ulaşılan en büyük x:", round(float(yv.x.max()), 3))
c0 = m.groupby("hucre").agg(lnR0=("lnR", "first"), pid=("parameter_id", "first"))
print("ilk CU ln R0: hücreler arası SD =", round(float(c0.lnR0.std()), 4), "; koşul içi (kopya) SD =", round(float(np.sqrt(((c0.lnR0 - c0.groupby("pid").lnR0.transform("mean")) ** 2).sum() / (len(c0) - c0.pid.nunique()))), 4))
# ilk düşüş
cu1 = m[m.cu == m.groupby("hucre").cu.transform("min")].index
m2 = m.groupby("hucre").apply(lambda d: pd.Series(dict(tur=d.tur.iloc[0], pid=d.parameter_id.iloc[0],
                                                      zmin_erken=d.z[d.x <= 0.05].min() if (d.x <= 0.05).any() else np.nan,
                                                      z_cu2=d.z.iloc[1] if len(d) > 1 else np.nan,
                                                      x_cu2=d.x.iloc[1] if len(d) > 1 else np.nan)))
print("ikinci CU'da z < 0 olan hücre payı (tür):", m2.groupby("tur").z_cu2.apply(lambda s: round(float((s < 0).mean()), 2)).to_dict())
print("x<=0,05 bölgesinde en küçük z (ortanca, %10, %90; tür):")
print(m2.groupby("tur").zmin_erken.describe(percentiles=[.1, .5, .9]).round(4).to_string())
print("ikinci CU'daki x (ortanca; tür):", m2.groupby("tur").x_cu2.median().round(4).to_dict())

# R0 tanımlarının kopya saçılımına etkisi (q dilimlerinde σw, çevrim)
print("\n=== 2. R0 tanımına göre kopya saçılımı σw (ln), çevrim hücreleri, düz enterpolasyon ===")
satir = []
for r0 in ("ilk", "erken_reg", "ilk2_yavas", "mutlak"):
    mm = tablo(M, K, r0=r0)
    L = seviyeler(mm)
    for q in QS:
        e = L[(L.q == q) & (L.tur == "cevrim")]
        e = e[e.groupby("pid").z.transform("size") >= 2]
        sw = np.sqrt(((e.z - e.groupby("pid").z.transform("mean")) ** 2).sum() / (len(e) - e.pid.nunique()))
        cm = e.groupby("pid").z.mean()
        satir.append(dict(R0=r0, q=q, n_kosul=e.pid.nunique(), sigma_w=sw, kosul_ort_SD=cm.std(), oran=cm.std() / sw))
S = pd.DataFrame(satir)
print(S.pivot(index="q", columns="R0", values="sigma_w").round(4).to_string())
print("koşul ortalamalarının SD'si / σw:")
print(S.pivot(index="q", columns="R0", values="oran").round(2).to_string())
S.to_csv(OUT / "egitim_R0_sigma.csv", index=False)

# ---------------------------------------------------------------- 3. Dilim modelleri: LOCO ve LOTO (çevrim)
print("\n=== 3. Dilim modelleri (her q'da ayrı OLS), çevrim hücreleri, bir-koşul-dışarıda (LOCO) ===")
L = seviyeler(m)
L.to_csv(OUT / "egitim_seviye.csv", index=False)
ADLAR = ["S0", "T", "T+c", "Txc", "Txc+w", "Txc+w+d", "pilot", "pilot-d", "s:Txc+w", "s:T2xc+w"]
loco = []
for q in QS:
    cv = L[(L.q == q) & (L.tur == "cevrim")].copy()
    cv = cv[cv.groupby("pid").z.transform("size") >= 2]
    pids = cv.pid.unique()
    pred = {a: np.full(len(cv), np.nan) for a in ADLAR}
    for p in pids:
        te = (cv.pid == p).values
        tr = cv[~te]
        for a in ADLAR:
            X = tasarim(tr, a)
            if np.linalg.matrix_rank(X) < X.shape[1]:
                continue
            b = np.linalg.lstsq(X, tr.z.values, rcond=None)[0]
            pred[a][te] = tasarim(cv[te], a) @ b
    s = cv.groupby("pid").z.transform("sum"); n = cv.groupby("pid").z.transform("size")
    taban = ((s - cv.z) / (n - 1)).values
    row = dict(q=q, n_kosul=len(pids), n_hucre=len(cv), kopya_tabani=rmse_pct(cv.z.values - taban))
    # koşul düzeyinde SE: her koşulun MSE'si üzerinden
    for a in ADLAR:
        err = cv.z.values - pred[a]
        row[a] = rmse_pct(err)
        ce = pd.Series((np.exp(err) - 1) ** 2).groupby(cv.pid.values).mean()
        row[a + "_SE"] = float(ce.std() / np.sqrt(len(ce)) / (2 * np.sqrt(ce.mean())) * 100)
    loco.append(row)
LO = pd.DataFrame(loco)
LO.to_csv(OUT / "egitim_loco_dilim.csv", index=False)
print(LO[["q", "n_kosul", "kopya_tabani"] + ADLAR].round(2).to_string(index=False))
print("SE (yaklaşık, koşul düzeyi):")
print(LO[["q"] + [a + "_SE" for a in ADLAR]].round(2).to_string(index=False))

print("\n=== 4. Bir-sıcaklık-dışarıda (LOTO) ve bir-şarj-akımı-dışarıda (LOChO), sürekli T'li dilim modelleri ===")
lot = []
for q in QS:
    cv = L[(L.q == q) & (L.tur == "cevrim")].copy()
    for grup, anah in (("T", "T"), ("chg", "chg")):
        for v in sorted(cv[anah].unique()):
            te = np.isclose(cv[anah].values, v)
            tr = cv[~te]
            row = dict(q=q, dis=grup, deger=v, n_te=int(te.sum()))
            row["S0"] = rmse_pct(cv.z.values[te] - tr.z.mean())
            for a in ("s:Txc+w", "T+c" if grup == "chg" else "S0"):
                pass
            for a in ("s:Txc+w", "s:T2xc+w"):
                X = tasarim(tr, a)
                if np.linalg.matrix_rank(X) < X.shape[1]:
                    row[a] = np.nan; continue
                b = np.linalg.lstsq(X, tr.z.values, rcond=None)[0]
                row[a] = rmse_pct(cv.z.values[te] - tasarim(cv[te], a) @ b)
            if grup == "T":  # kategorik T dışarıda bırakılan düzeyi kestiremez; T'siz biçim
                tt = tr.copy()
                X = np.column_stack([np.ones(len(tt)), tt.chg, tt.soc_min / 10, (tt.soc_max - 90) / 10])
                b = np.linalg.lstsq(X, tt.z.values, rcond=None)[0]
                Xe = np.column_stack([np.ones(te.sum()), cv.chg[te], cv.soc_min[te] / 10, (cv.soc_max[te] - 90) / 10])
                row["c+w (T yok)"] = rmse_pct(cv.z.values[te] - Xe @ b)
            lot.append(row)
LT = pd.DataFrame(lot)
LT.to_csv(OUT / "egitim_loto_dilim.csv", index=False)
print(LT[LT.q.isin([0.10, 0.20, 0.25, 0.30])].round(2).to_string(index=False))

# ---------------------------------------------------------------- 5. Sürekli (noktasal) biçim: z = a x^b exp(Xβ)
print("\n=== 5. Sürekli biçim (CU noktaları; enterpolasyon yok), çevrim hücreleri; LOCO, x dilimlerinde hata ===")
cvp = m[(m.tur == "cevrim") & (m.cu > m.groupby("hucre").cu.transform("min"))].copy()
cvp = cvp[(cvp.x > 0) & (cvp.x <= 0.5)].copy()
cvp["pid"] = cvp.parameter_id
w_h = 1 / np.sqrt(cvp.groupby("hucre").x.transform("size").values)  # her hücreye eşit toplam ağırlık


def X_cov(d, ad):
    tau = (d["T"].values - 25) / 15; c = d.chg.values - 1.0
    smn = d.soc_min.values / 10; smx = (d.soc_max.values - 90) / 10
    sets = {"tek:us": [], "A:T": [tau], "A:T+c": [tau, c], "A:Txc": [tau, c, tau * c],
            "A:Txc+w": [tau, c, tau * c, smn, smx], "A:Txc+w+d": [tau, c, tau * c, smn, smx, d.dch.values - 0.5],
            "A:T2xc+w": [tau, tau ** 2, c, tau * c, smn, smx]}
    cols = sets[ad]
    return np.column_stack(cols) if cols else np.zeros((len(d), 0))


def fit_A(d, ad, w):
    X = X_cov(d, ad); k = X.shape[1]
    x = d.x.values; z = d.z.values

    def res(p):
        return w * (np.exp(p[0]) * x ** p[1] * np.exp(X @ p[2:]) - z)
    p0 = np.r_[np.log(4.0), 1.7, np.zeros(k)]
    r = least_squares(res, p0, method="trf", loss="linear", max_nfev=5000)
    return r.x


def pred_A(d, ad, p):
    return np.exp(p[0]) * d.x.values ** p[1] * np.exp(X_cov(d, ad) @ p[2:])


def fit_cubic(d, w):
    x = d.x.values
    X = np.column_stack([x, x ** 2, x ** 3]) * w[:, None]
    return np.linalg.lstsq(X, d.z.values * w, rcond=None)[0]


AD_A = ["tek:us", "A:T", "A:T+c", "A:Txc", "A:Txc+w", "A:Txc+w+d", "A:T2xc+w"]
# tam eğitim uydurması: parametreler
print("tam çevrim uydurması (parametreler: ln a, b, β...):")
PAR = {}
for ad in AD_A:
    p = fit_A(cvp, ad, w_h); PAR[ad] = p
    print(f"  {ad:12s}", np.round(p, 3))
bins = [0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.5]
pids = cvp.pid.unique()
predL = {ad: np.full(len(cvp), np.nan) for ad in AD_A + ["tek:kubik"]}
for p in pids:
    te = (cvp.pid == p).values
    tr = cvp[~te]; wt = w_h[~te]
    for ad in AD_A:
        pr = fit_A(tr, ad, wt)
        predL[ad][te] = pred_A(cvp[te], ad, pr)
    cb = fit_cubic(tr, wt)
    xe = cvp.x.values[te]
    predL["tek:kubik"][te] = cb[0] * xe + cb[1] * xe ** 2 + cb[2] * xe ** 3
cvp["xb"] = pd.cut(cvp.x, bins)
rows = []
for xb, idx in cvp.groupby("xb", observed=True).groups.items():
    ii = cvp.index.get_indexer(idx)
    row = dict(x_dilim=str(xb), n_nokta=len(ii), n_kosul=cvp.pid.iloc[ii].nunique())
    for ad in predL:
        row[ad] = rmse_pct(cvp.z.values[ii] - predL[ad][ii])
    rows.append(row)
PL = pd.DataFrame(rows)
PL.to_csv(OUT / "egitim_loco_surekli.csv", index=False)
print(PL.round(2).to_string(index=False))
# genel LOCO (x >= 0.15 noktaları) koşul düzeyinde bootstrap ile A:Txc+w ve tek:us farkı
rng = np.random.default_rng(1)
sel = cvp.x.values >= 0.15
print("\nx >= 0,15 noktalarında LOCO RMSE (%), koşul bootstrap %95 aralık:")
for ad in predL:
    e2 = pd.Series((np.exp(cvp.z.values[sel] - predL[ad][sel]) - 1) ** 2).groupby(cvp.pid.values[sel])
    cm = e2.mean(); cn = e2.size()
    bs = []
    for _ in range(2000):
        s = rng.choice(len(cm), len(cm), replace=True)
        bs.append(np.sqrt((cm.values[s] * cn.values[s]).sum() / cn.values[s].sum()) * 100)
    print(f"  {ad:12s} {np.sqrt((cm * cn).sum() / cn.sum()) * 100:6.2f}  [{np.percentile(bs, 2.5):.2f}, {np.percentile(bs, 97.5):.2f}]")

# Eşli koşul bootstrap: RMSE farkı (tek eğri − koşullu) x >= 0,15 ve x < 0,15 bölgelerinde
print("\nEşli koşul bootstrap (B=2000), LOCO RMSE farkı (puan, R'nin %'si); + = ikinci model daha iyi:")
EP = []
for bolge, sl in (("x<0,15", cvp.x.values < 0.15), ("x>=0,15", cvp.x.values >= 0.15), ("x>=0,25", cvp.x.values >= 0.25)):
    for a1, a2 in (("tek:us", "A:Txc"), ("tek:us", "A:Txc+w"), ("tek:kubik", "A:Txc"), ("tek:kubik", "A:Txc+w"),
                   ("A:T+c", "A:Txc"), ("A:Txc", "A:Txc+w")):
        s1 = pd.Series((np.exp(cvp.z.values[sl] - predL[a1][sl]) - 1) ** 2).groupby(cvp.pid.values[sl])
        s2 = pd.Series((np.exp(cvp.z.values[sl] - predL[a2][sl]) - 1) ** 2).groupby(cvp.pid.values[sl])
        m1, n1 = s1.mean(), s1.size(); m2 = s2.mean()
        bs = []
        for _ in range(2000):
            s = rng.choice(len(m1), len(m1), replace=True)
            w_ = n1.values[s]
            bs.append((np.sqrt((m1.values[s] * w_).sum() / w_.sum()) - np.sqrt((m2.values[s] * w_).sum() / w_.sum())) * 100)
        d0 = (np.sqrt((m1 * n1).sum() / n1.sum()) - np.sqrt((m2 * n1).sum() / n1.sum())) * 100
        EP.append(dict(bolge=bolge, model1=a1, model2=a2, n_kosul=len(m1), fark=d0, GA_alt=np.percentile(bs, 2.5),
                       GA_ust=np.percentile(bs, 97.5), P_model2_iyi=float(np.mean(np.array(bs) > 0))))
EP = pd.DataFrame(EP); EP.to_csv(OUT / "egitim_esli_bootstrap.csv", index=False)
print(EP.round(3).to_string(index=False))

# LOTO / LOChO sürekli biçim
print("\nSürekli biçim, bir-sıcaklık-dışarıda ve bir-şarj-akımı-dışarıda (x >= 0,15 noktaları, RMSE %):")
rows = []
for anah in ("T", "chg"):
    for v in sorted(cvp[anah].unique()):
        te = np.isclose(cvp[anah].values, v)
        tr = cvp[~te]; wt = w_h[~te]
        row = dict(dis=anah, deger=v)
        for ad in AD_A:
            pr = fit_A(tr, ad, wt)
            pe = pred_A(cvp[te], ad, pr)
            s2 = cvp.x.values[te] >= 0.15
            row[ad] = rmse_pct(cvp.z.values[te][s2] - pe[s2])
        rows.append(row)
LS = pd.DataFrame(rows)
LS.to_csv(OUT / "egitim_loto_surekli.csv", index=False)
print(LS.round(2).to_string(index=False))

# ---------------------------------------------------------------- 6. Takvim tarafı
print("\n=== 6. Takvim hücreleri: ulaşılan x ===")
tk = m[m.tur == "takvim"].groupby(["parameter_id"]).agg(T=("T", "first"), soc=("age_soc", "first"), xmax_min=("x", "max"))
print(tk.to_string())
print("bitiş:", time.strftime("%Y-%m-%d %H:%M:%S"))
