"""Calistirmadan SONRA teshis: iki testte bir darbenin baslangicindaki ham ornekler.
Kullanim: python teshis1.py <veri klasoru> <cikti.txt>"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "betik"))
import kirk_veri as kv
veri, cikti = sys.argv[1:3]
env = kv.envanter(veri)
Y = []
for (e, c, r, darbe) in [("5", "B", 2, 13), ("5", "B", 4, 12), ("1", "J", 0, 13), ("1", "A", 0, 13), ("5", "B", 2, 1), ("5", "B", 4, 1)]:
    t, v, i, s, _ = kv.gitt_oku(env["zip"][e], env["gitt"][(e, c, r)])
    d = kv.darbe_bul(t, i)
    a, b = d["darbeler"][darbe - 1]
    Y.append(f"== deney {e} hucre {c} RPT{r} darbe {darbe}: a={a} b={b} n={len(t)}")
    for j in range(max(a - 6, 0), a + 14):
        Y.append(f"  j={j - a:+d}  t-t0={t[j] - t[a]:+.4f} s  V={v[j]:.4f}  I={i[j]:.1f} mA")
open(cikti, "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
print("\n".join(Y))
