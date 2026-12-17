# Direnç modeli çalışması hakem hesapları (iç hakem incelemesi düzeltme listesi; SINIF d = sonradan). Dondurulmuş dosyalara dokunulmaz; ANA_B2 parametreleri okunur.
# 1 koşul ağırlıklı sonuçlar (eğitim × WLTC ortak bootstrap)  2 eşdeğerlik ölçütü bütün kestiricilere
# 3 "direnç değişmez" (R = R0) satırı, 734 nokta  4 eğitim içi ikiz (yalnız boşaltım akımı farklı çiftler; + yanlış ikiz denetimleri)
# 5 %30/%70 SOC ve R_10s, Rd_1s, Z_ref'te ikiz hatası; σb/σw (%10/20/30)
# Kullanım: python hakem.py <kit_cu_R.csv> <kit_kosul.csv> <cikti>
import os
import sys
import json
import datetime
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import pandas as pd
import ortak as O
from ek_sinama import boot_cek, mk

DIL = [(-1.0, 0.10, "<=%10"), (0.10, 0.20, "%10-20"), (0.20, 0.30, "%20-30"), (0.30, 9.0, ">%30"), (-1.0, 9.0, "hepsi")]
SW = {"<=%10": 2.88, "%10-20": 2.47, "%20-30": 2.76, ">%30": 3.71, "hepsi": 2.73}   # rapor §0.0'da önceden yazılan sınır


def pc(e):
    return (np.exp(e) - 1) * 100


def sw_rmse(s2):
    return float(np.sqrt(np.exp(2 * s2) - 2 * np.exp(s2 / 2) + 1) * 100)


def egriler(m):
    return {hc: (np.maximum.accumulate(d.x.values), d.z.values, int(d.parameter_id.iloc[0])) for hc, d in m.groupby("hucre")}


def ort_egri(E, hucreler, x):
    v = [np.interp(x, E[h][0], E[h][1]) for h in hucreler if x <= E[h][0].max()]
    return np.mean(v) if v else np.nan


def ikiz_kopya(m, kaynak, esle):
    """m: hedef hücreler; kaynak: ikizlerin alındığı tablo; esle: hedef pid -> ikiz pid listesi. Noktalar ilk CU hariç."""
    Em, Ek = egriler(m), egriler(kaynak)
    hk = {}
    for h, (_, _, p) in Ek.items():
        hk.setdefault(p, []).append(h)
    hm = {}
    for h, (_, _, p) in Em.items():
        hm.setdefault(p, []).append(h)
    P = O.uydurma_noktalari(m)
    P = P[P.parameter_id.isin(list(esle.keys()))].reset_index(drop=True)
    zi = np.full(len(P), np.nan); zk = np.full(len(P), np.nan); ra = np.full(len(P), np.nan); kk = np.zeros(len(P))
    for i, r in enumerate(P.itertuples()):
        cells = sum([hk.get(q, []) for q in esle[int(r.parameter_id)]], [])
        zi[i] = ort_egri(Ek, cells, r.x)
        others = [h for h in hm[int(r.parameter_id)] if h != r.hucre]
        v = [np.interp(r.x, Em[h][0], Em[h][1]) for h in others if r.x <= Em[h][0].max()]
        if v:
            zk[i] = np.mean(v); k = len(v) + 1; ra[i] = r.z - (sum(v) + r.z) / k; kk[i] = k
    P["z_IKIZ"] = zi; P["z_KOPYA"] = zk; P["sw_art"] = ra; P["sw_k"] = kk
    return P


def boot_kosul(P, kols, nb=2000, seed=0, grupkol="parameter_id"):
    """Hedef koşullar yeniden örneklenir. kols: {ad: yüzde hata dizisi}. Havuz RMSE, koşul ort. RMSE, koşul ağırlıklı sapma."""
    rng = np.random.default_rng(seed)
    pids = np.array(sorted(P[grupkol].unique()))
    idx = {q: np.where(P[grupkol].values == q)[0] for q in pids}
    res = []
    for _ in range(nb):
        sec = rng.choice(pids, len(pids), replace=True)
        o = {}
        for ad, e in kols.items():
            rr = [np.sqrt(np.mean(e[idx[q]] ** 2)) for q in sec]; ss = [np.mean(e[idx[q]]) for q in sec]
            jj = np.concatenate([idx[q] for q in sec])
            o[ad] = (np.sqrt(np.mean(e[jj] ** 2)), np.mean(rr), np.mean(ss), np.mean(e[jj]))
        res.append(o)
    return res


