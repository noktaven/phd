# Uçtan uca sınama T4 (kapasite modeli çalışması kapasite kestirimi yokken): analitik duyarlılık. dR/R ≈ (dẑ/dx)·Δx (dondurulmuş modellerin eğimi).
# (a) x = 0,10/0,20/0,30'da, WLTC koşulu başına: 1 puan kapasite hatası R'de yüzde kaç (ANA_B2, TEK_EGRI_fED, D2f).
# (b) Eşik zamanı: x̂(t) = x(t) + Δx ise kestirilen eşik zamanı ≈ −Δx / (dx/dt) kayar; dx/dt ölçülen kesişmenin bulunduğu CU aralığından.
# (c) Kapasite hatası büyüklüğü örneği: tezin profil hücreleri için verdiği kapasite RMSE'si (Luh 2024 tez, s. 237, PDF s. 247).
# (d) Bileşke: R|Q hatası (uçtan uca sınama T2 / direnç modeli çalışmasının RMSE'si) ile kapasite payı kareler toplamı olarak (bağımsızlık varsayımı).
# Kullanım: python g6_t4_zincir_duyarlilik.py <kit_cu_R.csv> <kit_kosul.csv> <dondurulmus.json> <guc_isi.csv> <cikti>
import os
import sys
import json
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O
import g6_yardimci as Y

QS = (0.10, 0.20, 0.30)
MOD = ["ANA_B2", "TEK_EGRI_fED", "D2f_iki_yol"]
TEZ_RMSE = {"profil_hepsi_en_az": 1.32, "profil_hepsi_en_cok": 8.84, "profil_SoH70_en_az": 0.91, "profil_SoH70_en_cok": 6.37,
            "tum_deney_SoH70": 2.33}      # % (anma 3,0 Ah'e göre); tez s. 237 (PDF s. 247), satır 13227–13232
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)


