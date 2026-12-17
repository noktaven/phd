# Uçtan uca sınama E1 (PLAN Bölüm 4, 18. nokta = T6): kapasite ölçümünün direnç payı. Hiçbir model uydurulmaz.
# 1) Ham CU kaydında boşaltımda CV evresi var mı (EOC: kesme akımı, süre fazlası, gevşemiş OCV).
# 2) Uçlardaki dV/dQ: veri sahibinin SoC[OCV] tablosunun izi (EOC'deki ocv_est / soc_est çiftleri).
# 3) Uçlardaki ΔR: %10 ve %90 SOC darbeleri (R_10s, R_1s), x = 0,10/0,20/0,30'da, tür başına.
# 4) δx_R = I_kesme·ΔR / (dV/dQ) / C0 (alt uç; üst uç ayrıca), CV'siz varsayımla (1 A) karşılaştırma.
# 5) Veriyle sınama: veri sahibinin 0 A'ya uzattığı kapasite (cap_aged_est) ile ölçülen arasındaki farkın yaşlanmayla değişimi.
# 6) R–x ilişkisini ne kadar "sıkılaştırdığı": eşit x'te koşul ortalamalarının yapay kayması / σb.
# Kullanım: python g6_e1_kapasite_direnc.py <eoc_cu.csv> <eoc_lut.csv> <kit_cu_R.csv> <kit_kosul.csv> <dondurulmus.json> <cikti>
import os
import sys
import json
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import g6_yardimci as Y

QS = (0.10, 0.20, 0.30)
I_CUT = 0.15
I_CC = 1.0
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)


def seviye_tablo(m, xcol, cols, qs=QS):
    out = []
    for hc, d in m.groupby("hucre"):
        d = d.sort_values("ts")
        xs = np.maximum.accumulate(d[xcol].values)
        r = d.iloc[0]
        for q in qs:
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            w = (q - xs[j - 1]) / (xs[j] - xs[j - 1])
            row = dict(hucre=hc, parameter_id=int(r.parameter_id), tur=r.tur, q=q)
            for c in cols:
                v = d[c].values.astype(float)
                row[c] = v[j - 1] + w * (v[j] - v[j - 1])
            out.append(row)
    return pd.DataFrame(out)


def lut_egim(L, v0, pencere=0.02):
    """SoC[OCV] tablosunun v0 çevresinde eğimi (%/V): |ocv - v0| <= pencere noktalarına doğrusal uydurma."""
    s = L[(L.ocv - v0).abs() <= pencere]
    if len(s) < 20:
        return np.nan, len(s)
    A = np.column_stack([np.ones(len(s)), s.ocv - v0])
    b = np.linalg.lstsq(A, s.soc.values, rcond=None)[0]
    return float(b[1]), len(s)


