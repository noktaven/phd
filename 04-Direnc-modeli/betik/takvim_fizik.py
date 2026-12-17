# Direnç modeli: takvim dayanağı, fiziksel yorum için koşul etkileri, şekil çalışması için eğri verileri.
# Uydurma yok; dondurulmuş parametreler okunur (WLTC sınamasından sonra çalıştırıldı; WLTC verisi yalnız şekil verisine yazılır).
# Kullanım: python takvim_fizik.py <kit_cu_R.csv> <kit_kosul.csv> <cikti_klasoru> <dondurulmus_json> <takvimsiz_json>
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O

cu, ks, out, js, jst = sys.argv[1:6]
D = json.load(open(js, encoding="utf-8"))
DT = json.load(open(jst, encoding="utf-8"))
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)


def mk(rec):
    return O.Model(rec["model"], rec["aile"], f=rec["f"], g=rec["g"], k=rec["k"], opt=rec["opt"])


ANA, D2 = D["modeller"]["ANA_B2"], D["modeller"]["D2f_iki_yol"]
m = O.yukle(cu, ks, egitim=True)
P = O.uydurma_noktalari(m)

# ---------------------------------------------------------------- 1. takvim dayanağı
print("== 1. Takvim dayanağı ==")
son = m.groupby("hucre").agg(pid=("parameter_id", "first"), tur=("tur", "first"), T=("T", "first"), soc=("age_soc", "first"), xmax=("x", "max"))
kos = son.groupby("pid").agg(tur=("tur", "first"), T=("T", "first"), soc=("soc", "first"), xmax_min=("xmax", "min"), xmax_ort=("xmax", "mean"))
tk = kos[kos.tur == "takvim"]
for q in (0.05, 0.10, 0.15, 0.20):
    print(f"takvim koşulu: 3 kopyası da x>={q:.2f}: {(tk.xmax_min >= q).sum()} / 16; en az bir kopya: {(son[son.tur=='takvim'].groupby('pid').xmax.max() >= q).sum()}")
print(tk.round(3).to_string())
P["dilim"] = [O.dilim_ad(x) for x in P.x]
tab = pd.crosstab(P.dilim, P.tur)
print("\nuydurma noktası, dilim × tür:\n", tab.to_string())
tk.to_csv(os.path.join(out, "takvim_dayanak.csv"))
tab.to_csv(os.path.join(out, "takvim_nokta_dilim.csv"))

# takvimsiz uydurma: parametre karşılaştırması ve takvim hücrelerine aktarım (çevrimden takvime)
print("\n== takvimli / takvimsiz parametreler (ANA_B2) ==")
pa, pt = D["modeller"]["ANA_B2"]["yorum"], DT["modeller"]["ANA_B2"]["yorum"]
cmp_ = pd.DataFrame({"takvimli": pa, "takvimsiz": pt})
if "boot_GA95" in D["modeller"]["ANA_B2"]:
    cmp_["GA95_takvimli"] = [str(np.round(D["modeller"]["ANA_B2"]["boot_GA95"][k], 3)) for k in cmp_.index]
print(cmp_.round(4).to_string())
cmp_.to_csv(os.path.join(out, "takvimsiz_parametre.csv"))
Pt = P[P.tur == "takvim"]
for et, DD in (("takvimli", D), ("takvimsiz (çevrimden takvime aktarım)", DT)):
    zt = O.tahmin_df(mk(DD["modeller"]["ANA_B2"]), DD["modeller"]["ANA_B2"]["theta"], Pt)
    z1 = O.tahmin_df(mk(DD["modeller"]["TEK_EGRI_fED"]), DD["modeller"]["TEK_EGRI_fED"]["theta"], Pt)
    e, e1 = Pt.z.values - zt, Pt.z.values - z1
    msk = Pt.x.values > 0.05
    print(f"takvim noktalarında hata, {et}: ANA {O.rmse_pct(e):.2f} (x>%5: {O.rmse_pct(e[msk]):.2f}); tek eğri {O.rmse_pct(e1):.2f} (x>%5: {O.rmse_pct(e1[msk]):.2f}); n={len(Pt)}, x>%5 n={msk.sum()}")

# ---------------------------------------------------------------- 2. koşul etkileri (fiziksel yorum)
print("\n== 2. Koşul etkisi: x=0,25'te R/R0 (model) ==")
rows = []
for T in (0, 10, 25, 40):
    for chg in (0.33, 1.0, 1.67):
        for h in (0, 1):
            d = pd.DataFrame(dict(x=[0.25], T=[T], u=[1000 * (1 / O.TREF - 1 / (T + 273.15))], chg_=[chg], dch_=[1.0], h100=[float(h)], d0=[0.0], cal=[0.0]))
            r = dict(T=T, chg=chg, soc_ust_100=h)
            for ad, rec in (("ANA_B2", ANA), ("D2f", D2), ("B3_uc", D["modeller"]["B3_uc"])):
                r[f"RR0_{ad}"] = float(np.exp(O.tahmin_df(mk(rec), rec["theta"], d))[0])
            # D2f kaplama payı
            y = D2["yorum"]
            rB = y["w_B"] * chg * np.exp(-y["E_eff_1000K"] * d.u.values[0])
            r["D2f_kaplama_payi"] = float(rB / (1 + rB))
            rows.append(r)
G = pd.DataFrame(rows)
print(G.round(3).to_string(index=False))
G.to_csv(os.path.join(out, "kosul_etkisi_x25_model.csv"), index=False)
f25 = float(np.exp(O.tahmin_df(mk(D["modeller"]["TEK_EGRI_fED"]), D["modeller"]["TEK_EGRI_fED"]["theta"], pd.DataFrame(dict(x=[0.25], u=[0.], chg_=[0.], dch_=[0.], h100=[0.], d0=[0.], cal=[0.]))))[0])
print("tek eğri x=0,25: R/R0 =", round(f25, 3))

