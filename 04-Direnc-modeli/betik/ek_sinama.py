# Direnç modeli ek sınama (plan denetimi §0b isteği; SINIF d = sonradan). ANA_B2 DEĞİŞMEZ: dondurulmuş JSON okunur.
# İçerik: ana tablo CU noktalarından (x dilimleri) + yeni tabanlar (düzey ortalaması eğrisi, σw, ikiz koşul, Fischer ön işlemeli üs yasası),
# koşul başına yanlılık, işaret testi + Holm, eğitim × WLTC ortak bootstrap, koşul başına fark ve terim katkısı.
# Kullanım: python ek_sinama.py <kit_cu_R.csv> <kit_kosul.csv> <cikti> <dondurulmus_json> <ek_taban_json> <boot_parametre_ANA_B2.csv>
import os
import sys
import json
import datetime
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
from scipy.stats import binomtest
import ortak as O

SINIF = {"ANA_B2": "a ana", "B3_uc": "b önceden ikincil", "D2f_iki_yol": "b önceden ikincil", "B2_dch": "b önceden ikincil (dch ikizi)",
         "TEK_EGRI_fED": "taban (önceden)", "US_YASASI": "taban (önceden)", "LUH_FORMUL": "taban (önceden)", "KOPYA": "taban (önceden)",
         "TEK_EGRI_cevrim": "taban (sonradan, 23:23)", "DUZEY_ORT": "taban (sonradan)", "DUZEY_ORT_egri": "taban (d sonradan)",
         "IKIZ": "taban (d sonradan)", "SIGMA_W": "taban (d sonradan; mükemmel modelin beklenen hatası)",
         "US_YASASI_FISCHER": "taban (d sonradan; Fischer ön işlemesi)"}
QF = np.round(np.arange(0.025, 0.4501, 0.025), 3)


def mk(rec):
    return O.Model(rec["model"], rec["aile"], f=rec["f"], g=rec["g"], k=rec["k"], opt=rec["opt"])


def duzeyler(m, qs):
    out = []
    for hc, d in m.groupby("hucre"):
        xs = np.maximum.accumulate(d.x.values); zs = d.z.values
        for q in qs:
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            w = (q - xs[j - 1]) / (xs[j] - xs[j - 1])
            out.append(dict(hucre=hc, parameter_id=d.parameter_id.iloc[0], q=q, z=zs[j - 1] + w * (zs[j] - zs[j - 1])))
    return pd.DataFrame(out)


def egri_ort(m, hucreler, x):
    """Verilen hücrelerin z(x) eğrilerinin (düz enterpolasyon) ortalaması; x'e ulaşmayan hücre katılmaz."""
    v = []
    for hc in hucreler:
        d = m[m.hucre == hc]
        xs = np.maximum.accumulate(d.x.values)
        if x <= xs.max():
            v.append(np.interp(x, xs, d.z.values))
    return (np.mean(v), len(v)) if v else (np.nan, 0)


def fischer_isle(m):
    """Fischer 2025 s. 5: direnç küresel en küçüğüne inene kadarki CU'lar atılır; x ve R o noktaya göre yeniden normalleştirilir."""
    out = []
    for hc, d in m.groupby("hucre"):
        R = np.exp(d.z.values)
        j = int(np.argmin(R))
        dd = d.iloc[j:].copy()
        Cm = d.cap_Ah.values[j]
        dd["xF"] = 1 - dd.cap_Ah.values / Cm
        dd["zF"] = d.z.values[j:] - d.z.values[j]
        dd["zmin"] = d.z.values[j]
        dd["capa"] = np.arange(len(dd)) == 0
        out.append(dd)
    return pd.concat(out)


def us_uydur(x, y):
    best = None
    for b in np.arange(0.5, 3.0001, 0.005):
        xb = np.maximum(x, 0) ** b
        a = (xb * y).sum() / (xb ** 2).sum()
        sse = ((y - a * xb) ** 2).sum()
        if best is None or sse < best[0]:
            best = (sse, a, b)
    return float(best[1]), float(best[2])