def main():
    cu, ks, out = sys.argv[1:4]
    t0 = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log = open(os.path.join(out, "hakem.log"), "w", encoding="utf-8")

    def p(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()

    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 60)
    p("hakem.py başladı:", t0, "| sınıf d (sonradan)")
    D = json.load(open(os.path.join(out, "dondurulmus_R_1s_soc50_ilk.json"), encoding="utf-8"))
    K = pd.read_csv(ks)
    P = pd.read_csv(os.path.join(out, "wltc_nokta_ek_kestirim.csv"))   # 734 WLTC noktası (ek_sinama.py)
    P["z_SIFIR"] = 0.0
    E = {m: pc(P.z.values - P[f"z_{m}"].values) for m in ("IKIZ", "ANA_B2", "TEK_EGRI_fED", "KOPYA", "SIFIR")}
    ortak = np.isfinite(E["IKIZ"]) & np.isfinite(E["KOPYA"])
    # -------- eğitim çekilişleri (dondur.py ile aynı tohumlar) -> ANA ve TEK yeniden uydurulur
    mt = O.yukle(cu, ks, egitim=True); assert mt.parameter_id.max() <= 64
    Pt = O.uydurma_noktalari(mt)
    pids_t = np.array(sorted(Pt.parameter_id.unique()))
    with ProcessPoolExecutor(max_workers=14) as ex:
        res = list(ex.map(boot_cek, [(i, Pt, pids_t, D["modeller"]["ANA_B2"], D["modeller"]["TEK_EGRI_fED"]) for i in range(500)]))
    mw = O.yukle(cu, ks, egitim=False); assert mw.parameter_id.min() >= 65
    Pw = O.uydurma_noktalari(mw)
    assert np.allclose(Pw.z.values, P.z.values) and (Pw.hucre.values == P.hucre.values).all()
    ZA = np.array([O.tahmin_df(mk(D["modeller"]["ANA_B2"]), r[1], Pw) for r in res])
    ZT = np.array([O.tahmin_df(mk(D["modeller"]["TEK_EGRI_fED"]), r[2], Pw) for r in res])
    EA = pc(P.z.values[None, :] - ZA); ET = pc(P.z.values[None, :] - ZT)
    p("eğitim çekilişi: 500 (ANA ve TEK yeniden uyduruldu); WLTC koşulları her çekilişte 4 kez -> 2000")

    # ================= 1 + 2: koşul ağırlıklı sonuçlar ve eşdeğerlik (ortak alt küme 645 nokta; SIFIR ayrıca 734'te)
    ADL = ["IKIZ", "ANA_B2", "TEK_EGRI_fED", "KOPYA", "SIFIR"]
    rng = np.random.default_rng(53)
    rows, frows, erows = [], [], []
    for lo, hi, dl in DIL:
        msk = ortak & (P.x.values > lo) & (P.x.values <= hi)
        ii = np.where(msk)[0]
        pid = P.parameter_id.values[ii]; up = np.array(sorted(np.unique(pid)))
        idx = {q: np.where(pid == q)[0] for q in up}
        swa = P.sigmaw_artik.values[ii]; swk = P.sigmaw_k.values[ii]

        def stats(e):
            rr = np.array([np.sqrt(np.mean(e[idx[q]] ** 2)) for q in up]); ss = np.array([np.mean(e[idx[q]]) for q in up])
            return dict(havuz=np.sqrt(np.mean(e ** 2)), kosul_ort=rr.mean(), sapma_kosul=ss.mean(), sapma_havuz=np.mean(e))
        S0 = {ad: stats(E[ad][ii]) for ad in ADL}
        js = swk >= 2
        sw0 = sw_rmse(np.sum(swa[js] ** 2) / np.sum((swk[js] - 1) / swk[js]))
        swc0 = np.mean([sw_rmse(np.sum(swa[idx[q]][swk[idx[q]] >= 2] ** 2) / np.sum((swk[idx[q]][swk[idx[q]] >= 2] - 1) / swk[idx[q]][swk[idx[q]] >= 2]))
                        for q in up if (swk[idx[q]] >= 2).any()])
        B = {ad: {k: [] for k in ("havuz", "kosul_ort", "sapma_kosul", "sapma_havuz")} for ad in ADL}
        Bsw = []; Bswc = []
        for b in range(2000):
            r_ = b % 500
            sec = rng.choice(up, len(up), replace=True)
            jj = np.concatenate([idx[q] for q in sec])
            for ad in ADL:
                e = EA[r_, ii] if ad == "ANA_B2" else (ET[r_, ii] if ad == "TEK_EGRI_fED" else E[ad][ii])
                B[ad]["havuz"].append(np.sqrt(np.mean(e[jj] ** 2)))
                B[ad]["kosul_ort"].append(np.mean([np.sqrt(np.mean(e[idx[q]] ** 2)) for q in sec]))
                B[ad]["sapma_kosul"].append(np.mean([np.mean(e[idx[q]]) for q in sec]))
                B[ad]["sapma_havuz"].append(np.mean(e[jj]))
            j2 = jj[swk[jj] >= 2]
            Bsw.append(sw_rmse(np.sum(swa[j2] ** 2) / np.sum((swk[j2] - 1) / swk[j2])))
        B = {ad: {k: np.array(v) for k, v in d_.items()} for ad, d_ in B.items()}
        Bsw = np.array(Bsw)
        for ad in ADL:
            row = dict(dilim=dl, kestirici=ad, n_nokta=len(ii), n_kosul=len(up))
            for k in ("havuz", "kosul_ort", "sapma_kosul", "sapma_havuz"):
                row[k] = S0[ad][k]; row[f"{k}_GA"] = np.percentile(B[ad][k], [2.5, 97.5]).round(2).tolist()
            rows.append(row)
        for a, b_ in (("IKIZ", "ANA_B2"), ("IKIZ", "KOPYA"), ("IKIZ", "TEK_EGRI_fED"), ("ANA_B2", "TEK_EGRI_fED"), ("ANA_B2", "KOPYA")):
            for k in ("havuz", "kosul_ort"):
                d_ = B[a][k] - B[b_][k]
                frows.append(dict(dilim=dl, fark=f"{a} - {b_}", olcu=k, deger=S0[a][k] - S0[b_][k], GA=np.percentile(d_, [2.5, 97.5]).round(2).tolist(),
                                  P_negatif=float(np.mean(d_ < 0))))
        # eşdeğerlik: önceden yazılan ölçüt (havuz) + koşul ağırlıklı karşılığı
        s = SW[dl]
        for ad in ("IKIZ", "ANA_B2", "TEK_EGRI_fED", "SIFIR"):
            for tur, kk_, kr in (("havuz (önceden yazılan)", "sapma_havuz", "havuz"), ("koşul ağırlıklı (ek)", "sapma_kosul", "kosul_ort")):
                g1 = np.percentile(B[ad][kk_], [2.5, 97.5]); g2 = np.percentile(B[ad][kr] - B["KOPYA"][kr], [2.5, 97.5])
                if kr == "havuz":
                    g3 = np.percentile(B[ad][kr] - Bsw, [2.5, 97.5]); v3 = S0[ad][kr] - sw0
                else:
                    g3 = [np.nan, np.nan]; v3 = S0[ad][kr] - swc0
                o1 = -s <= g1[0] and g1[1] <= s; o2 = -s <= g2[0] and g2[1] <= s
                o3 = (-s <= g3[0] and g3[1] <= s) if kr == "havuz" else None
                erows.append(dict(dilim=dl, kestirici=ad, tur=tur, sinir=s, n_nokta=len(ii), sapma=S0[ad][kk_], sapma_GA=g1.round(2).tolist(),
                                  eksi_kopya=S0[ad][kr] - S0["KOPYA"][kr], eksi_kopya_GA=g2.round(2).tolist(), eksi_sigmaw=v3,
                                  eksi_sigmaw_GA=np.round(g3, 2).tolist(), ol1=o1, ol2=o2, ol3=o3,
                                  esdeger=bool(o1 and o2 and (o3 if o3 is not None else True))))
    R1 = pd.DataFrame(rows); R1f = pd.DataFrame(frows); R2 = pd.DataFrame(erows)
    R1.to_csv(os.path.join(out, "hakem_kosul_agirlikli.csv"), index=False)
    R1f.to_csv(os.path.join(out, "hakem_kosul_agirlikli_fark.csv"), index=False)
    R2.to_csv(os.path.join(out, "hakem_esdegerlik.csv"), index=False)
    p("\n== 1. Koşul ağırlıklı (ortak alt küme; aralık: eğitim 500 × WLTC koşulları, 2000) ==")
    p(R1.round(2).to_string(index=False))
    p("\n== 1. Farklar ==")
    p(R1f.round(2).to_string(index=False))
    p("\n== 2. Eşdeğerlik (±σw) bütün kestiricilere ==")
    p(R2.round(2).to_string(index=False))
    # koşul başına (ortak alt küme)
    kr = []
    for pid_, d in P[ortak].groupby("parameter_id"):
        ii = d.index.values
        row = dict(parameter_id=int(pid_), chg=d.chg.iloc[0], T=d["T"].iloc[0], n=len(ii))
        for ad in ADL:
            row[f"rmse_{ad}"] = float(np.sqrt(np.mean(E[ad][ii] ** 2))); row[f"sapma_{ad}"] = float(np.mean(E[ad][ii]))
        kr.append(row)
    KR = pd.DataFrame(kr); KR.to_csv(os.path.join(out, "hakem_kosul_tablosu.csv"), index=False)
    for g, sel in (("yavaş şarj (8)", KR.chg < 1), ("hızlı şarj (4)", KR.chg > 1)):
        p(f"koşul ortalaması RMSE, {g}: ikiz {KR[sel].rmse_IKIZ.mean():.2f}, ANA {KR[sel].rmse_ANA_B2.mean():.2f}, TEK {KR[sel].rmse_TEK_EGRI_fED.mean():.2f}, kopya {KR[sel].rmse_KOPYA.mean():.2f}")
    p("ikiz koşul RMSE'si ANA'dan küçük:", int((KR.rmse_IKIZ < KR.rmse_ANA_B2).sum()), "/", len(KR), "; |koşul sapması| > 2,73:",
      KR[np.abs(KR.sapma_IKIZ) > 2.73].parameter_id.tolist(), "; negatif:", int((KR.sapma_IKIZ < 0).sum()))

    # ================= 3. direnç değişmez, 734 nokta
    rows = []
    for lo, hi, dl in DIL:
        m_ = (P.x.values > lo) & (P.x.values <= hi)
        row = dict(dilim=dl, n_nokta=int(m_.sum()), ort_R_R0=float(np.mean(np.exp(P.z.values[m_]))))
        for ad in ("SIFIR", "TEK_EGRI_fED", "ANA_B2", "KOPYA", "IKIZ"):
            e = E[ad][m_]; e = e[np.isfinite(e)]
            row[ad] = float(np.sqrt(np.mean(e ** 2))); row[f"n_{ad}"] = len(e)
        rows.append(row)
    R3 = pd.DataFrame(rows); R3.to_csv(os.path.join(out, "hakem_sifir_kestirici.csv"), index=False)
    p("\n== 3. 'Direnç değişmez' (R = R0), 734 nokta ==")
    p(R3.round(2).to_string(index=False))

    # ================= 4. eğitim içi ikiz
    Kc = K[K.tur == "cevrim"]

    def bul(T, smin, smax, chg, dch):
        c = Kc[(Kc["T"] == T) & (Kc.soc_min == smin) & (Kc.soc_max == smax) & np.isclose(Kc.chg, chg) & np.isclose(Kc.dch, dch)]
        return [int(v) for v in c.parameter_id]
    ciftler = {"bosaltim (1/3C<->1C bosaltim, 1/3C sarj)": {}, "komsu sicaklik (0<->10, 25<->40)": {}, "sarj (1/3C<->1C sarj, 1C bosaltim)": {}}
    for r in Kc.itertuples():
        pid_ = int(r.parameter_id)
        if np.isclose(r.chg, 0.33):
            o = bul(r.T, r.soc_min, r.soc_max, 0.33, 1.0 if np.isclose(r.dch, 0.33) else 0.33)
            if o:
                ciftler["bosaltim (1/3C<->1C bosaltim, 1/3C sarj)"][pid_] = o
        Tn = {0: 10, 10: 0, 25: 40, 40: 25}[int(r.T)]
        o = bul(Tn, r.soc_min, r.soc_max, r.chg, r.dch)
        if o:
            ciftler["komsu sicaklik (0<->10, 25<->40)"][pid_] = o
        if np.isclose(r.dch, 1.0) and (np.isclose(r.chg, 0.33) or np.isclose(r.chg, 1.0)):
            o = bul(r.T, r.soc_min, r.soc_max, 1.0 if np.isclose(r.chg, 0.33) else 0.33, 1.0)
            if o:
                ciftler["sarj (1/3C<->1C sarj, 1C bosaltim)"][pid_] = o
    rows = []
    for ad, es in ciftler.items():
        Q = ikiz_kopya(mt, mt, es)
        Q["eI"] = pc(Q.z - Q.z_IKIZ); Q["eK"] = pc(Q.z - Q.z_KOPYA)
        Q = Q[np.isfinite(Q.eI) & np.isfinite(Q.eK)].reset_index(drop=True)
        for lo, hi, dl in DIL:
            q = Q[(Q.x > lo) & (Q.x <= hi)].reset_index(drop=True)
            if len(q) == 0:
                continue
            bs = boot_kosul(q, {"I": q.eI.values, "K": q.eK.values}, nb=1000, seed=61)
            g = lambda f: np.percentile([f(o) for o in bs], [2.5, 97.5]).round(2).tolist()
            kk_ = q.groupby("parameter_id").apply(lambda t: pd.Series(dict(ri=np.sqrt((t.eI ** 2).mean()), rk=np.sqrt((t.eK ** 2).mean()), s=t.eI.mean())),
                                                  include_groups=False)
            rows.append(dict(cift=ad, dilim=dl, n_hedef=q.parameter_id.nunique(), n_nokta=len(q),
                             ikiz_rmse=np.sqrt((q.eI ** 2).mean()), kopya_rmse=np.sqrt((q.eK ** 2).mean()),
                             sapma=q.eI.mean(), sapma_GA=g(lambda o: o["I"][3]), ikiz_eksi_kopya_GA=g(lambda o: o["I"][0] - o["K"][0]),
                             kosul_ort_ikiz=kk_.ri.mean(), kosul_ort_kopya=kk_.rk.mean(), sapma_kosul=kk_.s.mean(),
                             sapma_kosul_GA=g(lambda o: o["I"][2]), kosul_ort_fark_GA=g(lambda o: o["I"][1] - o["K"][1])))
    R4 = pd.DataFrame(rows); R4.to_csv(os.path.join(out, "hakem_egitim_ikiz.csv"), index=False)
    p("\n== 4. Eğitim içi ikiz (yalnız koşul 1-64; ek_sinama.py kuralı; aralık: hedef koşullar, 1000) ==")
    p(R4.round(2).to_string(index=False))

    # ================= 5. öbür SOC'ler ve direnç tanımları: ikiz hatası; σb/σw
    esle = {}
    for r in K[K.parameter_id >= 65].itertuples():
        c = K[(K.tur == "cevrim") & (K["T"] == r.T) & (K.soc_min == r.soc_min) & (K.soc_max == r.soc_max) & np.isclose(K.chg, r.chg)]
        dd = (c.dch - r.dch).abs(); esle[int(r.parameter_id)] = [int(v) for v in c[dd == dd.min()].parameter_id]
    rows, srows = [], []
    for rd, soc in (("R_1s", 50), ("R_1s", 30), ("R_1s", 70), ("R_10s", 50), ("Rd_1s", 50), ("Z_ref", 50)):
        a = O.yukle(cu, ks, rd=rd, soc=soc, egitim=True); w = O.yukle(cu, ks, rd=rd, soc=soc, egitim=False)
        Q = ikiz_kopya(w, a, esle)
        Q["eI"] = pc(Q.z - Q.z_IKIZ); Q["eK"] = pc(Q.z - Q.z_KOPYA)
        Q = Q[np.isfinite(Q.eI) & np.isfinite(Q.eK)].reset_index(drop=True)
        for lo, hi, dl in DIL:
            q = Q[(Q.x > lo) & (Q.x <= hi)].reset_index(drop=True)
            bs = boot_kosul(q, {"I": q.eI.values, "K": q.eK.values}, nb=1000, seed=67)
            g = lambda f: np.percentile([f(o) for o in bs], [2.5, 97.5]).round(2).tolist()
            js = q.sw_k.values >= 2
            rows.append(dict(olcu=rd, soc=soc, dilim=dl, n_nokta=len(q), n_kosul=q.parameter_id.nunique(), ikiz_rmse=np.sqrt((q.eI ** 2).mean()),
                             kopya_rmse=np.sqrt((q.eK ** 2).mean()), sigmaw=sw_rmse(np.sum(q.sw_art.values[js] ** 2) / np.sum((q.sw_k.values[js] - 1) / q.sw_k.values[js])),
                             sapma=q.eI.mean(), sapma_GA=g(lambda o: o["I"][3]), ikiz_eksi_kopya_GA=g(lambda o: o["I"][0] - o["K"][0])))
        # σb/σw, eğitim çevrim koşulları (48), eşit-x düzeyleri
        L = O.seviyeler(a[a.tur == "cevrim"])
        rg = np.random.default_rng(71)
        for q in (0.10, 0.20, 0.30):
            l = L[np.isclose(L.q, q)]
            g_ = l.groupby("parameter_id").z.agg(["mean", "var", "size"])
            g_ = g_[g_["size"] >= 2]

            def oran(gg):
                sw2 = float(((gg["size"] - 1) * gg["var"]).sum() / (gg["size"] - 1).sum())
                nbar = len(gg) / (1 / gg["size"]).sum()
                sb2 = max(float(gg["mean"].var(ddof=1)) - sw2 / nbar, 0.0)
                return np.sqrt(sb2 / sw2), np.sqrt(sw2)
            o0, s0 = oran(g_)
            bs = [oran(g_.iloc[rg.integers(0, len(g_), len(g_))])[0] for _ in range(1000)]
            srows.append(dict(olcu=rd, soc=soc, q=q, n_kosul=len(g_), sigma_w_ln=s0, sb_sw=o0, GA=np.percentile(bs, [2.5, 97.5]).round(2).tolist()))
    R5 = pd.DataFrame(rows); R5.to_csv(os.path.join(out, "hakem_ikiz_duyarlilik.csv"), index=False)
    R6 = pd.DataFrame(srows); R6.to_csv(os.path.join(out, "hakem_sigma_oran.csv"), index=False)
    p("\n== 5a. İkiz hatası, öbür SOC ve direnç tanımları (WLTC; aralık: WLTC koşulları, 1000) ==")
    p(R5.round(2).to_string(index=False))
    p("\n== 5b. σb/σw, eğitim çevrim koşulları (σb² = koşul ortalamalarının varyansı − σw²/n̄; sıfırda kırpıldı) ==")
    p(R6.round(3).to_string(index=False))
    p("bitti:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
