"""Calistirmadan SONRA teshis 4: desarj darbesinde gerilimin darbenin ilk ornegine gore dusmedigi darbeler.
Her sure icin V(t*) >= V(t0) olan darbe sayisi, bulunduklari testler ve darbe numaralari; ayrica darbenin ani gerilim
adiminin (dinlenme ornegi - ilk darbe ornegi; duzeltilmis kuralla) testin kendi ortancasina orani en buyuk testler
(yalniz oran; direnc degeri yazilmaz). Kullanim: python teshis4.py <veri klasoru> <cikti.txt>"""
import importlib.util, os, sys, collections
import numpy as np
BURA = os.path.dirname(os.path.abspath(__file__))
s = importlib.util.spec_from_file_location("kv1", os.path.join(BURA, "..", "..", "betik", "sapma1", "kirk_veri.py"))
kv = importlib.util.module_from_spec(s); s.loader.exec_module(kv)
veri, cikti = sys.argv[1:3]
env = kv.envanter(veri)
say = {ad: collections.defaultdict(list) for ad in kv.TAU}
adim_ort = {}
for (e, c, r), uy in sorted(env["gitt"].items()):
    t, v, i, sic, _ = kv.gitt_oku(env["zip"][e], uy)
    d = kv.darbe_bul(t, i)
    adimlar = []
    for k, (a, b) in enumerate(d["darbeler"]):
        t0 = t[a]
        jd = a - 1
        while jd >= 0 and (t0 - t[jd]) < 0.05:
            jd -= 1
        adimlar.append(v[jd] - v[a])
        for ad, (tau, tol) in kv.TAU.items():
            fark = np.abs(t[a:b] - (t0 + tau))
            j = a + int(np.argmin(fark))
            if fark[j - a] <= tol + 1e-9 and v[j] >= v[a]:
                say[ad][(e, c, r)].append(k + 1)
    adim_ort[(e, c, r)] = float(np.median(adimlar[:15]))
Y = []
for ad in kv.TAU:
    n = sum(len(x) for x in say[ad].values())
    Y.append(f"{ad}: V(t*) >= V(t0) olan darbe {n}; test {len(say[ad])}")
    for (e, c, r), ks in sorted(say[ad].items()):
        Y.append(f"    deney {e} hucre {c} RPT{r}: darbeler {ks}")
# ani adimin (ilk 15 darbenin ortancasi) hucrenin obur testlerine orani
Y.append("")
Y.append("ani gerilim adimi (ilk 15 darbenin ortancasi): testin degerinin, ayni hucrenin obur testlerinin ortancasina orani; en buyuk 8 ve en kucuk 3 test")
oran = {}
for (e, c, r), val in adim_ort.items():
    obur = [x for (ee, cc, rr), x in adim_ort.items() if ee == e and cc == c and rr != r]
    oran[(e, c, r)] = val / float(np.median(obur))
sirali = sorted(oran.items(), key=lambda kv_: -kv_[1])
for (e, c, r), o in sirali[:8] + sirali[-3:]:
    Y.append(f"    deney {e} hucre {c} RPT{r}: oran {o:.2f}")
open(cikti, "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
print("\n".join(Y))
