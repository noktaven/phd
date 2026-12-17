# Uçtan uca sınama: İKİZ eklenince öbür modellerin T1 sayılarının değişmediğinin denetimi (önceki çıktı veri\t1_onceki\ ile karşılaştırma).
# Kullanım: python g6_t1_degismezlik.py <onceki_klasor> <cikti_klasoru>
import sys, os
import numpy as np, pandas as pd
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
eski, yeni = sys.argv[1], sys.argv[2]
for fn, anahtar in (("reol_hucre.csv", ["kume", "olcum", "hucre", "model", "esik"]), ("reol_kosul.csv", ["kume", "olcum", "model", "esik", "parameter_id"]),
                    ("reol_ozet.csv", ["kume", "olcum", "esik", "model"]), ("reol_xstar_kosul.csv", ["kume", "parameter_id", "esik", "model"])):
    A = pd.read_csv(os.path.join(eski, fn))
    Bn = pd.read_csv(os.path.join(yeni, fn))
    nb_ikiz = int((Bn.model == "IKIZ").sum())
    Bn = Bn[Bn.model != "IKIZ"]
    ortak = [c for c in A.columns if c in Bn.columns]
    A = A[ortak].sort_values(anahtar).reset_index(drop=True)
    Bn = Bn[ortak].sort_values(anahtar).reset_index(drop=True)
    assert len(A) == len(Bn), (fn, len(A), len(Bn))
    fark = 0
    for c in ortak:
        a, b = A[c], Bn[c]
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            eq = np.isclose(a.astype(float), b.astype(float), rtol=0, atol=1e-12, equal_nan=True)
        else:
            eq = ((a.isna() & b.isna()) | (a.astype(str) == b.astype(str))).values
        if not eq.all():
            fark += int((~eq).sum())
            print(f"  {fn}: sütun {c}: {int((~eq).sum())} farklı satır")
    yeni_sutun = [c for c in pd.read_csv(os.path.join(yeni, fn), nrows=1).columns if c not in A.columns]
    print(f"{fn}: satır {len(A)} (İKİZ dışı), karşılaştırılan sütun {len(ortak)}, farklı hücre {fark}; İKİZ satırı {nb_ikiz}; yeni sütunlar {yeni_sutun}")
