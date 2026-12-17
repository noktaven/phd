# G2 model seçimi: YALNIZ eğitim hücreleri (koşul 1-64). LOCO (64 kat) ve LOTO (4 kat) çapraz doğrulama.
# Kullanım: python secim.py <kit_cu_R.csv> <kit_kosul.csv> <cikti_klasoru> [rd] [soc]
import os
import sys
import json
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O


def cv(model, P, L, anahtar):
    """anahtar: 'parameter_id' (LOCO) ya da 'T' (LOTO). Dışarıda tahmin: noktalarda ve eşit-x düzeylerinde."""
    zt = np.full(len(P), np.nan)
    zl = np.full(len(L), np.nan)
    for v in sorted(P[anahtar].unique()):
        tr = P[P[anahtar] != v]
        th, _ = O.uydur(model, tr)
        i = (P[anahtar] == v).values
        zt[i] = O.tahmin_df(model, th, P[i])
        j = (L[anahtar] == v).values
        if j.any():
            zl[j] = O.tahmin_df(model, th, L[j])
    return zt, zl


def puanla(P, zt):
    e = P.z.values - zt
    out = {}
    for lo, hi, ad in O.DILIM:
        i = (P.x.values > lo) & (P.x.values <= hi)
        out[ad] = O.rmse_pct(e[i])
    out["puan"] = float(np.mean([out[a] for _, _, a in O.DILIM]))
    out["hepsi"] = O.rmse_pct(e)
    return out


def tek_model(args):
    model, P, L = args
    t0 = time.time()
    th, r = O.uydur(model, P)
    zin = O.tahmin_df(model, th, P)
    e_in = P.z.values - zin
    n = len(P)
    sse = float(np.sum(e_in ** 2))
    row = dict(model=model.ad, aile=model.aile, f=model.f, npar=model.npar, aciklama=model.aciklama,
               ic_rmse=O.rmse_pct(e_in), AIC=n * np.log(sse / n) + 2 * model.npar, BIC=n * np.log(sse / n) + np.log(n) * model.npar)
    zt, zl = cv(model, P, L, "parameter_id")
    for k, v in puanla(P, zt).items():
        row[f"LOCO_{k}"] = v
    el = L.z.values - zl
    for q in O.QS:
        i = (L.q.values == q) & (L.tur.values == "cevrim")
        row[f"LOCO_cev_q{int(q*100)}"] = O.rmse_pct(el[i])
    zt2, zl2 = cv(model, P, L, "T")
    for k, v in puanla(P, zt2).items():
        row[f"LOTO_{k}"] = v
    el2 = L.z.values - zl2
    for q in O.QS:
        i = (L.q.values == q) & (L.tur.values == "cevrim")
        row[f"LOTO_cev_q{int(q*100)}"] = O.rmse_pct(el2[i])
    row["sure_s"] = time.time() - t0
    return row, th.tolist(), model.yorum(th)


def sec(T, havuz):
    T = T[T.model.isin(havuz)]
    best = T.LOCO_puan.min()
    aday = T[T.LOCO_puan <= best + 0.10].sort_values(["npar", "LOTO_puan"])
    return aday.iloc[0].model


def main():
    cu, ks, out = sys.argv[1], sys.argv[2], sys.argv[3]
    rd = sys.argv[4] if len(sys.argv) > 4 else "R_1s"
    soc = int(sys.argv[5]) if len(sys.argv) > 5 else 50
    m = O.yukle(cu, ks, rd=rd, soc=soc, egitim=True)
    assert m.parameter_id.max() <= 64
    P = O.uydurma_noktalari(m)
    L = O.seviyeler(m)
    print(f"eğitim noktası {len(P)}, hücre {m.hucre.nunique()}, koşul {m.parameter_id.nunique()}; düzey satırı {len(L)}", flush=True)
    # 1. aşama: temel eğri
    A = [mm for mm in O.katalog() if mm.aile == "A"]
    with ProcessPoolExecutor(max_workers=12) as ex:
        resA = list(ex.map(tek_model, [(mm, P, L) for mm in A]))
    TA = pd.DataFrame([r[0] for r in resA])
    base_ad = sec(TA, TA.model.tolist())
    base = base_ad.split("_")[1]
    print("temel eğri seçimi:", base_ad, flush=True)
    # 2. aşama: koşul modelleri seçilen tabanla
    BCD = [mm for mm in O.katalog(base) if mm.aile != "A"]
    with ProcessPoolExecutor(max_workers=14) as ex:
        resB = list(ex.map(tek_model, [(mm, P, L) for mm in BCD]))
    res = resA + resB
    T = pd.DataFrame([r[0] for r in res])
    secilen = sec(T, [base_ad] + [mm.ad for mm in BCD])
    T["secilen"] = T.model == secilen
    T["temel"] = T.model == base_ad
    T.to_csv(os.path.join(out, f"model_karsilastirma_{rd}_soc{soc}.csv"), index=False)
    par = {r[0]["model"]: dict(theta=r[1], yorum=r[2]) for r in res}
    with open(os.path.join(out, f"model_parametre_tumu_{rd}_soc{soc}.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(temel=base_ad, secilen=secilen, parametreler=par), fh, ensure_ascii=False, indent=1)
    pd.set_option("display.width", 250)
    cols = ["model", "npar", "ic_rmse", "BIC", "LOCO_<=%10", "LOCO_%10-20", "LOCO_%20-30", "LOCO_>%30", "LOCO_puan", "LOTO_puan",
            "LOCO_cev_q20", "LOCO_cev_q25", "LOCO_cev_q30", "sure_s"]
    print(T[cols].round(3).to_string(index=False))
    print("SEÇİLEN:", secilen, "| temel:", base_ad)
    print(json.dumps(par[secilen]["yorum"], indent=1))


if __name__ == "__main__":
    main()
