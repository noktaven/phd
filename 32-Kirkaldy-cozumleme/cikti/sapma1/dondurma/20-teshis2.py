"""Calistirmadan SONRA teshis: 6625 darbenin hepsinde darbeden onceki son iki ornegin zamani ve gerilimi.
Yalniz sayim ve dagilim yazar. Kullanim: python teshis2.py <veri klasoru> <cikti.txt>"""
import os, sys, collections
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "betik"))
import kirk_veri as kv
veri, cikti = sys.argv[1:3]
env = kv.envanter(veri)
g1, g2, oran, duz, test_tur = [], [], [], [], {}
ikinci_akim = 0
for (e, c, r), uy in sorted(env["gitt"].items()):
    t, v, i, s, _ = kv.gitt_oku(env["zip"][e], uy)
    d = kv.darbe_bul(t, i)
    say = 0
    for a, b in d["darbeler"]:
        ga = t[a] - t[a - 1]
        g1.append(ga)
        g2.append(t[a] - t[a - 2])
        if abs(i[a - 2]) > kv.AKIMSIZ_ESIK:
            ikinci_akim += 1
        dv_tam = v[a] - v[a - 2]
        oran.append((v[a - 1] - v[a - 2]) / dv_tam if dv_tam != 0 else np.nan)
        duz.append(abs(v[a - 2] - v[a - 3]))
        say += int(ga < 0.05)
    test_tur[(e, c, r)] = say
g1, g2, oran, duz = map(np.array, (g1, g2, oran, duz))
gec = g1 < 0.05
Y = [f"darbe {len(g1)}; darbeden onceki son ornek t0'a 0,05 s'den yakin (gecis kaydi): {int(gec.sum())}; degil: {int((~gec).sum())}",
     f"gecis kaydi olan darbelerde t0 - t[a-1]: en kucuk {g1[gec].min():.4f}, ortanca {np.median(g1[gec]):.4f}, en buyuk {g1[gec].max():.4f} s",
     f"gecis kaydi olmayan darbelerde t0 - t[a-1]: en kucuk {g1[~gec].min():.4f}, ortanca {np.median(g1[~gec]):.4f}, en buyuk {g1[~gec].max():.4f} s",
     f"gecis kaydi olan darbelerde t0 - t[a-2]: en kucuk {g2[gec].min():.4f}, ortanca {np.median(g2[gec]):.4f}, en buyuk {g2[gec].max():.4f} s",
     f"gecis kaydi olan darbelerde (V[a-1]-V[a-2])/(V[a]-V[a-2]): yuzdelik 0/5/50/95/100 = {np.round(np.nanpercentile(oran[gec], [0, 5, 50, 95, 100]), 3).tolist()}",
     f"gecis kaydi olmayan darbelerde ayni oran: yuzdelik 0/5/50/95/100 = {np.round(np.nanpercentile(oran[~gec], [0, 5, 50, 95, 100]), 4).tolist()}",
     f"|V[a-2]-V[a-3]| (dinlenmenin duzlugu, V): yuzdelik 50/95/100 = {np.round(np.percentile(duz, [50, 95, 100]), 5).tolist()}",
     f"sondan ikinci ornegi akimsiz olmayan darbe: {ikinci_akim}",
     "test basina gecis kaydi olan darbe sayisi (deger: test sayisi): " + str(dict(sorted(collections.Counter(test_tur.values()).items())))]
for e in kv.DENEYLER:
    hc = sorted({c for (ee, c, r) in test_tur if ee == e})
    for c in hc:
        Y.append(f"  deney {e} hucre {c}: " + " ".join(f"RPT{r}:{test_tur[(e, c, r)]}" for (ee, cc, r) in sorted(test_tur) if ee == e and cc == c))
open(cikti, "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
print("\n".join(Y))