def pct(e):
    return (np.exp(e) - 1) * 100


def rm(e):
    return O.rmse_pct(e)


def sw_rmse(s2):
    """ε ~ N(0, σ²) için sqrt(E[(e^ε - 1)²]) · 100."""
    return float(np.sqrt(np.exp(2 * s2) - 2 * np.exp(s2 / 2) + 1) * 100)


def boot_cek(args):
    i, P, pids, ana_rec, tek_rec = args
    rng = np.random.default_rng(1000 + i)          # dondur.py ile aynı çekiliş
    sec = rng.choice(pids, len(pids), replace=True)
    Pb = pd.concat([P[P.parameter_id == p] for p in sec], ignore_index=True)
    tha, _ = O.uydur(mk(ana_rec), Pb)
    tht, _ = O.uydur(mk(tek_rec), Pb)
    return i, tha.tolist(), tht.tolist()


def main():
    cu, ks, out, js, jek, jboot = sys.argv[1:7]
    t0 = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    D = json.load(open(js, encoding="utf-8")); EK = json.load(open(jek, encoding="utf-8"))
    log = open(os.path.join(out, "ek_sinama.log"), "w", encoding="utf-8")

    def p(*a):
        s = " ".join(str(x) for x in a)
        print(s); log.write(s + "\n"); log.flush()

    p("ek_sinama başladı:", t0, "| dondurma:", D["zaman"])
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 60)
    mt = O.yukle(cu, ks, egitim=True); assert mt.parameter_id.max() <= 64
    mw = O.yukle(cu, ks, egitim=False); assert mw.parameter_id.min() >= 65
    Pt = O.uydurma_noktalari(mt)
    P = O.uydurma_noktalari(mw)
    P["dilim"] = [O.dilim_ad(x) for x in P.x.values]
    # ---------------- tahminler (noktalar)
    T = {}
    for ad in ("ANA_B2", "B3_uc", "D2f_iki_yol", "TEK_EGRI_fED"):
        T[ad] = O.tahmin_df(mk(D["modeller"][ad]), D["modeller"][ad]["theta"], P)
    T["TEK_EGRI_cevrim"] = O.tahmin_df(mk(EK["TEK_EGRI_cevrim"]), EK["TEK_EGRI_cevrim"]["theta"], P)
    a, b = D["us_yasasi"]["a"], D["us_yasasi"]["b"]
    T["US_YASASI"] = np.log(1 + a * np.maximum(P.x.values, 0) ** b)
    C = P.C0.values * (1 - P.x.values)
    T["LUH_FORMUL"] = np.log((0.05 + 0.1 * (1 - C / 3)) / (0.05 + 0.1 * (1 - P.C0.values / 3)))
    # düzey ortalaması eğrisi (eğitim; ince ızgara)
    Lt = duzeyler(mt, QF)
    gq = Lt.groupby("q").z.agg(["mean", "size"])
    gq = gq[gq["size"] >= 10]
    xq = np.r_[0.0, gq.index.values]; zq = np.r_[0.0, gq["mean"].values]
    T["DUZEY_ORT_egri"] = np.where(P.x.values <= xq.max(), np.interp(P.x.values, xq, zq), np.nan)
    p("düzey ortalaması eğrisi ızgarası (q, ort z, hücre):", [(float(q), round(float(z), 4), int(n)) for q, z, n in zip(gq.index, gq["mean"], gq["size"])])
    # kopya ve σw
    kop = np.full(len(P), np.nan); kk = np.zeros(len(P)); rr = np.full(len(P), np.nan)
    egri = {hc: (np.maximum.accumulate(d.x.values), d.z.values) for hc, d in mw.groupby("hucre")}
    for i, r in enumerate(P.itertuples()):
        cells = mw[mw.parameter_id == r.parameter_id].hucre.unique()
        vals = []
        for hc in cells:
            xs, zs = egri[hc]
            if hc == r.hucre:
                continue
            if r.x <= xs.max():
                vals.append(np.interp(r.x, xs, zs))
        if vals:
            kop[i] = np.mean(vals)
            k = len(vals) + 1
            mu = (sum(vals) + r.z) / k
            rr[i] = r.z - mu; kk[i] = k
    T["KOPYA"] = kop
    # ikiz koşul
    K = pd.read_csv(ks)
    ikiz_pid = {}
    for r in K[K.parameter_id >= 65].itertuples():
        c = K[(K.tur == "cevrim") & (K["T"] == r.T) & (K.soc_min == r.soc_min) & (K.soc_max == r.soc_max) & np.isclose(K.chg, r.chg)]
        c = c[(c.dch - r.dch).abs() == (c.dch - r.dch).abs().min()]
        ikiz_pid[int(r.parameter_id)] = [int(v) for v in c.parameter_id]
    p("ikiz koşullar (WLTC -> eğitim çevrim):", ikiz_pid)
    ik = np.full(len(P), np.nan)
    for i, r in enumerate(P.itertuples()):
        cells = mt[mt.parameter_id.isin(ikiz_pid[int(r.parameter_id)])].hucre.unique()
        ik[i] = egri_ort(mt, cells, r.x)[0]
    T["IKIZ"] = ik
    # Fischer ön işlemesi
    Ft = fischer_isle(mt)
    Ftp = Ft[~Ft.capa]
    aF, bF = us_uydur(Ftp.xF.values, np.exp(Ftp.zF.values) - 1)
    p(f"Fischer ön işlemeli üs yasası (eğitim): a={aF:.4f}, b={bF:.4f}; eğitim nokta {len(Ftp)}; atılan CU (en küçüğe kadar) {len(mt) - len(Ft)}")
    Fw = fischer_isle(mw)
    key = Fw.set_index(["hucre", "cu"])
    fz = np.full(len(P), np.nan)
    for i, r in enumerate(P.itertuples()):
        if (r.hucre, r.cu) in key.index:
            q = key.loc[(r.hucre, r.cu)]
            if not bool(q.capa):
                fz[i] = q.zmin + np.log(1 + aF * max(q.xF, 0) ** bF)
            else:
                fz[i] = q.zmin          # çapa noktası: tanım gereği hatasız
    T["US_YASASI_FISCHER"] = fz
    p("Fischer: WLTC'de çapa öncesi atılan nokta:", int(np.isnan(fz).sum()), "/", len(P), "; çapa noktası (hatasız, tablodan çıkarıldı):",
      int(sum(1 for r in P.itertuples() if (r.hucre, r.cu) in key.index and bool(key.loc[(r.hucre, r.cu)].capa))))
    capa = np.array([(r.hucre, r.cu) in key.index and bool(key.loc[(r.hucre, r.cu)].capa) for r in P.itertuples()])
    T["US_YASASI_FISCHER"] = np.where(capa, np.nan, fz)
    with open(os.path.join(out, "fischer_taban.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(zaman=t0, a=aF, b=bF, kaynak="Fischer 2025 s. 5 ön işlemesi; eğitim hücreleri (1-64)", sinif="d sonradan"), fh, ensure_ascii=False, indent=1)
    ADL = ["ANA_B2", "B3_uc", "D2f_iki_yol", "TEK_EGRI_fED", "DUZEY_ORT_egri", "TEK_EGRI_cevrim", "US_YASASI", "US_YASASI_FISCHER", "LUH_FORMUL", "IKIZ", "KOPYA"]
    PH = P[["hucre", "parameter_id", "T", "soc_min", "soc_max", "chg", "dch", "age_profile", "cu", "gun", "efc", "x", "z", "dilim"]].copy()
    for ad in ADL:
        PH[f"z_{ad}"] = T[ad]
    PH["sigmaw_artik"] = rr; PH["sigmaw_k"] = kk
    PH.to_csv(os.path.join(out, "wltc_nokta_ek_kestirim.csv"), index=False)

    # ---------------- ANA TABLO: x dilimleri (CU noktaları)
    rows = []
    for lo, hi, dl in O.DILIM + [(-1, 9, "hepsi")]:
        i = (P.x.values > lo) & (P.x.values <= hi)
        row = dict(dilim=dl, n_nokta=int(i.sum()), n_kosul=int(P[i].parameter_id.nunique()))
        for ad in ADL:
            e = P.z.values[i] - T[ad][i]
            ok = np.isfinite(e)
            row[ad] = rm(e); row[f"{ad}_n"] = int(ok.sum())
        j = i & (kk >= 2)
        s2 = np.sum(rr[j] ** 2) / np.sum((kk[j] - 1) / kk[j])
        row["SIGMA_W"] = sw_rmse(s2); row["SIGMA_W_ln"] = float(np.sqrt(s2))
        # Fischer alt kümesinde ANA ve TEK (adil karşılaştırma)
        jf = i & np.isfinite(T["US_YASASI_FISCHER"])
        row["ANA_B2_FischerAltKume"] = rm(P.z.values[jf] - T["ANA_B2"][jf]); row["TEK_EGRI_fED_FischerAltKume"] = rm(P.z.values[jf] - T["TEK_EGRI_fED"][jf])
        rows.append(row)
    A = pd.DataFrame(rows)
    A.to_csv(os.path.join(out, "ana_tablo_wltc_dilim.csv"), index=False)
    p("\n== ANA TABLO (CU noktaları, x dilimleri; RMSE, R'nin %'si) ==")
    p(A[["dilim", "n_nokta", "n_kosul"] + ADL + ["SIGMA_W"]].round(2).to_string(index=False))
    p(A[["dilim", "US_YASASI_FISCHER_n", "US_YASASI_FISCHER", "ANA_B2_FischerAltKume", "TEK_EGRI_fED_FischerAltKume", "DUZEY_ORT_egri_n", "IKIZ_n", "KOPYA_n"]].round(2).to_string(index=False))
    p("sınıflar:", json.dumps({k: SINIF.get(k, "") for k in ADL + ["SIGMA_W"]}, ensure_ascii=False))

    # ---------------- İKİNCİL: eşit-x düzeyleri (ortak alt küme)
    Lw = duzeyler(mw, O.QS)
    Lw = Lw.merge(mw.groupby("hucre").first()[["T", "soc_min", "soc_max", "chg", "dch", "u", "chg_", "dch_", "h100", "d0", "cal", "C0"]].reset_index(), on="hucre")
    Lw["x"] = Lw.q
    TL = {ad: O.tahmin_df(mk(D["modeller"][ad]), D["modeller"][ad]["theta"], Lw) for ad in ("ANA_B2", "B3_uc", "D2f_iki_yol", "TEK_EGRI_fED")}
    TL["TEK_EGRI_cevrim"] = O.tahmin_df(mk(EK["TEK_EGRI_cevrim"]), EK["TEK_EGRI_cevrim"]["theta"], Lw)
    TL["DUZEY_ORT"] = np.array([EK["duzey_ort"][str(q)] for q in Lw.q])
    TL["US_YASASI"] = np.log(1 + a * Lw.q.values ** b)
    TL["LUH_FORMUL"] = np.log((0.05 + 0.1 * (1 - Lw.C0 * (1 - Lw.q) / 3)) / (0.05 + 0.1 * (1 - Lw.C0 / 3))).values
    g = Lw.groupby(["parameter_id", "q"]).z
    n = g.transform("size"); s = g.transform("sum")
    TL["KOPYA"] = np.where(n >= 2, (s - Lw.z) / (n - 1).clip(lower=1), np.nan)
    Lt0 = duzeyler(mt, O.QS)
    TL["IKIZ"] = np.array([Lt0[(Lt0.parameter_id.isin(ikiz_pid[int(r.parameter_id)])) & (np.isclose(Lt0.q, r.q))].z.mean() for r in Lw.itertuples()])
    ok = np.isfinite(TL["KOPYA"])
    rows = []
    ADL2 = ["ANA_B2", "B3_uc", "D2f_iki_yol", "TEK_EGRI_fED", "DUZEY_ORT", "TEK_EGRI_cevrim", "US_YASASI", "LUH_FORMUL", "IKIZ", "KOPYA"]
    for q in O.QS:
        i = ok & np.isclose(Lw.q.values, q)
        row = dict(q=q, n_hucre=int(i.sum()), n_kosul=int(Lw[i].parameter_id.nunique()))
        for ad in ADL2:
            row[ad] = rm(Lw.z.values[i] - TL[ad][i])
        v = Lw[i].groupby("parameter_id").z.agg(["var", "size"])
        s2 = float(((v["size"] - 1) * v["var"]).sum() / (v["size"] - 1).sum())
        row["SIGMA_W"] = sw_rmse(s2); row["SIGMA_W_ln"] = float(np.sqrt(s2))
        rows.append(row)
    B = pd.DataFrame(rows)
    B.to_csv(os.path.join(out, "ikincil_tablo_wltc_duzey.csv"), index=False)
    p("\n== İKİNCİL TABLO (eşit-x düzeyleri, ortak alt küme) ==")
    p(B.round(2).to_string(index=False))

    # ---------------- koşul başına yanlılık + işaret testi + Holm
    def holm(ps):
        ps = np.asarray(ps, float); o = np.argsort(ps); m_ = len(ps); adj = np.empty(m_); cur = 0
        for r_, k in enumerate(o):
            cur = max(cur, min(1.0, (m_ - r_) * ps[k])); adj[k] = cur
        return adj
    yrows, srows = [], []
    for kar in ("TEK_EGRI_fED", "DUZEY_ORT_egri", "TEK_EGRI_cevrim", "IKIZ"):
        pv = []; tmp = []
        for lo, hi, dl in O.DILIM:
            i = (P.x.values > lo) & (P.x.values <= hi)
            win = 0; nn = 0
            for pid, d in P[i].groupby("parameter_id"):
                idx = d.index.values
                ea = P.z.values[idx] - T["ANA_B2"][idx]; eb = P.z.values[idx] - T[kar][idx]
                okk = np.isfinite(ea) & np.isfinite(eb)
                if not okk.any():
                    continue
                ra, rb = rm(ea[okk]), rm(eb[okk])
                if kar == "TEK_EGRI_fED":
                    yrows.append(dict(dilim=dl, parameter_id=int(pid), n_nokta=int(okk.sum()), ANA_yan=O.yanlilik_pct(ea[okk]), TEK_yan=O.yanlilik_pct(eb[okk]),
                                      ANA_rmse=ra, TEK_rmse=rb, fark_TEK_eksi_ANA=rb - ra))
                nn += 1; win += int(ra < rb)
            pt = binomtest(win, nn, 0.5).pvalue if nn else np.nan
            pv.append(pt); tmp.append(dict(karsi=kar, dilim=dl, n_kosul=nn, ANA_iyi=win, p_isaret=pt))
        adj = holm(pv)
        for t_, a_ in zip(tmp, adj):
            t_["p_Holm"] = a_; srows.append(t_)
        # düzeyler
        pv = []; tmp = []
        for q in O.QS:
            i = ok & np.isclose(Lw.q.values, q)
            if kar not in TL:
                continue
            win = 0; nn = 0
            for pid, d in Lw[i].groupby("parameter_id"):
                idx = d.index.values
                ra = rm(Lw.z.values[idx] - TL["ANA_B2"][idx]); rb = rm(Lw.z.values[idx] - TL[kar][idx])
                if np.isfinite(ra) and np.isfinite(rb):
                    nn += 1; win += int(ra < rb)
            pt = binomtest(win, nn, 0.5).pvalue if nn else np.nan
            pv.append(pt); tmp.append(dict(karsi=kar, dilim=f"q={q:.2f}", n_kosul=nn, ANA_iyi=win, p_isaret=pt))
        if tmp:
            adj = holm(pv)
            for t_, a_ in zip(tmp, adj):
                t_["p_Holm"] = a_; srows.append(t_)
    Y = pd.DataFrame(yrows); S = pd.DataFrame(srows)
    Y.to_csv(os.path.join(out, "wltc_kosul_yanlilik_dilim.csv"), index=False)
    S.to_csv(os.path.join(out, "wltc_isaret_testi.csv"), index=False)
    p("\n== İşaret testi (ANA_B2'nin koşul RMSE'si karşıdakinden küçük olan koşul sayısı; Holm: 4 dilim ya da 6 düzey içinde) ==")
    p(S.round(3).to_string(index=False))
    p("\n== Koşul başına yanlılık (x dilimi; %) ==")
    p(Y.pivot_table(index="parameter_id", columns="dilim", values=["ANA_yan", "TEK_yan"]).round(2).to_string())

    # ---------------- ortak bootstrap: eğitim koşulları (500 çekiliş, dondur.py ile aynı) × WLTC koşulları (4 her çekilişte)
    pids = np.array(sorted(Pt.parameter_id.unique()))
    with ProcessPoolExecutor(max_workers=14) as ex:
        res = list(ex.map(boot_cek, [(i, Pt, pids, D["modeller"]["ANA_B2"], D["modeller"]["TEK_EGRI_fED"]) for i in range(500)]))
    Bb = pd.read_csv(jboot)
    fark_max = max(float(np.max(np.abs(np.array(th[:7]) - Bb.iloc[i][["f_0", "f_1", "f_2", "beta_u", "beta_chg_", "beta_h100", "beta_d0"]].values)))
                   for i, th, _ in res)
    p("\nbootstrap yeniden üretimi: kayıtlı çekilişlerle en büyük parametre farkı =", fark_max)
    wp = np.array(sorted(P.parameter_id.unique()))
    gruplar = {dl: ((P.x.values > lo) & (P.x.values <= hi)) for lo, hi, dl in O.DILIM}
    gruplar["%20-30 ve >%30"] = P.x.values > 0.20
    gruplar["hepsi"] = np.ones(len(P), bool)
    rng = np.random.default_rng(23)
    kayit = {gname: {"ANA": [], "TEK": [], "fark": [], "oran": []} for gname in gruplar}
    pidv = P.parameter_id.values
    for i, tha, tht in res:
        za = O.tahmin_df(mk(D["modeller"]["ANA_B2"]), tha, P); zt = O.tahmin_df(mk(D["modeller"]["TEK_EGRI_fED"]), tht, P)
        sa = pct(P.z.values - za) ** 2; st = pct(P.z.values - zt) ** 2
        for _ in range(4):
            sec = rng.choice(wp, len(wp), replace=True)
            idx = np.concatenate([np.where(pidv == q)[0] for q in sec])
            for gname, msk in gruplar.items():
                ii = idx[msk[idx]]
                if len(ii) == 0:
                    continue
                ra, rt = np.sqrt(sa[ii].mean()), np.sqrt(st[ii].mean())
                kayit[gname]["ANA"].append(ra); kayit[gname]["TEK"].append(rt); kayit[gname]["fark"].append(rt - ra); kayit[gname]["oran"].append((rt - ra) / rt)
    brow = []
    for gname, msk in gruplar.items():
        ea = P.z.values[msk] - T["ANA_B2"][msk]; et = P.z.values[msk] - T["TEK_EGRI_fED"][msk]
        k_ = {kk_: np.array(v) for kk_, v in kayit[gname].items()}
        brow.append(dict(dilim=gname, ANA=rm(ea), TEK=rm(et), fark=rm(et) - rm(ea), oran_azalma=(rm(et) - rm(ea)) / rm(et),
                         ANA_GA=np.percentile(k_["ANA"], [2.5, 97.5]).round(2).tolist(), TEK_GA=np.percentile(k_["TEK"], [2.5, 97.5]).round(2).tolist(),
                         fark_GA=np.percentile(k_["fark"], [2.5, 97.5]).round(2).tolist(), oran_GA=np.percentile(k_["oran"], [2.5, 97.5]).round(3).tolist(),
                         P_ANA_iyi=float(np.mean(k_["fark"] > 0)), n_tekrar=len(k_["fark"])))
    BB = pd.DataFrame(brow)
    BB.to_csv(os.path.join(out, "wltc_ortak_bootstrap.csv"), index=False)
    p("\n== Ortak bootstrap (eğitim koşulları 500 × WLTC koşulları 4 = 2000): ANA_B2 ve TEK_EGRI_fED, CU noktaları ==")
    p(BB.round(3).to_string(index=False))
    # düzeylerde de
    brow = []
    rng = np.random.default_rng(29)
    for q in O.QS:
        i = ok & np.isclose(Lw.q.values, q)
        idq = np.where(i)[0]
        dif = []; orn = []
        for _, tha, tht in res:
            za = O.tahmin_df(mk(D["modeller"]["ANA_B2"]), tha, Lw.iloc[idq]); zt = O.tahmin_df(mk(D["modeller"]["TEK_EGRI_fED"]), tht, Lw.iloc[idq])
            sa = pct(Lw.z.values[idq] - za) ** 2; st = pct(Lw.z.values[idq] - zt) ** 2
            pq = Lw.parameter_id.values[idq]; up = np.unique(pq)
            for _ in range(4):
                sec = rng.choice(up, len(up), replace=True)
                ii = np.concatenate([np.where(pq == v)[0] for v in sec])
                ra, rt = np.sqrt(sa[ii].mean()), np.sqrt(st[ii].mean())
                dif.append(rt - ra); orn.append((rt - ra) / rt)
        ra0 = rm(Lw.z.values[idq] - TL["ANA_B2"][idq]); rt0 = rm(Lw.z.values[idq] - TL["TEK_EGRI_fED"][idq])
        brow.append(dict(q=q, ANA=ra0, TEK=rt0, fark=rt0 - ra0, oran_azalma=(rt0 - ra0) / rt0, fark_GA=np.percentile(dif, [2.5, 97.5]).round(2).tolist(),
                         oran_GA=np.percentile(orn, [2.5, 97.5]).round(3).tolist(), P_ANA_iyi=float(np.mean(np.array(dif) > 0))))
    BQ = pd.DataFrame(brow); BQ.to_csv(os.path.join(out, "wltc_ortak_bootstrap_duzey.csv"), index=False)
    p("\n== Ortak bootstrap, eşit-x düzeyleri (ortak alt küme) ==")
    p(BQ.round(3).to_string(index=False))

    # ---------------- koşul başına fark ve terim katkısı
    A_ = D["modeller"]["ANA_B2"]; y = A_["yorum"]
    rng = np.random.default_rng(31)
    krow = []
    for pid, d in P.groupby("parameter_id"):
        idx = d.index.values; r = d.iloc[0]
        row = dict(parameter_id=int(pid), T=r["T"], profil=int(r.age_profile), chg=r.chg, soc=f"{int(r.soc_min)}-{int(r.soc_max)}", n_nokta=len(d))
        for tag, msk in (("hepsi", np.ones(len(d), bool)), ("x>20", d.x.values > 0.20)):
            ii = idx[msk]
            if len(ii) == 0:
                continue
            ea = P.z.values[ii] - T["ANA_B2"][ii]; et = P.z.values[ii] - T["TEK_EGRI_fED"][ii]
            row[f"ANA_{tag}"] = rm(ea); row[f"TEK_{tag}"] = rm(et); row[f"fark_ANA_eksi_TEK_{tag}"] = rm(ea) - rm(et)
            # aralık: eğitim çekilişleri × kopya yeniden örneklemesi
            cells = d.hucre.values[msk]; uc = np.unique(cells)
            dd = []
            for _, tha, tht in res[:250]:
                za = O.tahmin_df(mk(A_), tha, P.loc[ii]); zt = O.tahmin_df(mk(D["modeller"]["TEK_EGRI_fED"]), tht, P.loc[ii])
                sa = pct(P.z.values[ii] - za) ** 2; st = pct(P.z.values[ii] - zt) ** 2
                for _ in range(4):
                    sec = rng.choice(uc, len(uc), replace=True)
                    jj = np.concatenate([np.where(cells == v)[0] for v in sec])
                    dd.append(np.sqrt(sa[jj].mean()) - np.sqrt(st[jj].mean()))
            row[f"fark_GA_{tag}"] = np.percentile(dd, [2.5, 97.5]).round(2).tolist()
        # terim çarpanları ve terim çıkarılınca hata (dondurulmuş parametrelerle, yeniden uydurma yok)
        u = r.u
        row["carpan_T"] = float(np.exp(y["beta_u"] * u)); row["carpan_chg"] = float(np.exp(y["beta_chg_"] * r.chg_)); row["carpan_SOC100"] = float(np.exp(y["beta_h100"] * r.h100))
        row["carpan_toplam"] = row["carpan_T"] * row["carpan_chg"] * row["carpan_SOC100"]
        fA = O.f_deger("fED", np.array(A_["theta"][:3]), d.x.values)
        g_all = y["beta_u"] * u + y["beta_chg_"] * r.chg_ + y["beta_h100"] * r.h100
        for ad, gg in (("tum", g_all), ("T_yok", g_all - y["beta_u"] * u), ("chg_yok", g_all - y["beta_chg_"] * r.chg_),
                       ("SOC100_yok", g_all - y["beta_h100"] * r.h100), ("hic_terim", 0.0)):
            row[f"rmse_{ad}"] = rm(d.z.values - fA * np.exp(gg))
        row["yan_ANA"] = O.yanlilik_pct(d.z.values - T["ANA_B2"][idx]); row["yan_TEK"] = O.yanlilik_pct(d.z.values - T["TEK_EGRI_fED"][idx])
        krow.append(row)
    KR = pd.DataFrame(krow)
    KR.to_csv(os.path.join(out, "wltc_kosul_fark_terim.csv"), index=False)
    p("\n== Koşul başına: ANA_B2 − tek eğri (RMSE farkı; negatif = ANA iyi) ve %95 aralık (eğitim çekilişi × kopya) ==")
    p(KR[["parameter_id", "T", "profil", "chg", "soc", "ANA_hepsi", "TEK_hepsi", "fark_ANA_eksi_TEK_hepsi", "fark_GA_hepsi", "fark_ANA_eksi_TEK_x>20", "fark_GA_x>20"]].round(2).to_string(index=False))
    p("\n== Terim katkısı (dondurulmuş parametreler; terim çıkarılınca koşul RMSE'si) ==")
    p(KR[["parameter_id", "carpan_T", "carpan_chg", "carpan_SOC100", "carpan_toplam", "rmse_tum", "rmse_T_yok", "rmse_chg_yok", "rmse_SOC100_yok", "rmse_hic_terim", "TEK_hepsi", "yan_ANA", "yan_TEK"]].round(3).to_string(index=False))
    p("bitti:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
