# Denetim: d3_yuk_sayaci_hepsi.csv ve d1_ham_hepsi.csv ozetleri (zamanlama). Kullanim: python d4_ozet.py <denetim klasoru>
import os, sys
import numpy as np, pandas as pd
DEN = sys.argv[1]
Y = []
def yaz(s=""):
    print(s); Y.append(s)
def oz(v, nd=4):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return f"n={len(v)} ortanca={np.median(v):.{nd}f} [%2.5 {np.percentile(v, 2.5):.{nd}f}; %97.5 {np.percentile(v, 97.5):.{nd}f}] enk={v.min():.{nd}f} enb={v.max():.{nd}f}"
Q = pd.read_csv(os.path.join(DEN, "d3_yuk_sayaci_hepsi.csv"), dtype={"deney": str})
yaz("=== yuk sayaci (GITT dosyasinin 'Charge (mA.h)' sutunu), 265 test x ilk 12 darbe ===")
yaz(f"darbe {len(Q)}; test {Q.groupby(['deney', 'hucre', 'set']).ngroups}")
for ad, d in (("butun darbeler (1-12)", Q), ("yalniz 12. darbe", Q[Q.darbe == 12])):
    yaz(f"{ad}:")
    yaz(f"   ilk yuk ornegindeki sayac artisi / darbe akimi (s) [= sayaca gore akimin aktigi sure]: {oz(np.abs(d.sure_ilk_s), 5)}")
    yaz(f"   ardisik iki yuk ornegi arasi sayac artisi / akim (s): {oz(np.abs(d.sure_adim_s), 5)}")
    yaz(f"   son dinlenme ornegi -> ilk yuk ornegi, Time sutununa gore (s): {oz(d.bosluk)}")
    for g, dd in d.groupby(d.ara > 0):
        yaz(f"      {'ara kayitli' if g else 'ara kayitsiz'}: n={len(dd)}; sayaca gore sure {oz(np.abs(dd.sure_ilk_s), 5)}; ara kayitta sayac artisi (mAh) " + (oz(dd.dq_ara_mAh, 6) if g else "-"))
    yaz(f"   Time sutunundan yamuk kuraliyla beklenen artis / gercek sayac artisi: {oz(np.abs(d.yamuk_bosluk_mAh) / np.abs(d.dq_ilk_mAh), 1)}")
    yaz(f"   kayitli darbe suresi (ilk -> son yuk ornegi) - 200 mAh / ortalama akim (s): {oz(d.sure_kayit - d.sure_200mAh)}")
    yaz(f"   sayacla darbe yuku, son yuk ornegine kadar (mAh): {oz(np.abs(d.q_darbe_sayac), 4)}; darbeden sonraki dinlenmeye kadar: {oz(np.abs(d.q_darbe_son), 4)}")
D = pd.read_csv(os.path.join(DEN, "d1_ham_hepsi.csv"), dtype={"deney": str})
D["bozuk"] = (D.deney == "5") & (D.hucre == "A") & (D.set == 4)
ak = D[(D.ara_ornek > 0) & ~D.bozuk].copy()
ak["egim_once"] = ak.egim_t0_mV_ms                       # V/s = mV/ms
ak["dusus_once_mV"] = (ak.V_onceki - ak.V_ilk) * 1e3    # ara kayit -> t0 (2 ms)
ak["dusus_sonra_mV"] = (ak.V_ilk - ak.V_01) * 1e3       # t0 -> t0 + 0,1 s
ak["dV_ilk_mV"] = (ak.V_dinlenme - ak.V_ilk) * 1e3
yaz()
yaz("=== ara kayit (t0 - 2 ms) ile ilk yuk ornegi arasindaki gerilim degisimi, ara kayitli 215 test (bozuk haric) ===")
yaz(f"ara kayit -> t0 dusus (mV): {oz(ak.dusus_once_mV, 3)}; egim (mV/ms): {oz(ak.egim_once, 3)}")
yaz(f"t0 -> t0 + 0,1 s dusus (mV): {oz(ak.dusus_sonra_mV, 2)}; ortalama egim (mV/ms): {oz(ak.dusus_sonra_mV / 100, 4)}")
yaz(f"egim orani (once / sonraki 0,1 s ortalamasi): {oz(ak.egim_once / (ak.dusus_sonra_mV / 100), 2)}")
yaz(f"iki dususun korelasyonu (2 ms'lik dusus ile sonraki 0,1 s'lik dusus): {np.corrcoef(ak.dusus_once_mV, ak.dusus_sonra_mV)[0, 1]:.3f}; 2 ms'lik dusus ile toplam dusus (V_din - V_ilk) korelasyonu: {np.corrcoef(ak.dusus_once_mV, ak.dV_ilk_mV)[0, 1]:.3f}")
yaz(f"egim sabit kalsaydi 98 ms'de birikecek dususun toplam dususe orani: {oz(ak.egim_once * 98 / ak.dV_ilk_mV, 3)}; orani > 0,5 olan test {int((ak.egim_once * 98 / ak.dV_ilk_mV > 0.5).sum())}")
yaz(f"ln(R_ilk / sakli) ile ara kayit -> t0 egimi korelasyonu: {np.corrcoef(np.log(ak.R_ilk / ak.R_sakli), ak.egim_once)[0, 1]:+.3f}")
yaz(f"(sakli - R_ilk) * I, mV: {oz((ak.R_sakli - ak.R_ilk) * np.abs(ak.I_ilk), 3)}; bunun egime bolumu (ms; sakli degerin ilk ornege gore zaman kaymasi karsiligi): "
    f"{oz(((ak.R_sakli - ak.R_ilk) * np.abs(ak.I_ilk))[ak.egim_once > 0.1] / ak.egim_once[ak.egim_once > 0.1], 2)} (egimi > 0,1 mV/ms olan testler)")
s40 = ak[(ak.deney == "5") & (ak.sicaklik == 40)].sort_values(["set", "hucre"])
yaz("deney 5 / 40 C, ara kayitli testler: set hucre | son dinlenme->t0 (s) | 2 ms'lik dusus (mV) | egim (mV/ms) | sonraki 0,1 s'de dusus (mV) | toplam dusus (mV) | R_ilk | R(t0+0,1 s) | R(t0+1 s) | sakli (mOhm)")
for r in s40.itertuples():
    yaz(f"   {r.set:>2} {r.hucre} | {r.dt_dinlenme:.3f} | {r.dusus_once_mV:.2f} | {r.egim_once:.3f} | {r.dusus_sonra_mV:.2f} | {r.dV_ilk_mV:.2f} | {r.R_ilk * 1e3:.2f} | {r.R_01 * 1e3:.2f} | {r.R_1 * 1e3:.2f} | {r.R_sakli * 1e3:.2f}")
yaz()
yaz("=== zamana duyarlilik: 0,1 s ve 1 s noktalarinda komsu orneklerle fark (bozuk haric 264 test) ===")
N = D[~D.bozuk]
I = np.abs(N.I_ilk) / 1000.0
yaz(f"[R(t0+0,2 s) - R(t0+0,1 s)] / R(t0+0,1 s): {oz(((N.V_01 - N.V_p2) / I) / N.R_01)}")
g = N[(N.deney == '5') & (N.sicaklik == 40)]
yaz(f"   deney 5 / 40 C: {oz(((g.V_01 - g.V_p2) / (np.abs(g.I_ilk) / 1000.0)) / g.R_01)}")
open(os.path.join(DEN, "d4_ozet.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
