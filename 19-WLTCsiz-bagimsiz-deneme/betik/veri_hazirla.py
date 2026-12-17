# WLTC'siz egitim verisi ve WLTC tasarim satirlarini (olcum yok) ayirir.
# Kullanim: python veri_hazirla.py <kit_cu_R.csv> <kit_kosul.csv> <cikis_klasoru>
import sys, pandas as pd
cu, ko, out = sys.argv[1], sys.argv[2], sys.argv[3]
d = pd.read_csv(cu); k = pd.read_csv(ko)
e = d[d.parameter_id <= 64]; ke = k[k.parameter_id <= 64]
assert e.parameter_id.max() <= 64 and ke.parameter_id.max() <= 64
assert (ke.tur != "WLTC").all()
t = k[k.parameter_id >= 65]
assert len(t) == 12 and (t.tur == "WLTC").all()
e.to_csv(f"{out}/kit_cu_R_egitim.csv", index=False)
ke.to_csv(f"{out}/kit_kosul_egitim.csv", index=False)
t.to_csv(f"{out}/sinama_tasarimi.csv", index=False)
print("egitim satir", len(e), "hucre", e.hucre.nunique(), "kosul", ke.parameter_id.nunique())
print("sinama tasarimi kosul", len(t), "(olcum satiri yok)")
print("kaynak satir", len(d), "atilan (WLTC) satir", len(d) - len(e))
