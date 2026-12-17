"""Ek S5 (zaman ölçeği ayrıştırması), Ek S7 (güç/ısı tablosu), Ek S8 (WLTC koşul tanımı tablosu); uçtan uca sınama çıktıları.

Kullanım: ek_g6.py <uçtan uca sınama zaman_olcegi.csv> <uçtan uca sınama guc_isi.csv> <uçtan uca sınama guc_isi_mutlak_ornek.csv> <uçtan uca sınama wltc_kosul_eoc.csv> <cikti>
S5: kume = cevrim (eğitim çevrim hücreleri). (a) bileşen başına σb/σw ve %95 aralığı (olcu = pay_c*), (b) koşullar
    arası varyans payı (olcu = varyans_payi_c1..c3; aralık = oran_GA sütunu). c1 ≤ 10 ms, c2 10–100 ms, c3 0,1–1 s,
    c4 1–10 s. c4 R_1s'in dışında; (b)'de yok.
S7: guc_isi.csv, olcum = ham, parameter_id = hepsi; tek eğri ve ANA_B2. Mutlak örnek %30.
S8: wltc_kosul_eoc.csv; WLTC koşulları ve direnç modeli çalışması ikiz eşlemesi (rapor §B). Uydurma yok.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

import ortak_sekil as O  # noqa: E402

zaman_yol, guc_yol, mutlak_yol, eoc_yol, cikti = sys.argv[1:6]
O.stil()


def ga(s):
    s = str(s).replace("−", "-")
    i = s.index("–") if "–" in s else s.index("-", 1)
    return float(s[:i]), float(s[i + 1:])


# ---------------- S5
Z = pd.read_csv(zaman_yol)
Z = Z[Z.kume == "cevrim"]
BIL = [("c1_10ms", "≤ 10 ms", "#2a78d6", "o"), ("c2_10-100ms", "10–100 ms", "#eb6834", "s"),
       ("c3_100ms-1s", "0.1–1 s", "#1baf7a", "^"), ("c4_1-10s", "1–10 s (outside R_1s)", "#6250d6", "D")]
qs = sorted(Z.q.unique())
fig, (a, b) = plt.subplots(1, 2, figsize=(O.W15, 66 * O.MM))
fig.subplots_adjust(left=0.09, right=0.98, bottom=0.17, top=0.88, wspace=0.30)
m5 = O.Manifest("EkS5", __file__, [zaman_yol])
for k, (c, ad, renk, mk) in enumerate(BIL + [("R1s_toplam", "R_1s total", O.MUREKKEP, "_")]):
    d = Z[Z.olcu == f"pay_{c}"].sort_values("q")
    x = 100 * d.q.values + (k - 2) * 0.6
    for xx, g_ in zip(x, d.oran_GA):
        lo, hi = ga(g_)
        a.plot([xx, xx], [lo, hi], color=renk, lw=0.8)
    a.plot(x, d.oran, color=renk, marker=mk, ms=4 if mk != "_" else 7, mew=1.2 if mk == "_" else 0.4,
           mec=renk if mk == "_" else "white", lw=0.8, ls="-" if mk != "_" else "none", label=ad)
    for _, r in d.iterrows():
        m5.ekle(f"σb/σw {c} q={r.q}", float(r.oran), zaman_yol, f"kume=cevrim, olcu=pay_{c}, q={r.q} (GA {r.oran_GA})")
a.axhline(1, color=O.IZGARA, lw=0.8, zorder=0)
a.set_xticks([100 * q for q in qs])
a.set_xlabel("Capacity fade x (%)")
a.set_ylabel("σb/σw of the resistance component")
a.set_title("Between/within-condition spread", pad=3)
a.legend(loc="upper left", fontsize=6, labelspacing=0.25, handletextpad=0.3)
O.panel_etiket(a, "a", x=-0.18)
for k, (c, ad, renk, mk) in enumerate(BIL[:3]):
    d = Z[Z.olcu == f"varyans_payi_{c}"].sort_values("q")
    x = 100 * d.q.values + (k - 1) * 0.7
    for xx, g_ in zip(x, d.oran_GA):
        lo, hi = ga(g_)
        b.plot([xx, xx], [lo, hi], color=renk, lw=0.8)
    b.plot(x, d.ort, color=renk, marker=mk, ms=4, mec="white", mew=0.4, lw=0.8, label=ad)
    for _, r in d.iterrows():
        m5.ekle(f"varyans payı {c} q={r.q}", float(r.ort), zaman_yol,
                f"kume=cevrim, olcu=varyans_payi_{c}, q={r.q}, ort (GA {r.oran_GA})")
b.axhline(0, color=O.IZGARA, lw=0.8, zorder=0)
b.set_xticks([100 * q for q in qs])
b.set_xlabel("Capacity fade x (%)")
b.set_ylabel("Share of between-condition variance")
b.set_title("Where the condition effect sits", pad=3)
b.legend(loc="upper right", fontsize=6, labelspacing=0.25, handletextpad=0.3)
O.panel_etiket(b, "b", x=-0.18)
O.kaydet(fig, cikti, "EkS5")
s30 = Z[(Z.q == 0.3) & Z.olcu.isin(["varyans_payi_c2_10-100ms", "varyans_payi_c3_100ms-1s"])].ort.sum()
m5.ekle("q=0.3 varyans payı c2 + c3 (10 ms–1 s)", float(s30), zaman_yol, "kume=cevrim, q=0.3, varyans_payi_c2 + c3 (G7 toplamı)")
nk = Z[(Z.olcu == "pay_R1s_toplam")].set_index("q").n_kosul
m5.ekle("koşul sayısı q=0.1/0.2/0.3", "/".join(str(int(nk[q])) for q in qs), zaman_yol, "olcu=pay_R1s_toplam, n_kosul")
m5.yaz(cikti)

# ---------------- S7
G = pd.read_csv(guc_yol)
G = G[(G.olcum == "ham") & (G.parameter_id == "hepsi") & G.model.isin(["TEK_EGRI_fED", "ANA_B2"])]
rows = []
m7 = O.Manifest("EkS7", __file__, [guc_yol, mutlak_yol])
for olcu, ad in [("isi_R1s", "Heat ($R(1\\ \\mathrm{s})$)"), ("guc_R10s", "10 s power ($R(10\\ \\mathrm{s})$)")]:
    for q in [0.2, 0.25, 0.3]:
        t = G[(G.olcu == olcu) & np.isclose(G.q, q) & (G.model == "TEK_EGRI_fED")].iloc[0]
        an = G[(G.olcu == olcu) & np.isclose(G.q, q) & (G.model == "ANA_B2")].iloc[0]
        rows.append({"Quantity": ad, "Fade x (%)": f"{100 * q:.0f}", "Cells": int(an.n_hucre),
                     "Single curve RMSE (%)": round(float(t.rmse), 2), "Frozen model RMSE (%)": round(float(an.rmse), 2),
                     "Frozen model 95% interval": an.rmse_GA,
                     "Worst condition, single curve (%)": f"{t.en_kotu_kosul_ort:+.1f} ({int(t.en_kotu_kosul)})".replace("-", "−"),
                     "Worst condition, frozen model (%)": f"{an.en_kotu_kosul_ort:+.1f} ({int(an.en_kotu_kosul)})".replace("-", "−")})
        for mm, r in [("TEK", t), ("ANA", an)]:
            m7.ekle(f"{olcu} q={q} {mm} RMSE", float(r.rmse), guc_yol, f"olcum=ham, parameter_id=hepsi, olcu={olcu}, q={q}, model={r.model}")
T7 = pd.DataFrame(rows)
T7.to_csv(os.path.join(cikti, "EkTabloS7.csv"), index=False)
M = pd.read_csv(mutlak_yol)
m30 = M[np.isclose(M.q, 0.3)].set_index("model")
not7 = (f"Absolute example at 30% fade, per cell (full WLTC, 50% SOC): heat {m30.loc['ANA_B2', 'isi_mW_tam']:.1f} mW, "
        f"RMSE-equivalent error {m30.loc['ANA_B2', 'isi_hata_mW_tam_RMSE']:.2f} mW (B2) vs "
        f"{m30.loc['TEK_EGRI_fED', 'isi_hata_mW_tam_RMSE']:.2f} mW (single curve); 10 s power "
        f"{m30.loc['ANA_B2', 'guc10s_W']:.1f} W, error {m30.loc['ANA_B2', 'guc_hata_W_RMSE']:.1f} W vs "
        f"{m30.loc['TEK_EGRI_fED', 'guc_hata_W_RMSE']:.1f} W.")
for c in ["isi_mW_tam", "isi_hata_mW_tam_RMSE", "guc10s_W", "guc_hata_W_RMSE"]:
    for mm in ["ANA_B2", "TEK_EGRI_fED"]:
        m7.ekle(f"mutlak q=0.3 {mm} {c}", float(m30.loc[mm, c]), mutlak_yol, f"q=0.3, model={mm}, {c}")
O.md_tablo(T7, os.path.join(cikti, "EkTabloS7.md"), ondalik={c: 2 for c in T7.columns}, notlar=[
    ": Table S7. Error of the predicted resistance translated to WLTC heat generation (∝ R(1 s)) and 10 s power "
    "capability (∝ 1/R(10 s), with the R(10 s) variant of the model). Errors are relative errors of the predicted quantity in %, "
    "R_pred/R_meas − 1 for heat and R_meas/R_pred − 1 for power, on the WLTC cells that reached fade level x (linear interpolation "
    "between CUs), with resistances not corrected for temperature (08-Uctan-uca-sinama). Worst condition: mean error of the WLTC "
    "condition with the largest absolute mean error (condition number in parentheses). " + not7])
m7.yaz(cikti)

# ---------------- S8
E = pd.read_csv(eoc_yol)
IKIZ = {65: 21, 66: 25, 67: 28, 68: 33, 69: 37, 70: 40, 71: 45, 72: 49, 73: 52, 74: 57, 75: 61, 76: 64}
PROF = {2: "full WLTC", 3: "full WLTC", 4: "extra-high part only"}
Ei = E.set_index("parameter_id")
rows = []
m8 = O.Manifest("EkS8", __file__, [eoc_yol])
for p, t in IKIZ.items():
    w, c = Ei.loc[p], Ei.loc[t]
    assert w["T"] == c["T"] and abs(w.chg - c.chg) < 1e-6 and w.soc_max == c.soc_max, p
    rows.append({"WLTC cond.": p, "T (°C)": int(w["T"]), "Profile": PROF[int(w.age_profile)],
                 "Charge (C)": w.chg, "Nominal SOC window (%)": f"{int(w.soc_min)}–{int(w.soc_max)}",
                 "End-of-charge SOC, WLTC / twin (%)": f"{w.sarj_sonu_soc:.1f} / {c.sarj_sonu_soc:.1f}",
                 "Lower SOC, WLTC / twin (%)": f"{w.alt_soc:.1f} / {c.alt_soc:.1f}",
                 "Twin cycling cond.": t})
    m8.ekle(f"WLTC {p} alt SOC", float(w.alt_soc), eoc_yol, f"parameter_id={p}, alt_soc")
    m8.ekle(f"ikiz {t} alt SOC", float(c.alt_soc), eoc_yol, f"parameter_id={t}, alt_soc")
T8 = pd.DataFrame(rows)
T8.to_csv(os.path.join(cikti, "EkTabloS8.csv"), index=False)
wl = E[E.parameter_id.isin(list(IKIZ))].alt_soc
m8.ekle("WLTC alt SOC aralığı", f"{wl.min():.2f}–{wl.max():.2f}", eoc_yol, "WLTC koşulları, alt_soc min–max")
O.md_tablo(T8, os.path.join(cikti, "EkTabloS8.md"), ondalik={"Charge (C)": 2}, notlar=[
    ": Table S8. WLTC conditions and their twin constant-current cycling conditions (same temperature, charge rate "
    "and upper SOC limit). SOC from the relaxed OCV after each charge and before each charge (median per condition; "
    "08-Uctan-uca-sinama/cikti/wltc_kosul_eoc.csv). The nominal lower limit of 10% is a voltage cut-off (3.249 V) for cycling but a "
    "stop rule (estimated SOC before the next profile < 10%) for WLTC, so WLTC cells reach a lower SOC; the frozen "
    "model is unaffected because its depth-of-discharge term is ≈ 0 (β_D = 0.006)."])
m8.yaz(cikti)
print("S5/S7/S8 tamam; WLTC alt SOC", f"{wl.min():.2f}–{wl.max():.2f}")