# çarpanlar (ANA_B2): her etkenin exp(beta·Δ)
b = ANA["yorum"]; ga = D["modeller"]["ANA_B2"].get("boot_GA95", {})
u0, u40 = 1000 * (1 / O.TREF - 1 / 273.15), 1000 * (1 / O.TREF - 1 / 313.15)
carp = [("0 °C'ye karşı 25 °C (u: %.3f)" % u0, "beta_u", u0), ("40 °C'ye karşı 25 °C (u: %.3f)" % u40, "beta_u", u40),
        ("şarj 1,67 C'ye karşı 0,33 C", "beta_chg_", 1.34), ("üst SOC %100'e karşı %90", "beta_h100", 1.0), ("%0'a derin boşaltım", "beta_d0", 1.0)]
print("\nANA_B2 çarpanları (z'ye exp(beta·Δ); eşit kayıpta ln(R/R0)'ın oranı):")
cr = []
for ad, k, dv in carp:
    v = np.exp(b[k] * dv)
    lo, hi = (np.exp(np.array(ga[k]) * dv) if k in ga else (np.nan, np.nan))
    lo, hi = min(lo, hi), max(lo, hi)
    cr.append(dict(etken=ad, carpan=v, GA_alt=lo, GA_ust=hi))
CR = pd.DataFrame(cr); print(CR.round(3).to_string(index=False)); CR.to_csv(os.path.join(out, "ana_carpanlar.csv"), index=False)

# ampirik: eğitim koşullarının x=0,25'teki kopya ortalaması ve kopya SH; model artığı
L = O.seviyeler(m)
L25 = L[L.q == 0.25].copy()
L25["z_ana"] = O.tahmin_df(mk(ANA), ANA["theta"], L25)
L25["z_d2"] = O.tahmin_df(mk(D2), D2["theta"], L25)
E = L25.groupby("parameter_id").agg(tur=("tur", "first"), T=("T", "first"), soc=("soc_min", "first"), soc_max=("soc_max", "first"), chg=("chg", "first"),
                                    dch=("dch", "first"), n=("z", "size"), RR0=("z", lambda s: float(np.exp(s.mean()))),
                                    kopya_sh=("z", lambda s: float(s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 1 else np.nan),
                                    artik_ana=("z", "mean"), z_ana=("z_ana", "mean"), z_d2=("z_d2", "mean"))
E["artik_ana"] = E.artik_ana - E.z_ana
E["artik_d2"] = E.RR0.apply(np.log) - E.z_d2
print("\n== eğitim, x=0,25: koşul ortalaması R/R0, model artığı (ln) ==")
print(E.round(3).to_string())
E.to_csv(os.path.join(out, "egitim_x25_kosul.csv"))
cv = E[E.tur == "cevrim"]
print("\nçevrim, x=0,25 R/R0 (ampirik) T × chg:\n", cv.pivot_table(index="T", columns="chg", values="RR0").round(3).to_string())
print("çevrim, x=0,25 ANA artığı (ln) T × chg:\n", cv.pivot_table(index="T", columns="chg", values="artik_ana").round(3).to_string())
print("çevrim, x=0,25 D2f artığı (ln) T × chg:\n", cv.pivot_table(index="T", columns="chg", values="artik_d2").round(3).to_string())
print("çevrim, x=0,25 R/R0 T × SOC penceresi:\n", cv.pivot_table(index="T", columns=["soc", "soc_max"], values="RR0").round(3).to_string())

# ---------------------------------------------------------------- 3. şekil çalışması için eğri verileri
K = pd.read_csv(ks)
K = O.kovaryat(K.assign(tur=K.tur))
xs = np.round(np.arange(0, 0.5001, 0.005), 3)
rows = []
for r in K.itertuples():
    d = pd.DataFrame(dict(x=xs, u=r.u, chg_=r.chg_, dch_=r.dch_, h100=r.h100, d0=r.d0, cal=r.cal))
    rec = dict(parameter_id=int(r.parameter_id), tur=r.tur, T=r.T, soc_min=r.soc_min, soc_max=r.soc_max, chg=r.chg, dch=r.dch)
    zz = {ad: O.tahmin_df(mk(D["modeller"][ad]), D["modeller"][ad]["theta"], d) for ad in ("ANA_B2", "D2f_iki_yol", "TEK_EGRI_fED", "B3_uc")}
    us = np.log(1 + D["us_yasasi"]["a"] * xs ** D["us_yasasi"]["b"])
    for i, x in enumerate(xs):
        rows.append({**rec, "x": x, **{f"RR0_{k}": float(np.exp(v[i])) for k, v in zz.items()}, "RR0_US_YASASI": float(np.exp(us[i])),
                     "RR0_LUH_C0_2p94": float((0.05 + 0.1 * (1 - 2.94 * (1 - x) / 3)) / (0.05 + 0.1 * (1 - 2.94 / 3)))})
pd.DataFrame(rows).to_csv(os.path.join(out, "sekil_model_egrileri.csv"), index=False)
mt = O.yukle(cu, ks, egitim=True)
mw = O.yukle(cu, ks, egitim=False)
pd.concat([mt, mw])[["hucre", "parameter_id", "tur", "T", "soc_min", "soc_max", "chg", "dch", "cu", "gun", "efc", "x", "z"]].assign(RR0=lambda d: np.exp(d.z)).to_csv(
    os.path.join(out, "sekil_gozlem_noktalari.csv"), index=False)
print("\nşekil verileri yazıldı: sekil_model_egrileri.csv, sekil_gozlem_noktalari.csv")
