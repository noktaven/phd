# Direnç modeli çalışması: dondurulmuş modellerin WLTC (koşul 65-76, 36 hücre) sınaması. Hiçbir parametre burada uydurulmaz.
# Kullanım: python wltc_sina.py <kit_cu_R.csv> <kit_kosul.csv> <cikti_klasoru> <dondurulmus_json>
import os
import sys
import json
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O

NB = 2000


def model_kur(rec):
    return O.Model(rec["model"], rec["aile"], f=rec["f"], g=rec["g"], k=rec["k"], opt=rec["opt"])


def kopya_nokta(m):
    """Her noktada aynı koşulun öbür kopyalarının (aynı x'te, düz enterpolasyon) ortalaması."""
    out = np.full(len(m), np.nan)
    egri = {hc: (np.maximum.accumulate(d.x.values), d.z.values) for hc, d in m.groupby("hucre")}
    for i, r in enumerate(m.itertuples()):
        v = []
        for hc2 in m[m.parameter_id == r.parameter_id].hucre.unique():
            if hc2 == r.hucre:
                continue
            xs, zs = egri[hc2]
            if r.x <= xs.max():
                v.append(np.interp(r.x, xs, zs))
        if v:
            out[i] = np.mean(v)
    return out


EK = None


def tahminler(m, D, L=False):
    """m: nokta ya da düzey tablosu. D: dondurulmuş sözlük. Sütun adı -> ln(R/R0) kestirimi."""
    T = {}
    for ad, rec in D["modeller"].items():
        T[ad] = O.tahmin_df(model_kur(rec), rec["theta"], m)
    if EK is not None:
        rec = EK["TEK_EGRI_cevrim"]
        T["TEK_EGRI_cevrim"] = O.tahmin_df(model_kur(rec), rec["theta"], m)
        if "q" in m.columns:
            T["DUZEY_ORT"] = np.array([EK["duzey_ort"][str(q)] for q in m.q.values])
            T["DUZEY_ORT_cevrim"] = np.array([EK["duzey_ort_cevrim"][str(q)] for q in m.q.values])
    a, b = D["us_yasasi"]["a"], D["us_yasasi"]["b"]
    T["US_YASASI"] = np.log(1 + a * np.maximum(m.x.values, 0) ** b)
    C0 = m.C0.values
    C = C0 * (1 - m.x.values)
    T["LUH_FORMUL"] = np.log((0.05 + 0.1 * (1 - C / 3)) / (0.05 + 0.1 * (1 - C0 / 3)))
    return T


