# Direnç modeli çalışması: veri duyarlılıklarının (sınıf d) WLTC sonuçlarını x dilimlerinde (ana) ve düzeylerde tek tabloda toplar.
# Kullanım: python veri_varyant_ozet.py <cikti>
import os
import sys
import json
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
ETS = ["R_1s_soc50_ilk", "VERI_tduz", "VERI_r0ort2", "VERI_cift", "VERI_hepsi"]
MOD = ["ANA_B2", "D2f_iki_yol", "TEK_EGRI_fED", "TEK_EGRI_cevrim", "US_YASASI", "KOPYA"]
rows = []
for et in ETS:
    A = pd.read_csv(os.path.join(out, f"wltc_dilim_hata_{et}.csv"))
    H = pd.read_csv(os.path.join(out, f"wltc_tum_hata_{et}.csv"))
    L = pd.read_csv(os.path.join(out, f"wltc_duzey_hata_ortak_{et}.csv"))
    D = json.load(open(os.path.join(out, f"dondurulmus_{et}.json"), encoding="utf-8"))
    y = D["modeller"]["ANA_B2"]["yorum"]
    for _, r in pd.concat([A, H.rename(columns={"hepsi": "dilim"})]).iterrows():
        rows.append(dict(varyant=et, dondurma=D["zaman"], tablo="CU noktaları (ana)", grup=r.dilim, n=int(r.n_nokta), **{m: r[m] for m in MOD},
                         ANA_P_iyi=r.get("ANA_B2_P_iyi"), beta_u=y["beta_u"], beta_chg=y["beta_chg_"], beta_h100=y["beta_h100"]))
    for _, r in L.iterrows():
        rows.append(dict(varyant=et, dondurma=D["zaman"], tablo="eşit-x (ikincil, ortak alt küme)", grup=f"q={r.q:.2f}", n=int(r.n_nokta), **{m: r[m] for m in MOD},
                         ANA_P_iyi=r.get("ANA_B2_P_iyi"), beta_u=y["beta_u"], beta_chg=y["beta_chg_"], beta_h100=y["beta_h100"]))
S = pd.DataFrame(rows)
S.to_csv(os.path.join(out, "veri_varyant_wltc.csv"), index=False)
pd.set_option("display.width", 250)
for t in S.tablo.unique():
    print("==", t)
    print(S[S.tablo == t].drop(columns=["tablo"]).round(3).to_string(index=False))
