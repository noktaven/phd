# Plan denetimi ortak yardımcılar. Girdi tablosu: VA2-direnc\veri\kit_cu_R.csv + kit_kosul.csv (salt okunur).
import numpy as np
import pandas as pd

QS = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30)


def yukle(cu_path, kosul_path):
    M = pd.read_csv(cu_path)
    K = pd.read_csv(kosul_path)
    return M, K


def tablo(M, K, rd="R_1s", soc=50, r0="ilk"):
    """Hücre × CU tablosu. x = 1 - C/C0 (C0 = ilk CU). z = ln(R/R0).
    r0: 'ilk' (ilk CU), 'erken_reg' (x<=0.04 noktalarında ln R = c0 + c1 x kesişimi),
        'ilk2_yavas' (ilk iki CU ortalaması, yalnız 2. CU'da x<0.01 ise; değilse ilk),
        'mutlak' (R0 = eğitim hücrelerinin ilk CU geometrik ortalaması; hücreye göre normalleştirme yok)."""
    m = M[M.soc == soc].dropna(subset=[rd, "cap_Ah"]).sort_values(["hucre", "cu"]).merge(K, on="parameter_id").copy()
    g = m.groupby("hucre")
    m["x"] = 1 - m.cap_Ah / g.cap_Ah.transform("first")
    lnR = np.log(m[rd].values)
    m["lnR"] = lnR
    if r0 == "ilk":
        lnR0 = g.lnR.transform("first")
    elif r0 == "erken_reg":
        out = {}
        for hc, d in m.groupby("hucre"):
            e = d[d.x <= 0.04]
            if len(e) >= 2 and e.x.max() - e.x.min() > 0.005:
                A = np.column_stack([np.ones(len(e)), e.x.values])
                out[hc] = np.linalg.lstsq(A, e.lnR.values, rcond=None)[0][0]
            else:
                out[hc] = d.lnR.iloc[0]
        lnR0 = m.hucre.map(out)
    elif r0 == "ilk2_yavas":
        out = {}
        for hc, d in m.groupby("hucre"):
            if len(d) >= 2 and d.x.iloc[1] < 0.01:
                out[hc] = d.lnR.iloc[:2].mean()
            else:
                out[hc] = d.lnR.iloc[0]
        lnR0 = m.hucre.map(out)
    elif r0 == "mutlak":
        tr0 = m[m.tur != "WLTC"].groupby("hucre").lnR.first()
        lnR0 = pd.Series(tr0.mean(), index=m.index)
    else:
        raise ValueError(r0)
    m["z"] = m.lnR - lnR0
    return m


def seviyeler(m, qs=QS, yontem="dogrusal", f_egri=None, pencere=0.0125):
    """yontem: 'dogrusal' düz enterpolasyon (x için koşan en büyük);
    'kati' düz, tek adımda dx > 0.05 olanlar dışarıda;
    'rehberli' iki CU arasında f_egri şekliyle (f_egri yalnız eğitim noktalarından);
    'en_yakin' enterpolasyon yok: |x - q| <= pencere olan en yakın CU'nun z'si."""
    out = []
    for hc, d in m.groupby("hucre"):
        xs = np.maximum.accumulate(d.x.values)
        zs = d.z.values
        r = d.iloc[0]
        base = dict(hucre=hc, pid=r.parameter_id, tur=r.tur, T=r["T"], soc_min=r.soc_min, soc_max=r.soc_max,
                    chg=r.chg, dch=r.dch, age_profile=r.age_profile)
        for q in qs:
            if yontem == "en_yakin":
                dd = np.abs(d.x.values - q)
                j = int(np.argmin(dd))
                if dd[j] <= pencere:
                    out.append(dict(base, q=q, z=zs[j], dx=0.0, x_obs=d.x.values[j]))
                continue
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            dx = xs[j] - xs[j - 1]
            if yontem == "kati" and dx > 0.05:
                continue
            w = (q - xs[j - 1]) / dx
            if yontem == "rehberli" and f_egri is not None:
                df = f_egri(xs[j]) - f_egri(xs[j - 1])
                if df > 1e-3:
                    w = (f_egri(q) - f_egri(xs[j - 1])) / df
            out.append(dict(base, q=q, z=zs[j - 1] + w * (zs[j] - zs[j - 1]), dx=dx, x_obs=q))
    return pd.DataFrame(out)


def rmse_pct(err):
    err = np.asarray(err, float)
    err = err[~np.isnan(err)]
    return float(np.sqrt(np.mean((np.exp(err) - 1) ** 2)) * 100) if len(err) else np.nan


def tasarim(d, ad, Ts=(0.0, 10.0, 25.0, 40.0)):
    """Dilim (q) modelleri için tasarım matrisi. T kategorik ya da sürekli (tau = (T-25)/15)."""
    n = len(d)
    one = np.ones(n)
    Tv = d["T"].values
    Td = [(Tv == t).astype(float) for t in Ts[1:]]
    tau = (Tv - 25.0) / 15.0
    c = d.chg.values
    smn = d.soc_min.values / 10.0
    smx = (d.soc_max.values - 90.0) / 10.0
    dch = d.dch.values
    if ad == "S0":
        cols = [one]
    elif ad == "T":
        cols = [one] + Td
    elif ad == "T+c":
        cols = [one] + Td + [c]
    elif ad == "Txc":
        cols = [one] + Td + [c] + [c * t for t in Td]
    elif ad == "Txc+w":
        cols = [one] + Td + [c] + [c * t for t in Td] + [smn, smx]
    elif ad == "Txc+w+d":
        cols = [one] + Td + [c] + [c * t for t in Td] + [smn, smx, dch]
    elif ad == "pilot":  # pilot ve ön kontroldeki biçim
        cols = [one] + Td + [smn, smx, c, dch]
    elif ad == "pilot-d":  # pilot, boşaltım terimi yok
        cols = [one] + Td + [smn, smx, c]
    elif ad == "s:Txc+w":  # sürekli sıcaklık
        cols = [one, tau, c, tau * c, smn, smx]
    elif ad == "s:T2xc+w":
        cols = [one, tau, tau ** 2, c, tau * c, smn, smx]
    else:
        raise ValueError(ad)
    return np.column_stack(cols)
