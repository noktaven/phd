# G2: seçilen modeli ve ikizlerini YALNIZ eğitim hücrelerinde (koşul 1-64) uydurup dondurur.
# Parametre güven aralığı: eğitim koşulları yeniden örneklenerek (500 tekrar).
# Kullanım: python dondur.py <kit_cu_R.csv> <kit_kosul.csv> <cikti_klasoru> [rd] [soc] [r0] [takvimsiz] [etiket]
import os
import sys
import json
import hashlib
import datetime
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O

HERE = os.path.dirname(os.path.abspath(__file__))


def modeller():
    """Dondurulan modeller. Ana model secim.py'nin önceden yazılmış kurala göre seçtiği B2_lin (temel eğri fED)."""
    K = {m.ad: m for m in O.katalog("fED")}
    ana = K["B2_lin"]
    dch = O.Model("B2_lin+dch", "B", "fED", g=O.KOS + ["dch_"], aciklama="B2 + dch (kural 3 ikizi)")
    return {"ANA_B2": ana, "B2_dch": dch, "B3_uc": K["B3_lin+uc"], "D2f_iki_yol": K["D2f_pay+h"], "TEK_EGRI_fED": K["A_fED"]}


def us_yasasi(P):
    """Fischer tipi: R/R0 - 1 = a·x^b; y = exp(z)-1 üzerinde en küçük kareler (b ızgarası, a kapalı biçim)."""
    best = None
    y = np.exp(P.z.values) - 1
    for b in np.arange(0.5, 3.0001, 0.005):
        xb = P.x.values ** b
        a = (xb * y).sum() / (xb ** 2).sum()
        sse = ((y - a * xb) ** 2).sum()
        if best is None or sse < best[0]:
            best = (sse, a, b)
    return float(best[1]), float(best[2])


def boot_bir(args):
    model, P, pids, seed = args
    rng = np.random.default_rng(seed)
    sec = rng.choice(pids, len(pids), replace=True)
    parts = [P[P.parameter_id == p] for p in sec]
    Pb = pd.concat(parts, ignore_index=True)
    th, _ = O.uydur(model, Pb)
    return model.yorum(th)


def main():
    cu, ks, out = sys.argv[1], sys.argv[2], sys.argv[3]
    rd = sys.argv[4] if len(sys.argv) > 4 else "R_1s"
    soc = int(sys.argv[5]) if len(sys.argv) > 5 else 50
    r0 = sys.argv[6] if len(sys.argv) > 6 else "ilk"
    takvimsiz = (sys.argv[7] == "1") if len(sys.argv) > 7 else False
    etiket = sys.argv[8] if len(sys.argv) > 8 else f"{rd}_soc{soc}_{r0}" + ("_takvimsiz" if takvimsiz else "")
    nboot = 500 if etiket == "R_1s_soc50_ilk" else 0
    m = O.yukle(cu, ks, rd=rd, soc=soc, egitim=True, r0=r0)
    assert m.parameter_id.max() <= 64
    if takvimsiz:
        m = m[m.tur != "takvim"]
    P = O.uydurma_noktalari(m)
    sonuc = dict(etiket=etiket, rd=rd, soc=soc, r0=r0, takvimsiz=takvimsiz,
                 zaman=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                 egitim_nokta=len(P), egitim_hucre=int(m.hucre.nunique()), egitim_kosul=int(m.parameter_id.nunique()),
                 betik_sha256={f: hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest()
                               for f in ("ortak.py", "secim.py", "dondur.py")},
                 modeller={})
    for ad, mm in modeller().items():
        th, r = O.uydur(mm, P)
        e = P.z.values - O.tahmin_df(mm, th, P)
        rec = dict(model=mm.ad, aile=mm.aile, f=mm.f, g=mm.g, k=mm.k, opt=mm.opt, npar=mm.npar, theta=th.tolist(),
                   yorum=mm.yorum(th), ic_rmse_pct=O.rmse_pct(e))
        if nboot and ad in ("ANA_B2", "D2f_iki_yol", "B3_uc", "B2_dch"):
            pids = np.array(sorted(P.parameter_id.unique()))
            with ProcessPoolExecutor(max_workers=14) as ex:
                bs = list(ex.map(boot_bir, [(mm, P, pids, 1000 + i) for i in range(nboot)]))
            B = pd.DataFrame(bs)
            rec["boot_GA95"] = {c: [float(B[c].quantile(0.025)), float(B[c].quantile(0.975))] for c in B.columns}
            B.to_csv(os.path.join(out, f"boot_parametre_{ad}.csv"), index=False)
        sonuc["modeller"][ad] = rec
    a, b = us_yasasi(P)
    sonuc["us_yasasi"] = dict(a=a, b=b, denklem="R/R0 - 1 = a·x^b")
    fn = os.path.join(out, f"dondurulmus_{etiket}.json")
    with open(fn, "w", encoding="utf-8") as fh:
        json.dump(sonuc, fh, ensure_ascii=False, indent=1)
    print("donduruldu:", fn, sonuc["zaman"])
    for ad, rec in sonuc["modeller"].items():
        print(ad, rec["npar"], round(rec["ic_rmse_pct"], 3), {k: round(v, 4) for k, v in rec["yorum"].items()})
        if "boot_GA95" in rec:
            print("   GA95:", {k: [round(v[0], 3), round(v[1], 3)] for k, v in rec["boot_GA95"].items()})
    print("üs yasası:", round(a, 4), round(b, 4))


if __name__ == "__main__":
    main()
