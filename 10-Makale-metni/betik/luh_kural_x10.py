"""Luh tezinin orantili direnc kurali ile olculen R/R0'in x = 0.10'da karsilastirilmasi.
Yalniz egitim hucreleri (parameter_id <= 64); WLTC hucreleri kullanilmaz.
Girdi: kit_cu_R.csv (direnç modeli çalışması veri kopyasi). Cikti: stdout (log)."""
import sys
import numpy as np
import pandas as pd

cu = pd.read_csv(sys.argv[1])
m = cu[(cu.soc == 50) & (cu.parameter_id <= 64)].copy()
assert m.parameter_id.max() <= 64
m = m.sort_values(["hucre", "cu"])
m = m.dropna(subset=["R_1s", "cap_Ah"])
out = []
for h, g in m.groupby("hucre"):
    C0 = g.cap_Ah.iloc[0]; R0 = g.R_1s.iloc[0]
    x = 1 - g.cap_Ah.values / C0
    rr = g.R_1s.values / R0
    q = 0.10
    idx = np.where(x >= q)[0]
    if len(idx) == 0 or idx[0] == 0:
        continue
    i = idx[0]
    rq = rr[i-1] + (rr[i] - rr[i-1]) * (q - x[i-1]) / (x[i] - x[i-1])
    luh = (0.05 + 0.1 * (1 - C0 * (1 - q) / 3)) / (0.05 + 0.1 * (1 - C0 / 3))
    out.append((h, int(g.parameter_id.iloc[0]), C0, rq, luh))
d = pd.DataFrame(out, columns=["hucre", "pid", "C0", "RR0_olcum", "RR0_luh"])
k = d.groupby("pid")[["RR0_olcum", "RR0_luh"]].mean()
print(f"egitim hucresi x>=0.10'a ulasan: {len(d)}; kosul: {len(k)}")
print(f"olculen R/R0-1 (x=0.10), hucre ortalamasi: {100*(d.RR0_olcum.mean()-1):.1f} %; ortanca {100*(d.RR0_olcum.median()-1):.1f} %")
print(f"olculen R/R0-1 (x=0.10), kosul ortalamalarinin ortalamasi: {100*(k.RR0_olcum.mean()-1):.1f} %; aralik {100*(k.RR0_olcum.min()-1):.1f} .. {100*(k.RR0_olcum.max()-1):.1f} %")
print(f"Luh kurali R/R0-1 (x=0.10, hucrenin C0'i): ortalama {100*(d.RR0_luh.mean()-1):.1f} %; aralik {100*(d.RR0_luh.min()-1):.1f} .. {100*(d.RR0_luh.max()-1):.1f} %")
