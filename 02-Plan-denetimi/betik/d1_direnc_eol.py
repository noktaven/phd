# Plan denetimi — betimsel: direnç ölçütüyle ömür sonu (R/R0 = 1,25 / 1,5) hangi kapasite kaybına denk geliyor? Koşullar arası yayılım.
# Model uydurma yok. Kullanım: python d1_direnc_eol.py <kit_cu_R.csv> <kit_kosul.csv> <cikti klasörü>
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from d1_ortak import tablo, yukle

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)
OUT = Path(sys.argv[3])
M, K = yukle(sys.argv[1], sys.argv[2])
m = tablo(M, K)
rows = []
for hc, d in m.groupby("hucre"):
    zs = np.maximum.accumulate(d.z.values); xs = d.x.values
    r = d.iloc[0]
    for esik in (1.25, 1.5):
        lz = np.log(esik)
        if not (zs >= lz).any():
            rows.append(dict(hucre=hc, pid=r.parameter_id, tur=r.tur, T=r["T"], chg=r.chg, esik=esik, x_esik=np.nan, ulasti=False))
            continue
        j = int(np.argmax(zs >= lz))
        if j == 0:
            continue
        w = (lz - zs[j - 1]) / (zs[j] - zs[j - 1]) if zs[j] > zs[j - 1] else 1.0
        rows.append(dict(hucre=hc, pid=r.parameter_id, tur=r.tur, T=r["T"], chg=r.chg, esik=esik,
                         x_esik=xs[j - 1] + w * (xs[j] - xs[j - 1]), dx=xs[j] - xs[j - 1], ulasti=True))
E = pd.DataFrame(rows)
E.to_csv(OUT / "direnc_eol_hucre.csv", index=False)
for esik in (1.25, 1.5):
    e = E[(E.esik == esik)]
    print(f"\n=== R/R0 = {esik}: ulaşan hücre (tür) ===")
    print(e.groupby("tur").ulasti.agg(["sum", "size"]).to_string())
    u = e[e.ulasti]
    k = u.groupby("pid").agg(tur=("tur", "first"), T=("T", "first"), chg=("chg", "first"), n=("x_esik", "size"),
                             x_ort=("x_esik", "mean"), x_sd=("x_esik", "std"))
    k = k[k.n >= 2]
    sw = np.sqrt(((u.x_esik - u.groupby("pid").x_esik.transform("mean")) ** 2)[u.pid.isin(k.index)].sum() / (k.n.sum() - len(k)))
    for tur in ("cevrim", "WLTC"):
        kk = k[k.tur == tur]
        if len(kk) < 3:
            continue
        print(f"{tur}: koşul {len(kk)}; eşikteki kapasite kaybı (koşul ortalaması) en az {kk.x_ort.min():.3f}, en çok {kk.x_ort.max():.3f}, "
              f"koşul ortalamalarının SD'si {kk.x_ort.std():.3f}; birleşik kopya SD {sw:.3f}")
        print(kk.sort_values("x_ort").round(3).to_string())
        for xe in (0.20, 0.30):
            print(f"  {tur}, R/R0={esik}: kapasite ölçütü (x={xe}) önce gelen koşul: {(kk.x_ort > xe).sum()}, "
                  f"direnç ölçütü önce gelen: {(kk.x_ort <= xe).sum()} (yalnız eşiğe ulaşan koşullar)")
    # eşiğe hiç ulaşmayan hücrelerin ulaştığı en büyük x (sansür)
    nu = e[~e.ulasti]
    if len(nu):
        xm = m[m.hucre.isin(nu.hucre)].groupby("hucre").x.max()
        print(f"  eşiğe ulaşmayan hücre {len(nu)}; bunların en büyük x ortancası {xm.median():.3f}, en çok {xm.max():.3f}")
