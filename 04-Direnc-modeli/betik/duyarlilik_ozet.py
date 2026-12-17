# Direnç modeli çalışması duyarlılık özeti: her varyantın WLTC düzey ve dilim hatalarını tek tabloda toplar.
# Kullanım: python duyarlilik_ozet.py <cikti_klasoru>
import os
import sys
import json
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
ETS = ["R_1s_soc50_ilk", "Rd_1s_soc50_ilk", "R_10s_soc50_ilk", "Z_ref_soc50_ilk", "R_1s_soc30_ilk", "R_1s_soc70_ilk",
       "R_1s_soc50_saglam", "R_1s_soc50_ilk_takvimsiz"]
MOD = ["ANA_B2", "B2_dch", "D2f_iki_yol", "TEK_EGRI_fED", "US_YASASI", "LUH_FORMUL", "KOPYA"]
rows, prow = [], []
for et in ETS:
    L = pd.read_csv(os.path.join(out, f"wltc_duzey_hata_ortak_{et}.csv"))
    A = pd.read_csv(os.path.join(out, f"wltc_dilim_hata_{et}.csv"))
    for _, r in L.iterrows():
        rows.append(dict(varyant=et, tablo="duzey_ortak", grup=f"q={r.q:.2f}", n=int(r.n_nokta), **{m: r[m] for m in MOD},
                         ANA_P_iyi=r["ANA_B2_P_iyi"], ANA_kazanc_GA=r["ANA_B2_kazanc_GA"]))
    for _, r in A.iterrows():
        rows.append(dict(varyant=et, tablo="dilim_hepsi", grup=r.dilim, n=int(r.n_nokta), **{m: r[m] for m in MOD},
                         ANA_P_iyi=r["ANA_B2_P_iyi"], ANA_kazanc_GA=r["ANA_B2_kazanc_GA"]))
    D = json.load(open(os.path.join(out, f"dondurulmus_{et}.json"), encoding="utf-8"))
    y = D["modeller"]["ANA_B2"]["yorum"]
    prow.append(dict(varyant=et, egitim_nokta=D["egitim_nokta"], egitim_kosul=D["egitim_kosul"], **{k: round(v, 4) for k, v in y.items()},
                     us_a=round(D["us_yasasi"]["a"], 3), us_b=round(D["us_yasasi"]["b"], 3),
                     D2f_Ea=round(D["modeller"]["D2f_iki_yol"]["yorum"]["Ea_kJmol"], 1), D2f_kB=round(D["modeller"]["D2f_iki_yol"]["yorum"]["kappa_B"], 3)))
S = pd.DataFrame(rows)
S.to_csv(os.path.join(out, "duyarlilik_wltc.csv"), index=False)
Pp = pd.DataFrame(prow)
Pp.to_csv(os.path.join(out, "duyarlilik_parametre.csv"), index=False)
pd.set_option("display.width", 250)
for t in ("duzey_ortak", "dilim_hepsi"):
    print(f"== {t} ==")
    print(S[S.tablo == t].drop(columns="tablo").round(2).to_string(index=False))
print("== ANA_B2 parametreleri (varyant başına; yalnız eğitimden) ==")
print(Pp.to_string(index=False))
