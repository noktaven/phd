"""Ek Tablo S9 (eşdeğerlik ölçütü, bütün kestiriciler), S10 (eğitim içi ikiz çiftleri), S11 (ikiz uyumu, ölçüm SOC'u
ve direnç tanımına göre). Faz 3; direnç modeli çalışması hakem hesapları (rapor §0.3), sınıf (d).

Kullanım: ek_hakem.py <hakem_esdegerlik.csv> <hakem_egitim_ikiz.csv> <hakem_ikiz_duyarlilik.csv> <cikti>
Yalnız seçme ve biçimleme; sayılar direnç modeli çalışmasının.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ortak_sekil as O  # noqa: E402

esd_yol, egi_yol, duy_yol, cikti = sys.argv[1:5]
DAD = {"<=%10": "≤ 10", "%10-20": "10–20", "%20-30": "20–30", ">%30": "> 30", "hepsi": "All"}
KAD = {"IKIZ": "Twin condition", "ANA_B2": "Frozen model", "TEK_EGRI_fED": "Single curve",
       "SIFIR": "No-change predictor (R/R0 = 1)"}
TAD = {"havuz (önceden yazılan)": "pooled (as pre-specified)", "koşul ağırlıklı (ek)": "conditions weighted (added)"}


def ci(v, g):
    g = str(g)
    if "nan" in g:
        return f"{v:.2f}".replace("-", "−")
    a, b = g.strip("[]").split(",")
    return f"{v:.2f} ({float(a):.2f} to {float(b):.2f})".replace("-", "−")


def evet(x):
    if isinstance(x, float) and np.isnan(x):
        return "—"
    return "yes" if str(x) == "True" else "no"


# S9
E = pd.read_csv(esd_yol)
m9 = O.Manifest("EkS9", __file__, [esd_yol])
rows = []
for _, r in E.iterrows():
    rows.append({"Fade x (%)": DAD[r.dilim], "Predictor": KAD[r.kestirici], "Weighting": TAD[r.tur],
                 "Margin (± σw floor)": r.sinir, "Points": int(r.n_nokta),
                 "Signed deviation (%)": ci(r.sapma, r.sapma_GA),
                 "RMSE minus replicate floor": ci(r.eksi_kopya, r.eksi_kopya_GA),
                 "RMSE minus σw floor": ci(r.eksi_sigmaw, r.eksi_sigmaw_GA),
                 "Criterion met": evet(r.esdeger)})
    m9.ekle(f"{r.dilim} {r.kestirici} {r.tur} eşdeğer", str(r.esdeger), esd_yol, f"dilim={r.dilim}, kestirici={r.kestirici}, tur={r.tur}")
T9 = pd.DataFrame(rows)
T9.to_csv(os.path.join(cikti, "EkTabloS9.csv"), index=False)
O.md_tablo(T9, os.path.join(cikti, "EkTabloS9.md"), ondalik={"Margin (± σw floor)": 2}, notlar=[
    ": Table S9. The equivalence criterion (all three 95% intervals within the margin of ± the σw floor) applied post hoc to every "
    "predictor on the 645 twin-subset points of the WLTC cells. Intervals: joint resampling of training and WLTC "
    "conditions (2000). For condition weighting no interval of the RMSE difference to the σw floor was computed, so the criterion "
    "uses two quantities there. Added after the WLTC test."])
m9.yaz(cikti)

# S10
G = pd.read_csv(egi_yol)
CAD = {"bosaltim": "discharge rate only (1/3 C ↔ 1 C, 1/3 C charge)",
       "komsu sicaklik": "neighboring temperature (0 ↔ 10, 25 ↔ 40 °C)",
       "sarj": "charge rate (1/3 C ↔ 1 C, 1 C discharge)"}
m10 = O.Manifest("EkS10", __file__, [egi_yol])
rows = []
for _, r in G.iterrows():
    tur = next(v for k, v in CAD.items() if str(r.cift).startswith(k))
    rows.append({"Pair differs in": tur, "Fade x (%)": DAD[r.dilim], "Target conditions": int(r.n_hedef),
                 "Points": int(r.n_nokta), "Twin RMSE (%)": round(float(r.ikiz_rmse), 2),
                 "Replicate floor RMSE (%)": round(float(r.kopya_rmse), 2),
                 "Signed deviation (%)": ci(r.sapma, r.sapma_GA),
                 "Twin − replicate floor, 95% interval": "[{:.2f} to {:.2f}]".format(*[float(v) for v in str(r.ikiz_eksi_kopya_GA).strip("[]").split(",")]).replace("-", "−"),
                 "Conditions weighted: twin / replicate floor (%)": f"{r.kosul_ort_ikiz:.2f} / {r.kosul_ort_kopya:.2f}"})
    for c in ["ikiz_rmse", "kopya_rmse", "sapma"]:
        m10.ekle(f"{r.cift} {r.dilim} {c}", float(r[c]), egi_yol, f"cift={r.cift}, dilim={r.dilim}, {c}")
T10 = pd.DataFrame(rows)
T10.to_csv(os.path.join(cikti, "EkTabloS10.csv"), index=False)
O.md_tablo(T10, os.path.join(cikti, "EkTabloS10.md"), ondalik={"Twin RMSE (%)": 2, "Replicate floor RMSE (%)": 2}, notlar=[
    ": Table S10. The twin look-up inside the training set (no WLTC cells): each cycling condition predicted by the "
    "mean path of a cycling condition that differs in one factor. 95% intervals from the condition resampling of the "
    "analysis. Added after the WLTC test."])
m10.yaz(cikti)

# S11
D = pd.read_csv(duy_yol)
OAD = {"R_1s": "1 s charge pulse", "R_10s": "10 s charge pulse", "Rd_1s": "1 s discharge pulse", "Z_ref": "EIS-based resistance"}
m11 = O.Manifest("EkS11", __file__, [duy_yol])
rows = []
for _, r in D.iterrows():
    rows.append({"Resistance": OAD[r.olcu], "SOC (%)": int(r.soc), "Fade x (%)": DAD[r.dilim],
                 "Points / conditions": f"{int(r.n_nokta)} / {int(r.n_kosul)}",
                 "Twin RMSE (%)": round(float(r.ikiz_rmse), 2), "Replicate floor RMSE (%)": round(float(r.kopya_rmse), 2),
                 "σw floor (%)": round(float(r.sigmaw), 2), "Signed deviation (%)": ci(r.sapma, r.sapma_GA),
                 "Twin − replicate floor, 95% interval": "[{:.2f} to {:.2f}]".format(*[float(v) for v in str(r.ikiz_eksi_kopya_GA).strip("[]").split(",")]).replace("-", "−")})
    m11.ekle(f"{r.olcu} SOC{int(r.soc)} {r.dilim} sapma", float(r.sapma), duy_yol,
             f"olcu={r.olcu}, soc={int(r.soc)}, dilim={r.dilim} ({r.sapma_GA}); ikiz−kopya {r.ikiz_eksi_kopya_GA}")
T11 = pd.DataFrame(rows)
T11.to_csv(os.path.join(cikti, "EkTabloS11.csv"), index=False)
O.md_tablo(T11, os.path.join(cikti, "EkTabloS11.md"), ondalik={"Twin RMSE (%)": 2, "Replicate floor RMSE (%)": 2, "σw floor (%)": 2}, notlar=[
    ": Table S11. Agreement of WLTC cells with their twin conditions for other measurement SOCs and resistance "
    "definitions, 645 twin-subset points (EIS-based resistance: one point fewer at x ≤ 10%). Signed deviation = "
    "mean(R_WLTC/R_twin − 1); 95% intervals from the condition resampling of the analysis. The deviation is negative in every "
    "definition over all points, i.e. the twin overestimates WLTC resistance. Added after the WLTC test."])
m11.yaz(cikti)
print("S9/S10/S11 tamam")
