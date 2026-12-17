# Uçtan uca sınama E2 (T7, Kararlar 23. nokta): WLTC koşul değişkenleri sabit testlerdeki tanımla aynı yoldan mı hesaplanıyor?
# Ham kayıt: düzenli işletim EOC satırları (cyc_condition = 1), çevrim (17-64) ve WLTC (65-76) hücreleri.
# Profil: WLTP_Class_3b_cycle_power_profile.xlsx ('fixed' sayfası, hücre gücü W, 1 s adım) -> akım (C oranı, 3,0 Ah anma).
# Hiçbir model uydurulmaz. Kullanım: python g6_e2_wltc_kosul.py <eoc_duzenli.csv.gz> <kit_kosul.csv> <wltp.xlsx> <cikti>
import os
import sys
import datetime

import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
pd.set_option("display.width", 260)
pd.set_option("display.max_columns", 40)
CN = 3.0     # anma kapasitesi (Ah): Sci Data Tablo 3 "cell capacity 3 Ah"; C oranı bu tabana göre


def kosul_ozet(U, K):
    rows = []
    for (pid, hc), d in U.groupby(["parameter_id", "hucre"]):
        d = d.sort_values("timestamp_s").reset_index(drop=True)
        ch = d[d.cyc_charged == 1]
        dc = d[d.cyc_charged == 0]
        # alt SOC: her şarjdan hemen önceki boşaltım satırının soc_est_end'i
        once = []
        for i in ch.index:
            if i > 0 and d.loc[i - 1, "cyc_charged"] == 0:
                once.append(d.loc[i - 1, "soc_est_end"])
        # boşaltım koşusu başına
        dcg = dc[(dc.cyc_duration_s > 100)]
        tur = K.loc[K.parameter_id == pid, "tur"].iloc[0]
        rows.append(dict(
            parameter_id=pid, hucre=hc, tur=tur, n_sarj=len(ch), n_bosaltim=len(dc),
            sarj_I_ayar_A=ch.i_chg_max_A.median(), sarj_V_ust=ch.v_max_target_V.median(), sarj_I_kesme=ch.i_chg_cutoff_A.median(),
            sarj_ort_akim_C=(ch.delta_q_chg_Ah / (ch.cyc_duration_s / 3600) / CN).median(),
            sarj_sonu_soc=ch.soc_est_end.median(), sarj_sonu_soc_p10=ch.soc_est_end.quantile(0.1),
            alt_soc=np.median(once) if once else np.nan, alt_soc_p90=np.quantile(once, 0.9) if once else np.nan,
            bos_V_alt=dc.v_min_target_V.median(), bos_I_ayar_A=dc.i_dischg_min_A.median(), bos_I_kesme=dc.i_dischg_cutoff_A.median(),
            kosu_sure_s=dcg.cyc_duration_s.median(),
            kosu_q_bos_Ah=dcg.delta_q_dischg_Ah.abs().median(), kosu_q_geri_Ah=dcg.delta_q_chg_Ah.median(),
            dch_tanim_kit=(-dcg[dcg.cyc_duration_s.between(100, 2000)].delta_q_dischg_Ah /
                           (dcg[dcg.cyc_duration_s.between(100, 2000)].cyc_duration_s / 3600) / CN).median(),
            dch_bos_sure=(dcg.delta_q_dischg_Ah.abs() / (dcg.cyc_duration_s / 3600) / CN).median(),
            dch_net=(-(dcg.delta_q_Ah) / (dcg.cyc_duration_s / 3600) / CN).median(),
            kosu_per_sarj=len(dc) / max(len(ch), 1)))
    return pd.DataFrame(rows)