def ozet(df, tah, grup, adlar):
    """grup sütunuyla RMSE (%) + yanlılık (%) + n; koşullar yeniden örneklenerek %95 GA."""
    rng = np.random.default_rng(11)
    pids = np.array(sorted(df.parameter_id.unique()))
    rows = []
    for gv, d in df.groupby(grup):
        idx = d.index.values
        row = {grup: gv, "n_nokta": len(d), "n_kosul": d.parameter_id.nunique()}
        sq = {}
        for ad in adlar:
            e = df.loc[idx, "z"].values - tah[ad][idx]
            row[ad] = O.rmse_pct(e)
            row[f"{ad}_yan"] = O.yanlilik_pct(e) if np.isfinite(e).any() else np.nan
            pe = (np.exp(e) - 1) * 100
            ok = np.isfinite(pe)
            s = pd.DataFrame({"p": d.parameter_id.values[ok], "s": pe[ok] ** 2}).groupby("p").s.agg(["sum", "size"])
            sq[ad] = s.reindex(pids).fillna(0.0)
        # bootstrap
        bs = {ad: [] for ad in adlar}
        dif = {ad: [] for ad in adlar}
        for _ in range(NB):
            sec = rng.choice(pids, len(pids), replace=True)
            vals = {}
            for ad in adlar:
                ss = sq[ad].loc[sec]
                n = ss["size"].sum()
                vals[ad] = np.sqrt(ss["sum"].sum() / n) if n > 0 else np.nan
                bs[ad].append(vals[ad])
            for ad in adlar:
                dif[ad].append(vals["TEK_EGRI_fED"] - vals[ad])
        for ad in adlar:
            row[f"{ad}_GA"] = "%.2f–%.2f" % tuple(np.nanpercentile(bs[ad], [2.5, 97.5]))
            if ad not in ("TEK_EGRI_fED",):
                dd = np.array(dif[ad])
                row[f"{ad}_kazanc_GA"] = "%.2f–%.2f" % tuple(np.nanpercentile(dd, [2.5, 97.5]))
                row[f"{ad}_P_iyi"] = float(np.nanmean(dd > 0))
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    global EK
    cu, ks, out, js = sys.argv[1:5]
    D = json.load(open(js, encoding="utf-8"))
    if len(sys.argv) > 5:
        EK = json.load(open(sys.argv[5], encoding="utf-8"))
    et = D["etiket"]
    print("dondurma zamanı:", D["zaman"], "| sınama zamanı:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    m = O.yukle(cu, ks, rd=D["rd"], soc=D["soc"], egitim=False, r0=D["r0"])
    assert m.parameter_id.min() >= 65
    print("WLTC hücre:", m.hucre.nunique(), "koşul:", m.parameter_id.nunique())
    m["kopya"] = kopya_nokta(m)
    P = O.uydurma_noktalari(m)
    T = tahminler(P, D)
    T["KOPYA"] = P.kopya.values
    adlar = list(T.keys())
    P["dilim"] = [O.dilim_ad(x) for x in P.x.values]
    # düzeyler
    L = O.seviyeler(m).reset_index(drop=True)
    TL = tahminler(L, D)
    s = L.groupby("parameter_id").z.transform("sum"); n = L.groupby(["parameter_id", "q"]).z.transform("size")
    s = L.groupby(["parameter_id", "q"]).z.transform("sum")
    TL["KOPYA"] = np.where(n >= 2, (s - L.z) / (n - 1).clip(lower=1), np.nan)
    # çıktılar
    PH = P[["hucre", "parameter_id", "T", "soc_min", "soc_max", "chg", "dch", "age_profile", "cu", "gun", "efc", "x", "z", "dilim"]].copy()
    for ad in adlar:
        PH[f"z_{ad}"] = T[ad]
    PH.to_csv(os.path.join(out, f"wltc_hucre_kestirim_{et}.csv"), index=False)
    LH = L[["hucre", "parameter_id", "T", "soc_min", "soc_max", "chg", "dch", "q", "z"]].copy()
    for ad in adlar:
        LH[f"z_{ad}"] = TL[ad]
    LH.to_csv(os.path.join(out, f"wltc_duzey_kestirim_{et}.csv"), index=False)
    A = ozet(P, T, "dilim", adlar)
    A["dilim"] = pd.Categorical(A.dilim, [d[2] for d in O.DILIM], ordered=True)
    A = A.sort_values("dilim")
    Bq = ozet(L, TL, "q", list(TL.keys()))
    # ortak alt küme: kopya tabanının tanımlı olduğu satırlar (aynı koşulda en az 2 kopya o düzeye ulaşmış; önceki işlerin protokolü)
    okL = np.isfinite(TL["KOPYA"])
    Bq2 = ozet(L[okL], TL, "q", list(TL.keys()))
    Bq2.to_csv(os.path.join(out, f"wltc_duzey_hata_ortak_{et}.csv"), index=False)
    okP = np.isfinite(T["KOPYA"])
    A2 = ozet(P[okP], T, "dilim", adlar)
    A2["dilim"] = pd.Categorical(A2.dilim, [d[2] for d in O.DILIM], ordered=True)
    A2 = A2.sort_values("dilim")
    A2.to_csv(os.path.join(out, f"wltc_dilim_hata_ortak_{et}.csv"), index=False)
    # hepsi (tek satır)
    P["hepsi"] = "hepsi"
    Ah = ozet(P, T, "hepsi", adlar)
    A.to_csv(os.path.join(out, f"wltc_dilim_hata_{et}.csv"), index=False)
    Bq.to_csv(os.path.join(out, f"wltc_duzey_hata_{et}.csv"), index=False)
    Ah.to_csv(os.path.join(out, f"wltc_tum_hata_{et}.csv"), index=False)
    # koşul başına
    kr = []
    for pid, d in P.groupby("parameter_id"):
        idx = d.index.values
        r = d.iloc[0]
        row = dict(parameter_id=int(pid), T=r["T"], soc=f"{int(r.soc_min)}-{int(r.soc_max)}", chg=r.chg, dch=round(r.dch, 3),
                   profil=int(r.age_profile), n_nokta=len(d), x_max=float(d.x.max()))
        for ad in adlar:
            e = d.z.values - T[ad][idx]
            row[ad] = O.rmse_pct(e)
            row[f"{ad}_yan"] = O.yanlilik_pct(e) if np.isfinite(e).any() else np.nan
            hi = d.x.values > 0.20
            row[f"{ad}_x>20"] = O.rmse_pct(e[hi]) if hi.any() else np.nan
        kr.append(row)
    KR = pd.DataFrame(kr)
    KR.to_csv(os.path.join(out, f"wltc_kosul_hata_{et}.csv"), index=False)
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 80)
    ana = ["ANA_B2", "B2_dch", "B3_uc", "D2f_iki_yol", "TEK_EGRI_fED", "US_YASASI", "LUH_FORMUL", "KOPYA"]
    if EK is not None:
        ana = ana + ["TEK_EGRI_cevrim"]
    anal = ana + (["DUZEY_ORT", "DUZEY_ORT_cevrim"] if EK is not None else [])
    print("\n== x dilimleri (noktalar; RMSE, R'nin %'si) ==")
    print(A[["dilim", "n_nokta", "n_kosul"] + ana].round(2).to_string(index=False))
    print(A[["dilim"] + [f"{a}_GA" for a in ana]].to_string(index=False))
    print(A[["dilim"] + [f"{a}_yan" for a in ana]].round(2).to_string(index=False))
    print(A[["dilim"] + [f"{a}_kazanc_GA" for a in ana if a != "TEK_EGRI_fED"] + ["ANA_B2_P_iyi"]].to_string(index=False))
    print("\n== hepsi ==")
    print(Ah[["n_nokta"] + ana].round(2).to_string(index=False))
    print(Ah[[f"{a}_GA" for a in ana]].to_string(index=False))
    print("\n== eşit-x düzeyleri (raporlama; RMSE, R'nin %'si) ==")
    print(Bq[["q", "n_nokta", "n_kosul"] + anal].round(2).to_string(index=False))
    print(Bq[["q"] + [f"{a}_GA" for a in anal]].to_string(index=False))
    print(Bq[["q"] + [f"{a}_yan" for a in anal]].round(2).to_string(index=False))
    print(Bq[["q", "ANA_B2_kazanc_GA", "ANA_B2_P_iyi", "D2f_iki_yol_kazanc_GA", "D2f_iki_yol_P_iyi"]].to_string(index=False))
    print("\n== ORTAK ALT KÜME (kopya tabanı tanımlı satırlar) — düzeyler ==")
    print(Bq2[["q", "n_nokta", "n_kosul"] + anal].round(2).to_string(index=False))
    print(Bq2[["q"] + [f"{a}_GA" for a in anal]].to_string(index=False))
    print(Bq2[["q", "ANA_B2_kazanc_GA", "ANA_B2_P_iyi", "D2f_iki_yol_kazanc_GA", "D2f_iki_yol_P_iyi"]].to_string(index=False))
    print("\n== ORTAK ALT KÜME — x dilimleri ==")
    print(A2[["dilim", "n_nokta", "n_kosul"] + ana].round(2).to_string(index=False))
    print("\n== koşul başına (tüm noktalar; ve x>%20) ==")
    print(KR[["parameter_id", "T", "soc", "chg", "dch", "profil", "n_nokta", "x_max"] + ana].round(2).to_string(index=False))
    print(KR[["parameter_id"] + [f"{a}_x>20" for a in ana]].round(2).to_string(index=False))
    print(KR[["parameter_id"] + [f"{a}_yan" for a in ["ANA_B2", "D2f_iki_yol", "TEK_EGRI_fED", "LUH_FORMUL"]]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