def main():
    cu_eoc, lut, cuR, ks, js, out = sys.argv[1:7]
    print("G6 E1 başlangıç:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    K = pd.read_csv(ks)
    C = pd.read_csv(cu_eoc).merge(K[["parameter_id", "tur", "T", "chg"]], on="parameter_id")
    C = C.sort_values(["hucre", "timestamp_s"]).reset_index(drop=True)
    C["ts"] = C.timestamp_s
    C["cap"] = C.delta_q_dischg_Ah.abs()
    C["C0"] = C.groupby("hucre").cap.transform("first")
    C["x"] = 1 - C.cap / C.C0
    # --- 1) CV evresi
    C["sure_fazlasi_s"] = C.cyc_duration_s - C.cap * 3600 / I_CC      # CC'de 1 A ile geçecek süreden fazlası = akımın 1 A'nın altında olduğu evre
    C["ocv_son_mV_ustu"] = (C.ocv_est_end_V - 2.5) * 1000
    C["kayip_0A_pay"] = (C.cap_aged_est_Ah - C.cap) / C.cap_aged_est_Ah   # veri sahibinin 0 A'ya uzatmasıyla eklenen pay
    print("\n== 1) CU kapasite boşaltımı (n = %d satır, %d hücre) ==" % (len(C), C.hucre.nunique()))
    print("i_dischg_cutoff_A değerleri:", C.i_dischg_cutoff_A.round(3).value_counts().to_dict(),
          "| i_dischg_min_A:", C.i_dischg_min_A.round(3).value_counts().to_dict(),
          "| v_min_target_V:", C.v_min_target_V.round(3).value_counts().to_dict())
    print("önceki CU şarjı: kesme", C.chg_i_cut.round(3).value_counts().to_dict(), "| akım", C.chg_i_max.round(3).value_counts().to_dict(),
          "| üst gerilim", C.chg_v_max.round(3).value_counts().to_dict())
    d = C.groupby("tur")[["sure_fazlasi_s", "ocv_son_mV_ustu", "kayip_0A_pay", "soc_est_end", "chg_soc_end"]].describe(percentiles=[.1, .5, .9])
    print(d.T.round(4).to_string())
    print("süre fazlası > 60 s olan satır payı:", round(float((C.sure_fazlasi_s > 60).mean()), 4),
          "| > 0 s:", round(float((C.sure_fazlasi_s > 0).mean()), 4))
    # --- 2) uç eğimleri
    L = pd.read_csv(lut)
    L = L[(L.ocv > 2.45) & (L.ocv < 4.25) & (L.soc > -5) & (L.soc < 105)]
    v_alt = float(C.ocv_est_end_V.median())
    v_ust = float(C.chg_ocv_end.median())
    e_alt, n_alt = lut_egim(L, v_alt)
    e_ust, n_ust = lut_egim(L, v_ust)
    C0n = float(C.groupby("hucre").C0.first().median())
    dvdq_alt = 100.0 / e_alt / C0n          # V/Ah
    dvdq_ust = 100.0 / e_ust / C0n
    print(f"\n== 2) SoC[OCV] tablosunun izi: alt uç OCV ortancası {v_alt:.4f} V (n={n_alt}) eğim {e_alt:.2f} %/V -> dV/dQ = {dvdq_alt:.3f} V/Ah; "
          f"üst uç OCV ortancası {v_ust:.4f} V (n={n_ust}) eğim {e_ust:.2f} %/V -> dV/dQ = {dvdq_ust:.3f} V/Ah (C0 ortancası {C0n:.4f} Ah)")
    for v in (2.55, 2.6, 2.65, 2.7, 2.8, 3.0, 3.3, 4.1, 4.15, 4.18, 4.2):
        e, n = lut_egim(L, v)
        print(f"   OCV {v:.2f} V: eğim {e:.2f} %/V (n={n}) -> dV/dQ {100 / e / C0n if np.isfinite(e) and e > 0 else np.nan:.3f} V/Ah")
    # --- 3) uçlarda ΔR (darbe, %10 ve %90 SOC)
    M = pd.read_csv(cuR).merge(K[["parameter_id", "tur"]], on="parameter_id")
    rows = []
    for soc, rd in ((10, "R_10s"), (10, "R_1s"), (90, "R_10s"), (90, "R_1s"), (50, "R_10s"), (50, "R_1s")):
        m = M[M.soc == soc].dropna(subset=[rd, "cap_Ah"]).sort_values(["hucre", "cu"]).copy()
        g = m.groupby("hucre")
        m["x"] = 1 - m.cap_Ah / g.cap_Ah.transform("first")
        m["dR_mOhm"] = m[rd] - g[rd].transform("first")
        m["R0_mOhm"] = g[rd].transform("first")
        m["ts"] = m.gun
        lv = seviye_tablo(m, "x", ["dR_mOhm"])
        r0 = m.groupby("hucre").R0_mOhm.first()
        lv["R0_mOhm"] = lv.hucre.map(r0)
        lv["soc"], lv["rd"] = soc, rd
        rows.append(lv)
    DR = pd.concat(rows, ignore_index=True)
    print("\n== 3) uçlarda ΔR (mΩ), eşit x'te; tür başına ortanca [p90] ==")
    t = DR.groupby(["soc", "rd", "tur", "q"]).dR_mOhm.agg(["size", "median", lambda s: s.quantile(0.9)]).rename(columns={"<lambda_0>": "p90"})
    print(t.round(2).to_string())
    print("BOL R (mΩ, ortanca):", DR.groupby(["soc", "rd"]).R0_mOhm.median().round(2).to_dict())
    # --- 4) δx_R
    out_rows = []
    for (tur, q), g in DR.groupby(["tur", "q"]):
        a10 = g[(g.soc == 10) & (g.rd == "R_10s")].dR_mOhm
        a90 = g[(g.soc == 90) & (g.rd == "R_10s")].dR_mOhm
        for ad, dR, I, egim, uc in (("alt_CV_0.15A", a10, I_CUT, dvdq_alt, "alt"), ("ust_CV_0.15A", a90, I_CUT, dvdq_ust, "ust"),
                                    ("alt_CVsiz_1A", a10, I_CC, dvdq_alt, "alt")):
            dq = I * (dR / 1000) / egim            # Ah
            dx = dq / C0n * 100                    # yüzde puan
            out_rows.append(dict(tur=tur, q=q, uc=ad, n_hucre=len(dR), dR_mOhm_ortanca=dR.median(), dR_mOhm_p90=dR.quantile(0.9),
                                 akim_A=I, dVdQ_V_Ah=egim, dx_puan_ortanca=dx.median(), dx_puan_p90=dx.quantile(0.9),
                                 dx_pay_x_ortanca=dx.median() / (100 * q)))
    # --- 5) veriyle sınama: 0 A'ya uzatma payının değişimi ve OCV kayması
    C["kayip_0A_pay_d"] = C.kayip_0A_pay - C.groupby("hucre").kayip_0A_pay.transform("first")
    C["ocv_son_d_mV"] = C.ocv_son_mV_ustu - C.groupby("hucre").ocv_son_mV_ustu.transform("first")
    C["chg_ocv_d_mV"] = (C.chg_ocv_end - C.groupby("hucre").chg_ocv_end.transform("first")) * 1000
    C["soc_son_d"] = C.soc_est_end - C.groupby("hucre").soc_est_end.transform("first")
    C["soc_ust_d"] = C.chg_soc_end - C.groupby("hucre").chg_soc_end.transform("first")
    lv = seviye_tablo(C, "x", ["kayip_0A_pay_d", "ocv_son_d_mV", "chg_ocv_d_mV", "soc_son_d", "soc_ust_d"])
    print("\n== 5) veriyle sınama (CU boşaltımı; ilk CU'ya göre değişim), tür başına ortanca [p10, p90] ==")
    v = lv.groupby(["tur", "q"])[["kayip_0A_pay_d", "ocv_son_d_mV", "chg_ocv_d_mV", "soc_son_d", "soc_ust_d"]].quantile([0.1, 0.5, 0.9]).unstack()
    print(v.round(4).to_string())
    for (tur, q), g in lv.groupby(["tur", "q"]):
        out_rows.append(dict(tur=tur, q=q, uc="veri_0A_uzatma_payi_degisimi", n_hucre=len(g),
                             dx_puan_ortanca=100 * g.kayip_0A_pay_d.median(), dx_puan_p90=100 * g.kayip_0A_pay_d.quantile(0.9),
                             dx_pay_x_ortanca=g.kayip_0A_pay_d.median() / q))
        out_rows.append(dict(tur=tur, q=q, uc="veri_alt_uc_SOC_degisimi", n_hucre=len(g),
                             dx_puan_ortanca=g.soc_son_d.median(), dx_puan_p90=g.soc_son_d.quantile(0.9)))
        out_rows.append(dict(tur=tur, q=q, uc="veri_ust_uc_SOC_degisimi", n_hucre=len(g),
                             dx_puan_ortanca=-g.soc_ust_d.median(), dx_puan_p90=-g.soc_ust_d.quantile(0.1)))
    R = pd.DataFrame(out_rows)
    # --- 6) sıkılaştırma: eşit x'te koşul ortalamasının yapay kayması = s(x)·δx_R; σb ile oran
    D = json.load(open(js, encoding="utf-8"))
    th = D["modeller"]["TEK_EGRI_fED"]["theta"]
    a, s, dd = th[0], np.exp(th[1]), th[2]
    egim_z = {q: a * (1 - np.exp(-q / s)) - dd / 0.01 * np.exp(-q / 0.01) for q in QS}     # dz/dx, tek eğri
    Z = pd.read_csv(os.path.join(out, "zaman_olcegi.csv"))     # T3 çıktısı: çevrim, kendi_R1s_toplam = ln(R/R0), sigma_b
    Z = Z[(Z.kume == "cevrim") & (Z.olcu == "kendi_R1s_toplam")].set_index("q").sigma_b
    sb = {q: float(Z.loc[q]) for q in QS}
    print("\n== 6) sıkılaştırma (çevrim koşulları; alt+üst uç, R_10s; tek eğri eğimi) ==")
    g10 = DR[(DR.soc == 10) & (DR.rd == "R_10s")].set_index(["hucre", "q"]).dR_mOhm
    g90 = DR[(DR.soc == 90) & (DR.rd == "R_10s")].set_index(["hucre", "q"]).dR_mOhm
    tt = pd.concat([g10.rename("a10"), g90.rename("a90")], axis=1).dropna().reset_index()
    tt = tt.merge(DR[["hucre", "parameter_id", "tur"]].drop_duplicates("hucre"), on="hucre")
    tt["dx_R"] = I_CUT * (tt.a10 / 1000) / dvdq_alt / C0n + I_CUT * (tt.a90 / 1000) / dvdq_ust / C0n     # kesir
    for q in QS:
        e = tt[(tt.q == q) & (tt.tur == "cevrim")]
        km = e.groupby("parameter_id").dx_R.mean()
        kay = egim_z[q] * km
        R = pd.concat([R, pd.DataFrame([dict(tur="cevrim", q=q, uc="sikilastirma", n_hucre=len(e), dx_puan_ortanca=100 * e.dx_R.median(),
                                              dx_puan_p90=100 * e.dx_R.quantile(0.9), dz_dx=egim_z[q], z_kayma_kosul_SD=float(kay.std()),
                                              z_kayma_kosul_aralik=float(kay.max() - kay.min()), sigma_b_z=sb[q],
                                              oran_SD_sigma_b=float(kay.std() / sb[q]))])], ignore_index=True)
        print(f"  x={q}: δx_R ortanca {100 * e.dx_R.median():.3f} puan (p90 {100 * e.dx_R.quantile(0.9):.3f}); dz/dx = {egim_z[q]:.3f}; "
              f"koşul ortalamasındaki yapay z kayması SD {kay.std():.5f}, aralık {kay.max() - kay.min():.5f}; σb(z) = {sb[q]} -> oran {kay.std() / sb[q]:.4f}")
    # 6b) veri temelli üst sınırla aynı hesap (0 A uzatma payının değişimi; uçlardaki gevşeme/difüzyon kutuplanması dahil)
    print("\n== 6b) sıkılaştırma, veri temelli üst sınır (kayip_0A_pay_d; çevrim) ==")
    for q in QS:
        e = lv[(lv.q == q) & (lv.tur == "cevrim")]
        km = e.groupby("parameter_id").kayip_0A_pay_d.mean()
        kay = egim_z[q] * km
        R = pd.concat([R, pd.DataFrame([dict(tur="cevrim", q=q, uc="sikilastirma_veri_ust_sinir", n_hucre=len(e),
                                              dx_puan_ortanca=100 * e.kayip_0A_pay_d.median(), dx_puan_p90=100 * e.kayip_0A_pay_d.quantile(0.9),
                                              dz_dx=egim_z[q], z_kayma_kosul_SD=float(kay.std()), z_kayma_kosul_aralik=float(kay.max() - kay.min()),
                                              sigma_b_z=sb[q], oran_SD_sigma_b=float(kay.std() / sb[q]))])], ignore_index=True)
        print(f"  x={q}: δx ortanca {100 * e.kayip_0A_pay_d.median():.3f} puan; koşul ortalamasındaki yapay z kayması SD {kay.std():.5f} "
              f"-> σb oranı {kay.std() / sb[q]:.4f}")
    # 6c) x'i veri sahibinin 0 A kapasitesinden (cap_aged_est) hesaplayınca eşit x'te σb/σw (çevrim, R_1s, %50 SOC)
    M50 = M[(M.soc == 50) & (M.tur == "cevrim")].dropna(subset=["R_1s", "cap_Ah"]).copy()
    M50["_k"] = M50.cap_Ah.round(6)
    CC = C[["hucre", "cap", "cap_aged_est_Ah"]].copy()
    CC["_k"] = CC.cap.round(6)
    M50 = M50.merge(CC[["hucre", "_k", "cap_aged_est_Ah"]].drop_duplicates(["hucre", "_k"]), on=["hucre", "_k"], how="left")
    M50 = M50.sort_values(["hucre", "cu"])
    g = M50.groupby("hucre")
    M50["z"] = np.log(M50.R_1s / g.R_1s.transform("first"))
    M50["x_olc"] = 1 - M50.cap_Ah / g.cap_Ah.transform("first")
    M50["x_0A"] = 1 - M50.cap_aged_est_Ah / g.cap_aged_est_Ah.transform("first")
    M50["ts"] = M50.gun
    print("\n== 6c) x tanımına duyarlılık (çevrim; z = ln R_1s/R0; D1 σ tanımı) ==  eşleşmeyen satır:", int(M50.cap_aged_est_Ah.isna().sum()))
    for xc in ("x_olc", "x_0A"):
        lvz = seviye_tablo(M50.dropna(subset=["cap_aged_est_Ah"]), xc, ["z"])
        for q in QS:
            e = lvz[lvz.q == q]
            e = e[e.groupby("parameter_id").z.transform("size") >= 2]
            sw = np.sqrt(((e.z - e.groupby("parameter_id").z.transform("mean")) ** 2).sum() / (len(e) - e.parameter_id.nunique()))
            sbb = e.groupby("parameter_id").z.mean().std()
            R = pd.concat([R, pd.DataFrame([dict(tur="cevrim", q=q, uc=f"sigma_oran_{xc}", n_hucre=len(e), sigma_w_z=sw, sigma_b_z=sbb,
                                                  oran_SD_sigma_b=sbb / sw, z_ort=float(e.z.mean()))])], ignore_index=True)
            print(f"  {xc}, x={q}: koşul {e.parameter_id.nunique()}, ort z {e.z.mean():.4f}, σw {sw:.4f}, σb {sbb:.4f}, σb/σw {sbb / sw:.3f}")
    R.to_csv(os.path.join(out, "kapasite_direnc_payi.csv"), index=False)
    print("\n== 4) δx_R (yüzde puan; kapasite kaybının dirençten gelen kısmı) ==")
    print(R[["tur", "q", "uc", "n_hucre", "dR_mOhm_ortanca", "dR_mOhm_p90", "akim_A", "dVdQ_V_Ah", "dx_puan_ortanca", "dx_puan_p90", "dx_pay_x_ortanca"]].round(4).to_string(index=False))
    print("\nbitiş:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
