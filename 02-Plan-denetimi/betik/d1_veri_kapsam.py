# Plan denetimi — betimsel veri denetimi (model uydurma yok): R_1s ile Z_ref'in CU kapsamı, ilk CU zamanı, erken düşüş (tür başına).
# Kullanım: python d1_veri_kapsam.py <kit_cu_R.csv> <kit_kosul.csv>
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from d1_ortak import tablo, yukle

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)
M, K = yukle(sys.argv[1], sys.argv[2])
m50 = M[M.soc == 50].merge(K[["parameter_id", "tur"]], on="parameter_id")
cap = m50.dropna(subset=["cap_Ah"])
print("CU satırı (SOC %50, kapasite var):", len(cap))
for c in ("R_1s", "Rd_1s", "R_10s", "Z_ref"):
    print(f"  {c}: dolu {cap[c].notna().sum()}  boş {cap[c].isna().sum()}")
# hücre başına son kapasite kaybı: kapasite serisi ile R_1s serisi
g = cap.sort_values(["hucre", "cu"]).groupby("hucre")
c0 = g.cap_Ah.transform("first")
cap = cap.assign(x=1 - cap.cap_Ah / c0)
son_cap = cap.groupby("hucre").agg(tur=("tur", "first"), x_son_kapasite=("x", "max"))
son_R = cap.dropna(subset=["R_1s"]).groupby("hucre").x.max().rename("x_son_R1s")
son_Z = cap.dropna(subset=["Z_ref"]).groupby("hucre").x.max().rename("x_son_Zref")
S = son_cap.join(son_R).join(son_Z)
S["kayip_R1s"] = S.x_son_kapasite - S.x_son_R1s
print("\nR_1s serisinin kapasite serisinden erken bittiği hücreler (x farkı > 0,02), tür başına:")
print(S[S.kayip_R1s > 0.02].groupby("tur").size().to_string())
print(S[S.kayip_R1s > 0.02].sort_values("kayip_R1s", ascending=False).head(15).round(3).to_string())
# boş R_1s satırlarının x dağılımı
bos = cap[cap.R_1s.isna()]
print("\nR_1s boş satırların x dağılımı:", bos.x.describe().round(3).to_dict())

# ilk CU zamanı ve erken düşüş (tür başına; WLTC dahil, yalnız betimsel)
m = tablo(M, K)
f = m.groupby("hucre").agg(tur=("tur", "first"), gun0=("gun", "first"), efc0=("efc", "first"),
                           x2=("x", lambda s: s.iloc[1] if len(s) > 1 else np.nan),
                           z2=("z", lambda s: s.iloc[1] if len(s) > 1 else np.nan))
mn = m[m.x <= 0.05].groupby("hucre").z.min().rename("zmin_x05")
f = f.join(mn)
print("\nİlk CU zamanı, 2. CU'da x ve z, x<=0,05 en küçük z (ortanca; tür):")
print(f.groupby("tur")[["gun0", "efc0", "x2", "z2", "zmin_x05"]].median().round(4).to_string())
print("\nCU aralığı (gün, ortanca; tür):", m.sort_values(["hucre", "cu"]).groupby("hucre").gun.apply(lambda s: s.diff().median())
      .groupby(f.tur).median().round(1).to_dict())