def main():
    cu, ks, js, gi, out = sys.argv[1:6]
    print("G6 T4 başlangıç:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    g1 = r"C:\Users\Muhammed\Desktop\Makale-Kapasite-Kaybi-ve-Direnc\2-LLM-calisma-alani\03-Kapasite-modeli\cikti\kapasite_kestirim.csv"
    print("G1 kapasite_kestirim.csv var mı:", os.path.exists(g1), "| denetim zamanı", datetime.datetime.now().strftime("%H:%M:%S"))
    D = json.load(open(js, encoding="utf-8"))
    m = O.yukle(cu, ks, rd=D["rd"], soc=D["soc"], egitim=False, r0=D["r0"])
    assert m.parameter_id.min() >= 65
    kos = m.groupby("parameter_id").first().reset_index()
    rows = []
    h = 1e-4
    for _, r in kos.iterrows():
        for q in QS:
            for ad in MOD:
                d = {c: np.full(3, float(r[c])) for c in ("u", "chg_", "dch_", "h100", "d0", "cal", "C0")}
                d["x"] = np.array([q - h, q, q + h])
                z = Y.tahmin_z(ad, D, d)
                egim = (z[2] - z[0]) / (2 * h)
                rows.append(dict(parameter_id=int(r.parameter_id), T=r["T"], chg=r.chg, soc=f"{int(r.soc_min)}-{int(r.soc_max)}", q=q, model=ad,
                                 RR0_model=float(np.exp(z[1])), dz_dx=float(egim),
                                 R_hata_pct_1puan=float(100 * (np.exp(0.01 * egim) - 1)),
                                 **{f"R_hata_pct_{k}": float(100 * (np.exp(v / 100 * 3.0 / float(r.C0) * egim) - 1)) for k, v in TEZ_RMSE.items()}))
    A = pd.DataFrame(rows)
    # (b) eşik zamanında kayma: ölçülen kesişme aralığının dx/dt'si
    zr = []
    for hc, dd in m.groupby("hucre"):
        dd = dd.sort_values("cu")
        xs = np.maximum.accumulate(dd.x.values)
        for esik in (1.25, 1.5):
            ro = Y.kesisme(dd.z.values, np.log(esik))
            if not ro or ro[0] == 0:
                continue
            j, w = ro
            dx = xs[j] - xs[j - 1]
            dg = dd.gun.values[j] - dd.gun.values[j - 1]
            de = dd.efc.values[j] - dd.efc.values[j - 1]
            if dx <= 1e-4:
                continue
            zr.append(dict(hucre=hc, parameter_id=int(dd.parameter_id.iloc[0]), esik=esik, dxdt_gun=dx / dg, dxde_efc=dx / de,
                           kayma_gun_1puan=0.01 * dg / dx, kayma_efc_1puan=0.01 * de / dx))
    Z = pd.DataFrame(zr)
    ZK = Z.groupby(["parameter_id", "esik"])[["kayma_gun_1puan", "kayma_efc_1puan"]].median().reset_index()
    A.to_csv(os.path.join(out, "zincir_duyarlilik.csv"), index=False)
    ZK.to_csv(os.path.join(out, "zincir_duyarlilik_zaman.csv"), index=False)
    print("\n== (a) 1 puan kapasite hatasının R'deki karşılığı (%), WLTC koşulu başına ==")
    print(A.pivot_table(index=["parameter_id", "T", "chg", "soc"], columns=["model", "q"], values="R_hata_pct_1puan").round(2).to_string())
    print("\nkoşullar arası en az / ortanca / en çok:")
    print(A.groupby(["model", "q"]).R_hata_pct_1puan.agg(["min", "median", "max"]).round(2).to_string())
    print("\n== (c) tezin profil hücresi kapasite RMSE'si kadar hata R'de ne yapar (% ; ANA_B2; koşullar arası ortanca [en az–en çok]) ==")
    for k in TEZ_RMSE:
        g = A[A.model == "ANA_B2"].groupby("q")[f"R_hata_pct_{k}"].agg(["median", "min", "max"]).round(2)
        print(f"  {k} = %{TEZ_RMSE[k]}:", "; ".join(f"x={q}: {r['median']} [{r['min']}–{r['max']}]" for q, r in g.iterrows()))
    print("\n== (b) 1 puan kapasite hatası eşik zamanını ne kadar kaydırır (ölçülen kesişme aralığının hızı; koşul ortancası) ==")
    print(ZK.pivot_table(index="parameter_id", columns="esik", values=["kayma_gun_1puan", "kayma_efc_1puan"]).round(1).to_string())
    print("koşullar arası ortanca / en çok:", ZK.groupby("esik")[["kayma_gun_1puan", "kayma_efc_1puan"]].agg(["median", "max"]).round(1).to_dict())
    # (d) bileşke
    G = pd.read_csv(gi)
    g = G[(G.olcu == "isi_R1s") & (G.olcum == "ham") & (G.parameter_id == "hepsi") & (G.model == "ANA_B2")].set_index("q").rmse
    print("\n== (d) bileşke R hatası (ANA_B2): sqrt(R|Q RMSE² + (kapasite payı)²); R|Q RMSE = G6 T2 ısı RMSE'si (x = 0,20 / 0,30) ==")
    bl = []
    for k, v in TEZ_RMSE.items():
        for q in (0.20, 0.30):
            kp = float(A[(A.model == "ANA_B2") & (A.q == q)][f"R_hata_pct_{k}"].abs().median()) if q in QS else np.nan
            rq = float(g.loc[q])
            bl.append(dict(kapasite_hata=k, kapasite_rmse_pct=v, q=q, RQ_rmse=rq, kapasite_payi=kp, bilesik=float(np.sqrt(rq ** 2 + kp ** 2)),
                           kapasite_payinin_varyans_orani=float(kp ** 2 / (rq ** 2 + kp ** 2))))
    BL = pd.DataFrame(bl)
    BL.to_csv(os.path.join(out, "zincir_duyarlilik_bilesik.csv"), index=False)
    print(BL.round(3).to_string(index=False))
    print("\nbitiş:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
