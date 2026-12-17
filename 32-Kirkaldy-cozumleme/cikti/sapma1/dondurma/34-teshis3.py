"""Calistirmadan SONRA teshis 3 (sapma denetimi, bulgu 1): ilk kuralla direnci gecersiz (R <= 0 ya da sonlu degil)
cikan darbeler. Liste (test, darbe, kayit bicimi, sure), her biri icin darbenin suresi ve dusuk gerilim bilgisi,
duzeltilmis kuralla tanimli olup olmayacagi (yalniz evet/hayir), teshis2'de paydasi 0 olan darbe sayisi ve
deney 5 hucre A RPT4'un 11. ve 12. darbelerinin ham ornekleri.
Kullanim: python teshis3.py <veri klasoru> <cikti.txt>   (ilk kod: betik/, duzeltilmis kod: betik/sapma1/)"""
import importlib.util, os, sys
import numpy as np
BURA = os.path.dirname(os.path.abspath(__file__))


def yukle(ad, yol):
    s = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


kv0 = yukle("kv0", os.path.join(BURA, "..", "..", "betik", "kirk_veri.py"))
kv1 = yukle("kv1", os.path.join(BURA, "..", "..", "betik", "sapma1", "kirk_veri.py"))
veri, cikti = sys.argv[1:3]
env = kv0.envanter(veri)
Y, payda0, n_liste = [], 0, 0
ham = {}
for (e, c, r), uy in sorted(env["gitt"].items()):
    t, v, i, s, _ = kv0.gitt_oku(env["zip"][e], uy)
    o0 = kv0.test_cozumle(t, v, i, s, 4865.0)
    o1 = kv1.test_cozumle(t, v, i, s, 4865.0)
    d = kv0.darbe_bul(t, i)
    for k, (a, b) in enumerate(d["darbeler"]):
        if v[a] - v[a - 2] == 0:
            payda0 += 1
        sureler = [ad for ad in kv0.TAU if o0["Rneden"][ad][k] == "R_gecersiz"]
        if not sureler:
            continue
        n_liste += 1
        son = b if b < len(t) else b - 1
        bicim = "gecis kayitli" if (t[a] - t[a - 1]) < 0.05 else "gecis kayitsiz"
        yeni = {ad: ("tanimli" if np.isfinite(o1["R"][ad][k]) else str(o1["Rneden"][ad][k])) for ad in kv0.TAU}
        Y.append(f"deney {e} hucre {c} RPT{r} darbe {k + 1}: {bicim}; ilk kuralla gecersiz: {', '.join(sureler)}; "
                 f"darbe suresi {t[son] - t[a]:.1f} s, ornek {b - a}; darbe icinde en dusuk gerilim {np.nanmin(v[a:b]):.3f} V; "
                 f"dinlenme ornegi (a-1) gerilimi {v[a - 1]:.4f}, a-2 {v[a - 2]:.4f}, ilk darbe ornegi {v[a]:.4f} V; "
                 f"duzeltilmis kuralla: " + ", ".join(f"{ad} {yeni[ad]}" for ad in kv0.TAU))
    if (e, c, r) == ("5", "A", 4):
        for darbe in (11, 12, 13):
            a, b = d["darbeler"][darbe - 1]
            ham[darbe] = [f"  j={j - a:+d}  t-t0={t[j] - t[a]:+.4f} s  V={v[j]:.4f}  I={i[j]:.1f} mA" for j in list(range(max(a - 5, 0), a + 13)) + list(range(a + 98, a + 103))]
bas = [f"ilk kuralla direnci gecersiz cikan darbe (en az bir surede): {n_liste}",
       f"teshis2'nin oran istatistiginde paydasi 0 olan (V[a] = V[a-2]) darbe: {payda0}", ""]
son = ["", "== deney 5 hucre A RPT4, ham ornekler (darbe 11, 12, 13; ilk 13 ornek ve 10 s cevresi)"]
for darbe, sat in ham.items():
    son.append(f"-- darbe {darbe}")
    son += sat
open(cikti, "w", encoding="utf-8", newline="\n").write("\n".join(bas + Y + son) + "\n")
print("\n".join(bas + Y + son))
