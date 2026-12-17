"""Veri kalitesi denetimi - adim 11: isletmesi durdurulup (veri sahibinin durum tablosu: bitis tarihi) son CU icin yeniden baglanan hucrelerde
bosta gecen surenin son CU direncine etkisi (geri donen etki ipucu). Son aralik ln R artisi, bir onceki araliktaki
gunluk hizla ongorulen artistan ne kadar sapiyor? Kullanim: python g3_11_bekleme.py <cikti_klasoru>"""
import sys, os, numpy as np, pandas as pd
od = sys.argv[1]
f = pd.read_csv(os.path.join(od, "g3_sahip_durum_tablosu.csv"))
R = pd.read_csv(os.path.join(od, "g3_direnc_tablosu.csv"))
M = R[R.soc_nom == 50].sort_values(["hucre", "cu"])
f = f[f.bitis_tarihi.str.match(r"\d{4}-")].copy()
f["bitis_ts"] = (pd.to_datetime(f.bitis_tarihi) - pd.Timestamp("1970-01-01")).dt.total_seconds()
rows = []
for _, r in f.iterrows():
    d = M[M.hucre == r.hucre]
    if len(d) < 3:
        continue
    last, prev, prev2 = d.iloc[-1], d.iloc[-2], d.iloc[-3]
    bos = (last.ts_cap_son - r.bitis_ts) / 86400  # son CU kapasite olcumu - isletme bitisi
    if bos <= 0.5:
        continue  # son CU'dan sonra durmus (bosta kalma yok)
    g_prev = (np.log(prev.R_1s) - np.log(prev2.R_1s)) / (prev.gun - prev2.gun)
    isletme_gun = max(r.bitis_ts / 86400 - prev.ts_cap_son / 86400, 0)
    beklenen = g_prev * isletme_gun
    rows.append(dict(hucre=r.hucre, tur=r.tur, neden=r.neden, manuel=r.manuel, bos_gun=bos, isletme_gun=isletme_gun,
                     dlnR_son=np.log(last.R_1s) - np.log(prev.R_1s), dlnR_beklenen=beklenen,
                     sapma=np.log(last.R_1s) - np.log(prev.R_1s) - beklenen, t_son=last.t_avg))
x = pd.DataFrame(rows)
x.to_csv(os.path.join(od, "g3_bekleme_son_cu.csv"), index=False)
L = [f"isletme durduktan sonra bosta bekleyip son CU'da olculen hucre: {len(x)}",
     f"bos gun ortanca={x.bos_gun.median():.1f} (p10={x.bos_gun.quantile(.1):.1f}, p90={x.bos_gun.quantile(.9):.1f})",
     f"son aralik ln R_1s artisi - (onceki hizla isletme suresince beklenen): ortanca={100*x.sapma.median():.2f} %, "
     f"negatif olan {int((x.sapma<0).sum())}/{len(x)}",
     f"bos gun > 7 olanlarda ortanca sapma={100*x[x.bos_gun>7].sapma.median():.2f} % (n={int((x.bos_gun>7).sum())}); <=7: {100*x[x.bos_gun<=7].sapma.median():.2f} % (n={int((x.bos_gun<=7).sum())})",
     f"bos gun ile sapma Spearman: {x[['bos_gun','sapma']].corr(method='spearman').iloc[0,1]:.3f}"]
open(os.path.join(od, "g3_bekleme_log.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
