"""Tablo 3: model biçimleri, parametreler ve %95 aralıkları (dondurulmuş JSON + önyükleme).

Kullanım: tablo3.py <dondurulmus_R_1s_soc50_ilk.json> <boot_parametre_ANA_B2.csv> <boot_parametre_D2f_iki_yol.csv>
                   <boot_parametre_B3_uc.csv> <model_karsilastirma_R_1s_soc50.csv> <cikti>
Değerler JSON'dan; aralıklar önyükleme dosyalarının 2,5/97,5 yüzdeliklerinden (JSON'daki boot_GA95 ile denetlenir).
s = exp(f_1). LOCO puanı model_karsilastirma'dan. Uydurma yok.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ortak_sekil as O  # noqa: E402

json_yol, bA, bD, bB3, kars_yol, cikti = sys.argv[1:7]
J = json.load(open(json_yol, encoding="utf-8"))
M = J["modeller"]
kars = pd.read_csv(kars_yol).set_index("model")
BOOT = {"ANA_B2": pd.read_csv(bA), "D2f_iki_yol": pd.read_csv(bD), "B3_uc": pd.read_csv(bB3)}
SEM = {"f_0": ("a", "–"), "f_1": ("s", "–"), "f_2": ("d", "–"), "beta_u": ("β_T", "1000/K"),
       "beta_chg_": ("β_I", "1/C-rate"), "beta_h100": ("β_V", "–"), "beta_d0": ("β_D", "–"),
       "beta_u*chg_": ("β_TI", "–"), "w_B": ("w_B", "1/C-rate"), "Ea_kJmol": ("E_B", "kJ/mol"),
       "kappa_B": ("κ_B", "–"), "gamma_h100": ("γ_V", "–")}
BICIM = {"ANA_B2": "ln(R/R0) = f(x)·exp(β_T·u + β_I·I_ch + β_V·h100 + β_D·d0)",
         "B3_uc": "frozen model + β_TI·u·I_ch in the exponent",
         "D2f_iki_yol": "ln(R/R0) = f(x)·(1 + κ_B·r_B)/(1 + r_B)·exp(γ_V·h100), r_B = w_B·I_ch·exp[E_B/R_g(1/T − 1/T_ref)]",
         "TEK_EGRI_fED": "ln(R/R0) = f(x)"}
AD = {"ANA_B2": "Frozen model (main)", "B3_uc": "Frozen model + T×charge (secondary)", "D2f_iki_yol": "Two-pathway form (secondary)",
      "TEK_EGRI_fED": "Single curve (baseline)"}
KARS = {"ANA_B2": "B2_lin", "B3_uc": "B3_lin+uc", "D2f_iki_yol": "D2f_pay+h", "TEK_EGRI_fED": "A_fED"}
man = O.Manifest("Tablo3", __file__, [json_yol, bA, bD, bB3, kars_yol])
rows = []
maxfark = 0.0
for mk in ["ANA_B2", "B3_uc", "D2f_iki_yol", "TEK_EGRI_fED"]:
    mm = M[mk]
    for k, v in mm["yorum"].items():
        if k in ("E_eff_1000K",):
            continue
        sym, birim = SEM[k]
        deger = float(np.exp(v)) if k == "f_1" else float(v)
        lo = hi = np.nan
        if mk in BOOT and k in BOOT[mk]:
            b = BOOT[mk][k].values
            if k == "f_1":
                b = np.exp(b)
            lo, hi = np.percentile(b, [2.5, 97.5])
            j = mm.get("boot_GA95", {}).get(k)
            if j:
                jj = np.exp(j) if k == "f_1" else np.array(j)
                maxfark = max(maxfark, float(np.max(np.abs(np.array([lo, hi]) - jj))))
        rows.append({"Model": AD[mk], "Form": BICIM[mk], "Parameters": mm["npar"],
                     "LOCO score (% of R)": float(kars.loc[KARS[mk], "LOCO_puan"]),
                     "Parameter": sym, "Unit": birim, "Value": deger, "95% CI low": lo, "95% CI high": hi})
        man.ekle(f"{mk} {sym}", deger, json_yol, f"modeller.{mk}.yorum.{k}" + (" (exp)" if k == "f_1" else ""))
us = J["us_yasasi"]
for k, sym in [("a", "a_P"), ("b", "b_P")]:
    rows.append({"Model": "Power law (baseline)", "Form": "R/R0 − 1 = a_P·x^b_P", "Parameters": 2,
                 "LOCO score (% of R)": float(kars.loc["A_fP", "LOCO_puan"]), "Parameter": sym, "Unit": "–",
                 "Value": float(us[k]), "95% CI low": np.nan, "95% CI high": np.nan})
    man.ekle(f"üs yasası {sym}", float(us[k]), json_yol, f"us_yasasi.{k}")
T = pd.DataFrame(rows)
T.to_csv(os.path.join(cikti, "Tablo3.csv"), index=False)
# md: model başına form bir kez
Tm = T.astype({"Parameters": object, "LOCO score (% of R)": object}).copy()
Tm.loc[Tm.Model.duplicated(), ["Model", "Form", "Parameters", "LOCO score (% of R)"]] = ""
O.md_tablo(Tm, os.path.join(cikti, "Tablo3.md"), ondalik={"Value": 4, "95% CI low": 4, "95% CI high": 4,
                                                           "LOCO score (% of R)": 2}, notlar=[
    ": Table 3. Resistance model forms fitted on calendar and cycling cells only and frozen before the WLTC test. "
    "f(x) = a[x − s(1 − e^(−x/s))] − d(1 − e^(−x/0.01)); u = 1000(1/298.15 − 1/T); I_ch charge C-rate (0 for "
    "calendar); h100 = 1 if the upper SOC limit is 100%; d0 = 1 if cycled to 0% SOC. 95% CI: resampling of "
    "training conditions (500 draws). Single-curve and power-law baselines: no CI available. b_P = 1.700 as frozen (to be checked: whether a bound was active is not stated)."])
man.ekle("önyükleme yüzdeliği − JSON boot_GA95 en büyük fark", maxfark, json_yol, "boot_GA95")
print("JSON GA ile en büyük fark:", maxfark)
man.yaz(cikti)
