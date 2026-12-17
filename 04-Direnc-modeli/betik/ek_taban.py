# Direnç modeli çalışması ek tabanlar (WLTC sınamasından SONRA eklendi; yalnız karşılaştırma için, model değişikliği değil):
#  - TEK_EGRI_cevrim: aynı f (fED) yalnız çevrim hücrelerinin noktalarına uydurulmuş tek eğri
#  - TEK_EGRI_duzey_ort: eğitim hücrelerinin eşit-x düzeylerindeki z ortalaması (önceki işlerin tabanı; yalnız düzeylerde)
# Kullanım: python ek_taban.py <kit_cu_R.csv> <kit_kosul.csv> <cikti_klasoru> [rd] [soc] [r0] [etiket]
import os
import sys
import json
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import ortak as O

cu, ks, out = sys.argv[1:4]
rd = sys.argv[4] if len(sys.argv) > 4 else "R_1s"
soc = int(sys.argv[5]) if len(sys.argv) > 5 else 50
r0 = sys.argv[6] if len(sys.argv) > 6 else "ilk"
et = sys.argv[7] if len(sys.argv) > 7 else f"{rd}_soc{soc}_{r0}"
m = O.yukle(cu, ks, rd=rd, soc=soc, egitim=True, r0=r0)
assert m.parameter_id.max() <= 64
P = O.uydurma_noktalari(m)
mm = O.Model("A_fED_cevrim", "A", f="fED")
th, _ = O.uydur(mm, P[P.tur == "cevrim"])
L = O.seviyeler(m)
dz = {str(q): float(L[L.q == q].z.mean()) for q in O.QS}
dzc = {str(q): float(L[(L.q == q) & (L.tur == "cevrim")].z.mean()) for q in O.QS}
res = dict(zaman=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), etiket=et,
           TEK_EGRI_cevrim=dict(model="A_fED_cevrim", aile="A", f="fED", g=[], k=[], opt={}, theta=th.tolist(), yorum=mm.yorum(th)),
           duzey_ort=dz, duzey_ort_cevrim=dzc)
with open(os.path.join(out, f"ek_taban_{et}.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
