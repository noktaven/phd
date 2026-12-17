# G6 T5 (isteğe bağlı): Schmalstieg tipi doğrudan zaman–yük direnç modeli. Kural: cikti\t5_kural.txt (uydurmadan önce yazıldı).
# Adım 1 (uydur): yalnız eğitim hücreleri -> cikti\dondurulmus_T5.json. Adım 2 (sina): dondurulmuş JSON ile WLTC'de bir kez.
# Kullanım: python g6_t5_dogrudan.py uydur <kit_cu_R.csv> <kit_kosul.csv> <cikti>
#           python g6_t5_dogrudan.py sina  <kit_cu_R.csv> <kit_kosul.csv> <cikti> <reol_hucre.csv>
import os
import sys
import json
import hashlib
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
import ortak as O
import g6_yardimci as Y

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)
ESIKLER = (1.25, 1.5)


def hazirla(cu, ks, egitim):
    m = O.yukle(cu, ks, rd="R_1s", soc=50, egitim=egitim, r0="ilk")
    g = m.groupby("hucre")
    m["t"] = m.gun - g.gun.transform("first")
    m["Q"] = m.efc - g.efc.transform("first")
    m["s"] = m.soc_ort / 100 - 0.5
    return m


def tahmin(th, d):
    a0, aT, aS, b0, bT, bC, bH, bD = th
    al = np.exp(a0 + aT * d["u"] + aS * d["s"])
    be = np.exp(b0 + bT * d["u"] + bC * d["chg_"] + bH * d["h100"] + bD * d["d0"])
    return np.log(1 + al * np.maximum(d["t"], 0) ** 0.75 + be * np.maximum(d["Q"], 0))


def main():
    adim, cu, ks, out = sys.argv[1:5]
    js = os.path.join(out, "dondurulmus_T5.json")
    if adim == "uydur":
        m = hazirla(cu, ks, True)
        assert m.parameter_id.max() <= 64
        P = m[~m.ilk].reset_index(drop=True)
        d = {c: P[c].values for c in ("u", "s", "chg_", "h100", "d0", "t", "Q")}
        z = P.z.values
        best = None
        for th0 in ([-7, 0, 0, -9, 0, 0, 0, 0], [-6, 0.5, 0.5, -8, 0.5, -0.2, 0.2, 0], [-8, -0.5, 0, -10, 0, 0, 0, 0], [-5, 0, 1, -7, 1, -0.5, 0.5, 0.2]):
            r = least_squares(lambda th: tahmin(th, d) - z, th0, method="trf", x_scale="jac", max_nfev=20000)
            if np.all(np.isfinite(r.fun)) and (best is None or r.cost < best.cost):
                best = r
        e = z - tahmin(best.x, d)
        rec = dict(zaman=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), egitim_nokta=len(P), egitim_hucre=int(m.hucre.nunique()),
                   theta=[float(v) for v in best.x], adlar=["a0", "aT", "aS", "b0", "bT", "bC", "bH", "bD"],
                   ic_rmse_pct=O.rmse_pct(e), kural_sha256=Y.sha(os.path.join(out, "t5_kural.txt")),
                   betik_sha256=hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest())
        json.dump(rec, open(js, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("donduruldu:", js, rec["zaman"], "| eğitim nokta", len(P), "| iç RMSE %", round(rec["ic_rmse_pct"], 3))
        print({k: round(v, 4) for k, v in zip(rec["adlar"], rec["theta"])})
        print("dondurulmus_T5.json SHA256:", Y.sha(js))
        return
    # ---------------------------------------------------------------- sina (WLTC, bir kez)
    hf = sys.argv[5]
    R = json.load(open(js, encoding="utf-8"))
    print("T5 WLTC sınaması:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "| dondurma", R["zaman"], "| JSON SHA256", Y.sha(js))
    m = hazirla(cu, ks, False)
    assert m.parameter_id.min() >= 65
    th = np.array(R["theta"])
    rows = []
    allp = []
    for hc, dd in m.groupby("hucre"):
        dd = dd.sort_values("cu").reset_index(drop=True)
        d = {c: dd[c].values for c in ("u", "s", "chg_", "h100", "d0", "t", "Q")}
        zh = tahmin(th, d)
        allp.append(pd.DataFrame(dict(hucre=hc, parameter_id=dd.parameter_id, x=dd.x, z=dd.z, zh=zh, ilk=dd.ilk)))
        for esik in ESIKLER:
            lz = np.log(esik)
            ro = Y.kesisme(dd.z.values, lz)
            rp = Y.kesisme(zh, lz)
            row = dict(hucre=hc, parameter_id=int(dd.parameter_id.iloc[0]), esik=esik, olc_ulasti=bool(ro), kes_ulasti=bool(rp))
            if ro:
                row.update(olc_gun=Y.ara(dd.gun.values, *ro), olc_efc=Y.ara(dd.efc.values, *ro))
            if rp:
                row.update(kes_gun=Y.ara(dd.gun.values, *rp), kes_efc=Y.ara(dd.efc.values, *rp))
            if ro and rp:
                row.update(hata_gun=row["kes_gun"] - row["olc_gun"], hata_efc=row["kes_efc"] - row["olc_efc"],
                           hata_pct_efc=100 * (row["kes_efc"] - row["olc_efc"]) / row["olc_efc"])
            rows.append(row)
    T5 = pd.DataFrame(rows)
    T5.to_csv(os.path.join(out, "t5_reol_hucre.csv"), index=False)
    A = pd.concat(allp, ignore_index=True)
    A = A[~A.ilk]
    e = A.z - A.zh
    A["dilim"] = [O.dilim_ad(v) for v in A.x]
    print("\nbütün WLTC noktaları RMSE (% R):", round(O.rmse_pct(e), 2), "| yanlılık:", round(O.yanlilik_pct(e), 2))
    print("x dilimlerine göre RMSE:", {k: round(O.rmse_pct((g.z - g.zh).values), 2) for k, g in A.groupby("dilim")})
    # T1'le aynı hücrelerde karşılaştırma
    H = pd.read_csv(hf)
    H = H[(H.kume == "WLTC") & (H.olcum == "ham") & H.model.isin(["ANA_B2", "TEK_EGRI_fED", "IKIZ"])]
    for esik in ESIKLER:
        t5 = T5[T5.esik == esik].set_index("hucre")
        P = H[H.esik == esik].pivot_table(index="hucre", columns="model", values="hata_efc", aggfunc="first")
        P["T5_DOGRUDAN"] = t5.hata_efc.reindex(P.index)
        print(f"\n== R/R0 = {esik}: kesişme EFC hatası, T5 ve T1 kestiricileri ==")
        print("T5: ölçülen ulaşan", int(t5.olc_ulasti.sum()), "| ikisi de", int(t5.hata_efc.notna().sum()),
              "| T5 test içinde ulaşmıyor (ölçülen ulaşmışken)", int((t5.olc_ulasti & ~t5.kes_ulasti).sum()),
              "| erken alarm", int((~t5.olc_ulasti & t5.kes_ulasti).sum()))
        ok = P.dropna()
        print(f"dört kestiricinin de tanımlı olduğu {len(ok)} hücrede MAE (EFC):", ok.abs().mean().round(1).to_dict(),
              "| yanlılık:", ok.mean().round(1).to_dict())
        print("T5 kendi kümesinde MAE (EFC):", round(float(t5.hata_efc.abs().mean()), 1), "| gün:", round(float(t5.hata_gun.abs().mean()), 1),
              "| %:", round(float(t5.hata_pct_efc.abs().mean()), 1))


if __name__ == "__main__":
    main()
