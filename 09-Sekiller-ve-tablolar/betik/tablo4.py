"""Tablo 4 (Faz 3): WLTC hataları kestirici başına, sınıf etiketiyle; ikiz alt kümesinde koşul ağırlıklı RMSE.
Tablo 4b: dilim başına göreli azalma, işaret testi, en kötü koşul yanlılığı (eski Tablo 4'ün dilim istatistikleri).

Kullanım: tablo4.py <ana_tablo_wltc_dilim.csv> <hakem_sifir_kestirici.csv> <hakem_kosul_agirlikli.csv> <ikiz_dilim.csv>
                   <wltc_ortak_bootstrap.csv> <wltc_isaret_testi.csv> <wltc_kosul_yanlilik_dilim.csv> <cikti>
Sınıflar (direnç modeli raporu başı): (a) WLTC sınamasından önce belirlenmiş (ana model ve önceden bildirilmiş tabanlar);
(b) ana modelle aynı anda dondurulmuş ikincil modeller; (c) önceden belirlenmiş duyarlılık (bu tabloda yok);
(d) WLTC sınamasından sonra eklenen. "Tek eğri, yalnız çevrim" direnç modeli çalışmasında 23:23 (ilk sınamadan sonra) → (d) (sayı denetimi U5).
Bütün sayılar direnç modeli çalışması dosyalarından; burada yalnız seçilir.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd  # noqa: E402

import ortak_sekil as O  # noqa: E402

ana_yol, sifir_yol, ka_yol, ikiz_yol, boot_yol, isaret_yol, yan_yol, cikti = sys.argv[1:9]
A = pd.read_csv(ana_yol).set_index("dilim")
S0 = pd.read_csv(sifir_yol).set_index("dilim")
KA = pd.read_csv(ka_yol)
IK = pd.read_csv(ikiz_yol).set_index("dilim")
DL = ["<=%10", "%10-20", "%20-30", ">%30", "hepsi"]
SUT = ["≤ 10%", "10–20%", "20–30%", "> 30%", "All, pooled"]
m = O.Manifest("Tablo4", __file__, [ana_yol, sifir_yol, ka_yol, ikiz_yol, boot_yol, isaret_yol, yan_yol])

BLOK1 = [("(a)", "Frozen model", "ANA_B2", A), ("(b)", "Frozen model + T × charge", "B3_uc", A),
         ("(b)", "Two-pathway form", "D2f_iki_yol", A), ("(a)", "Single curve", "TEK_EGRI_fED", A),
         ("(d)", "Single curve, cycling cells only", "TEK_EGRI_cevrim", A),
         ("(d)", "Level-mean curve", "DUZEY_ORT_egri", A), ("(a)", "Power law", "US_YASASI", A),
         ("(d)", "Power law, Fischer preprocessing", "US_YASASI_FISCHER", A),
         ("(a)", "Proportional rule, assumed values (Luh 2024)", "LUH_FORMUL", A),
         ("(a)", "Replicate floor", "KOPYA", A), ("(d)", "σw floor", "SIGMA_W", A),
         ("(d)", "No-change predictor (R/R0 = 1)", "SIFIR", S0)]
rows = []
for sinif, ad, k, T in BLOK1:
    r = {"Points": "all 734", "Class": sinif, "Predictor": ad}
    for d, s in zip(DL, SUT):
        r[s] = round(float(T.loc[d, k]), 2)
        nk = f"{k}_n" if f"{k}_n" in T.columns else (f"n_{k}" if f"n_{k}" in T.columns else None)
        n = int(T.loc[d, nk]) if nk else int(T.loc[d, "n_nokta"])
        if nk and n != int(T.loc[d, "n_nokta"]):
            r[s] = f"{r[s]:.2f} (n={n})"
        m.ekle(f"734 | {ad} | {d}", float(T.loc[d, k]), ana_yol if T is A else sifir_yol, f"dilim={d}, {k}, n={n}")
    r["All, conditions weighted (95% CI)"] = "—"
    rows.append(r)
BLOK2 = [("(d)", "Twin condition", "IKIZ"), ("(a)", "Frozen model", "ANA_B2"), ("(a)", "Single curve", "TEK_EGRI_fED"),
         ("(a)", "Replicate floor", "KOPYA"), ("(d)", "No-change predictor (R/R0 = 1)", "SIFIR")]
for sinif, ad, k in BLOK2:
    r = {"Points": "twin subset 645", "Class": sinif, "Predictor": ad}
    for d, s in zip(DL, SUT):
        q = KA[(KA.dilim == d) & (KA.kestirici == k)].iloc[0]
        r[s] = round(float(q.havuz), 2)
        m.ekle(f"645 | {ad} | {d} havuz", float(q.havuz), ka_yol, f"dilim={d}, kestirici={k}, havuz ({q.havuz_GA})")
    q = KA[(KA.dilim == "hepsi") & (KA.kestirici == k)].iloc[0]
    r["All, conditions weighted (95% CI)"] = f"{q.kosul_ort:.2f} {q.kosul_ort_GA.replace(', ', ' to ').replace('[', '(').replace(']', ')')}"
    m.ekle(f"645 | {ad} | koşul ağırlıklı", float(q.kosul_ort), ka_yol, f"dilim=hepsi, kestirici={k}, kosul_ort ({q.kosul_ort_GA})")
    rows.append(r)
r = {"Points": "twin subset 645", "Class": "(d)", "Predictor": "σw floor"}
for d, s in zip(DL, SUT):
    r[s] = round(float(IK.loc[d, "SIGMA_W"]), 2)
    m.ekle(f"645 | σw | {d}", float(IK.loc[d, "SIGMA_W"]), ikiz_yol, f"dilim={d}, SIGMA_W")
r["All, conditions weighted (95% CI)"] = "—"
rows.append(r)
T4 = pd.DataFrame(rows)
T4.to_csv(os.path.join(cikti, "Tablo4.csv"), index=False)
O.md_tablo(T4, os.path.join(cikti, "Tablo4.md"), ondalik={c: 2 for c in T4.columns}, notlar=[
    ": Table 4. Resistance error on the 36 WLTC cells (RMSE, % of R) by capacity-fade range. Upper block: all 734 "
    "check-up points; lower block: the 645 points where the twin condition and the replicate floor are both "
    "defined. Pooled: points weighted equally; conditions weighted: mean of the 12 condition RMSEs (95% CI from "
    "resampling training and WLTC conditions, 2000 draws). Class: (a) specified before the WLTC test; (b) secondary "
    "models frozen together with the frozen model; (c) pre-specified sensitivity variants (not in this table); (d) added "
    "after the WLTC test. n is given where a predictor is defined on fewer points. At x ≤ 10% even the "
    "no-change predictor lies within 0.5 percentage points of the replicate floor."])

# ---- Tablo 4b: dilim istatistikleri
Bt = pd.read_csv(boot_yol).set_index("dilim")
S = pd.read_csv(isaret_yol)
Y = pd.read_csv(yan_yol)
DAD = {"<=%10": "≤ 10", "%10-20": "10–20", "%20-30": "20–30", ">%30": "> 30", "hepsi": "All"}
rows = []
for d in DL:
    og = Bt.loc[d, "oran_GA"].strip("[]").split(",")
    r = {"Fade x (%)": DAD[d],
         "Frozen model vs single curve: error reduction (95% CI)":
             f"{100 * Bt.loc[d, 'oran_azalma']:.0f}% ({100 * float(og[0]):.0f} to {100 * float(og[1]):.0f}%)",
         "P(frozen model better)": round(float(Bt.loc[d, "P_ANA_iyi"]), 2)}
    m.ekle(f"4b göreli azalma {d}", float(Bt.loc[d, "oran_azalma"]), boot_yol, f"dilim={d}, oran_azalma ({Bt.loc[d, 'oran_GA']})")
    if d != "hepsi":
        for karsi, ad in [("TEK_EGRI_fED", "single curve"), ("IKIZ", "twin")]:
            s = S[(S.karsi == karsi) & (S.dilim == d)].iloc[0]
            r[f"Sign test: frozen model better than {ad} (p Holm)"] = f"{int(s.ANA_iyi)}/{int(s.n_kosul)} ({s.p_Holm:.2f})"
            m.ekle(f"4b işaret {karsi} {d}", f"{int(s.ANA_iyi)}/{int(s.n_kosul)}, p_Holm {s.p_Holm:.3f}", isaret_yol, f"karsi={karsi}, dilim={d}")
        y = Y[Y.dilim == d]
        w = y.loc[y.ANA_yan.abs().idxmax()]
        r["Worst condition bias, frozen model (%)"] = f"{w.ANA_yan:+.1f} (cond. {int(w.parameter_id)})"
        m.ekle(f"4b en kötü yanlılık {d}", float(w.ANA_yan), yan_yol, f"dilim={d}, parameter_id={int(w.parameter_id)}")
    else:
        r["Sign test: frozen model better than single curve (p Holm)"] = ""
        r["Sign test: frozen model better than twin (p Holm)"] = ""
        r["Worst condition bias, frozen model (%)"] = ""
    rows.append(r)
T4b = pd.DataFrame(rows)
T4b.to_csv(os.path.join(cikti, "Tablo4b.csv"), index=False)
O.md_tablo(T4b, os.path.join(cikti, "Tablo4b.md"), ondalik={"P(frozen model better)": 2}, notlar=[
    ": Table 4b. Frozen model against the single curve on all 734 WLTC check-up points (pooled): relative error "
    "reduction and probability from 2000 joint resamples; sign test over conditions, Holm-adjusted within the four "
    "fade ranges; worst condition bias = mean(R_meas/R_pred − 1)."])
m.yaz(cikti)