def akim(P_W, ocv, R):
    """Hücre gücünden akım (A; + boşaltım). Boşaltım: P = I(OCV - I R); şarj (geri kazanım): |P| = I(OCV + I R)."""
    P = np.asarray(P_W, float)
    I = np.zeros_like(P)
    dis = P < 0
    pd_ = -P[dis]
    I[dis] = (ocv - np.sqrt(np.maximum(ocv ** 2 - 4 * R * pd_, 0))) / (2 * R)
    pc = P[~dis]
    I[~dis] = -(-ocv + np.sqrt(ocv ** 2 + 4 * R * pc)) / (2 * R)
    return I


def main():
    du, ks, xl, out = sys.argv[1:5]
    print("G6 E2 başlangıç:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    K = pd.read_csv(ks)
    U = pd.read_csv(du)
    U = U[U.parameter_id >= 17]
    H = kosul_ozet(U, K)
    H.to_csv(os.path.join(out, "wltc_kosul_eoc_hucre.csv"), index=False)
    KO = H.groupby("parameter_id").median(numeric_only=True).reset_index().merge(
        K[["parameter_id", "tur", "T", "age_profile", "soc_min", "soc_max", "chg", "dch", "dch_olcum"]], on="parameter_id")
    KO.to_csv(os.path.join(out, "wltc_kosul_eoc.csv"), index=False)
    cols = ["parameter_id", "tur", "T", "age_profile", "soc_min", "soc_max", "chg", "dch", "sarj_I_ayar_A", "sarj_V_ust", "sarj_I_kesme",
            "sarj_ort_akim_C", "sarj_sonu_soc", "alt_soc", "bos_V_alt", "bos_I_ayar_A", "kosu_sure_s", "kosu_q_bos_Ah", "kosu_q_geri_Ah",
            "dch_tanim_kit", "dch_bos_sure", "dch_net", "kosu_per_sarj"]
    print("\n== koşul başına (hücre ortancası), ham EOC düzenli işletim ==")
    print(KO[cols].round(3).to_string(index=False))
    # pencere tanımı karşılaştırması: aynı etiketli çevrim ve WLTC koşulları
    print("\n== pencere etiketine göre ölçülen uçlar (ortanca, koşullar arası en az–en çok) ==")
    KO["etiket"] = KO.tur + " " + KO.soc_min.astype(int).astype(str) + "-" + KO.soc_max.astype(int).astype(str)
    print(KO.groupby("etiket")[["sarj_sonu_soc", "alt_soc"]].agg(["median", "min", "max"]).round(2).to_string())
    print("\n== şarj akımı: ayar (A) ve ortalama (C) ==")
    print(KO.groupby(["tur", "chg"])[["sarj_I_ayar_A", "sarj_ort_akim_C"]].agg(["median", "min", "max"]).round(3).to_string())
    print("\n== boşaltım akımı tanımları (C; 3,0 Ah) ==")
    print(KO.groupby(["tur", "dch" if False else "age_profile"])[["dch", "dch_tanim_kit", "dch_bos_sure", "dch_net"]].agg(["median", "min", "max"]).round(3).to_string())
    cy = KO[KO.tur == "cevrim"]
    print("çevrimde ayar oranı ile EOC ortalaması (|Δq_boş|/süre/3 Ah):")
    print(cy.groupby("dch")[["dch_tanim_kit", "dch_bos_sure"]].agg(["median", "min", "max"]).round(3).to_string())
    # WLTC boşaltım ortalamasının yaşlanmayla değişimi (koşu düzeyi)
    W = U[(U.parameter_id >= 65) & (U.cyc_charged == 0) & U.cyc_duration_s.between(100, 2000)].copy()
    W["dch_kosu"] = -W.delta_q_dischg_Ah / (W.cyc_duration_s / 3600) / CN
    W["donem"] = W.groupby("hucre").timestamp_s.transform(lambda t: pd.qcut(t.rank(method="first"), 3, labels=["ilk_ucte_bir", "orta", "son_ucte_bir"]))
    print("\n== WLTC koşu başına ortalama boşaltım akımı (C), hücre ömrünün üçte birlerine göre (ortanca) ==")
    print(W.pivot_table(index="parameter_id", columns="donem", values="dch_kosu", aggfunc="median", observed=False).round(4).to_string())
    print("1. kopya / bütün kopyalar ortancası farkı (koşul başına):")
    W1 = W.groupby(["parameter_id", "hucre"]).dch_kosu.median().reset_index()
    W1["kopya"] = W1.hucre.str[-1]
    print(W1.pivot_table(index="parameter_id", columns="kopya", values="dch_kosu").round(4).to_string())
    # ------------------------------------------------------------------ WLTP güç profili -> akım
    P = pd.read_excel(xl, sheet_name="fixed")
    print("\nWLTP tablosu:", P.shape, "| bölümler:", P.section.value_counts().to_dict(), "| süre", P.time_s.min(), "-", P.time_s.max(), "s")
    print("hücre gücü (W): en az", round(float(P.cell_power_W.min()), 3), "en çok", round(float(P.cell_power_W.max()), 3),
          "| batarya gücü (kW) en az/en çok", round(float(P.battery_power_kW.min()), 2), round(float(P.battery_power_kW.max()), 2),
          "| mesafe (km)", round(float(P.distance_km.max()), 3))
    e_bat = P.battery_power_kW.sum() / 3600     # kWh, 1 s adım
    print("tam çevrim batarya enerjisi (kWh):", round(float(e_bat), 4), "-> kWh/100 km:", round(float(e_bat / P.distance_km.max() * 100), 2))
    ex = P[P.section.str.strip().str.lower() == "extra high"]
    dist_ex = ex.distance_km.max() - P[P.section.str.strip().str.lower() != "extra high"].distance_km.max()
    print("extra high: satır", len(ex), "| enerji (kWh)", round(float(ex.battery_power_kW.sum() / 3600), 4), "| mesafe (km)", round(float(dist_ex), 3),
          "-> kWh/100 km", round(float(ex.battery_power_kW.sum() / 3600 / dist_ex * 100), 2))
    # Akım: OCV seçenekleri (Sci Data satır 59: 3,3 / 3,736 / 4,089 V ≈ %10 / 50 / 90 SOC), R = BOL R_10s (E1 günlüğü: 38,7 / 29,5 / 26,8 mΩ)
    sen = [("SOC10_3.300V", 3.300, 0.0387), ("SOC50_3.736V", 3.736, 0.0295), ("SOC90_4.089V", 4.089, 0.0268)]
    rows = []
    for bolum, Pp in (("tam_WLTC_1800s", P), ("extra_high", ex)):
        for ad, ocv, R in sen:
            I = akim(Pp.cell_power_W.values, ocv, R)
            dis = I > 0
            rows.append(dict(profil=bolum, senaryo=ad, OCV_V=ocv, R_ohm=R, sure_s=len(I),
                             tepe_bosaltim_A=float(I.max()), tepe_bosaltim_C=float(I.max() / CN),
                             tepe_sarj_A=float(-I.min()), tepe_sarj_C=float(-I.min() / CN),
                             ort_bosaltim_C_kit_tanimi=float(I[dis].sum() / len(I) / CN),       # |Δq_boş| / koşu süresi
                             ort_bosaltim_C_yalniz_bosaltimda=float(I[dis].mean() / CN),
                             ort_net_C=float(I.mean() / CN), rms_A=float(np.sqrt(np.mean(I ** 2))), rms_C=float(np.sqrt(np.mean(I ** 2)) / CN),
                             q_bos_Ah=float(I[dis].sum() / 3600), q_geri_Ah=float(-I[~dis].sum() / 3600),
                             p95_bosaltim_C=float(np.percentile(I[dis], 95) / CN), bosaltim_zaman_payi=float(dis.mean())))
    A = pd.DataFrame(rows)
    A.to_csv(os.path.join(out, "wltc_akim_profili.csv"), index=False)
    print("\n== WLTP hücre gücünden akım (C oranı = A / 3,0 Ah) ==")
    print(A.round(4).to_string(index=False))
    print("\nbitiş:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
