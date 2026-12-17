# Adım 38, KURALDAN SONRA teşhis (kural.md'de yok; B2 "kısmen" çıktıktan sonra yazıldı).
# Soru: saklı '0.1s Resistance' ile bizim 0,1 s direncimiz arasındaki fark, iki değerin farklı zaman noktasına ait olmasından mı?
# Her testin 12. darbesinde, dondurulmuş okuma işlevleriyle (gitt_oku, darbe_bul; dinlenme örneği sapma 1 kuralıyla) şunlar hesaplanır:
#   R_ilk  = (V(t0) - V_dinlenme) / dI          : darbenin ilk örneğindeki direnç
#   R_01   = (V(t0 + 0,1 s) - V_dinlenme) / dI  : bizim 0,1 s direncimiz (adım 32 ile aynı)
#   R_1    = (V(t0 + 1 s) - V_dinlenme) / dI
# ve saklı değerle oranları. Kullanım: python teshis_ani.py <betik\sapma1> <veri klasörü> <çıktı klasörü>
import io
import math
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

BETIK, VERI, CIKTI = sys.argv[1:4]
sys.path.insert(0, BETIK)
import numpy as np
import pandas as pd
import kirk_veri as kv


def isci(g):
    anahtar, zyol, uyeler = g
    t, v, i, s, _ = kv.gitt_oku(zyol, uyeler)
    d = kv.darbe_bul(t, i)
    if d["baskin"] != kv.BASKIN_BEKLENEN or len(d["darbeler"]) != kv.DARBE_SAYISI:
        return anahtar, None
    a, b = d["darbeler"][11]
    t0 = t[a]
    jd = a - 1
    while jd >= 0 and (t0 - t[jd]) < kv.DINLENME_ARA:
        jd -= 1
    dI = (i[a] - i[jd]) / 1000.0

    def R(tau):
        j = a + int(np.argmin(np.abs(t[a:b] - (t0 + tau))))
        return (v[j] - v[jd]) / ((i[j] - i[jd]) / 1000.0), float(t[j] - t0)
    r01, dt01 = R(0.1)
    r1, dt1 = R(1.0)
    return anahtar, dict(R_ilk=float((v[a] - v[jd]) / dI), R_01=float(r01), R_1=float(r1), dt01=dt01, gecis=int(a - 1 - jd),
                         dt_dinlenme=float(t0 - t[jd]), dt_ilk_adim=float(t[a + 1] - t[a]))


def sakli_oku(zyol, uye):
    with zipfile.ZipFile(zyol) as z, z.open(uye) as f:
        df = pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), index_col=False)
    c = [x for x in df.columns if "0.1s resistance" in x.lower()][0]
    s = pd.to_numeric(df[kv.OZET_SET], errors="coerce").to_numpy(float)
    r = pd.to_numeric(df[c], errors="coerce").to_numpy(float)
    return {int(a): float(b) for a, b in zip(s, r) if np.isfinite(a)}


def oz(v):
    v = np.asarray(v, float)
    return f"n={len(v)} ortanca={np.median(v):.4f} [%2.5 {np.percentile(v, 2.5):.4f}; %97.5 {np.percentile(v, 97.5):.4f}] enk={v.min():.4f} enb={v.max():.4f}"


def main():
    env = kv.envanter(VERI)
    gorev = [((e, c, r), env["zip"][e], uy) for (e, c, r), uy in sorted(env["gitt"].items())]
    with ProcessPoolExecutor(max_workers=4) as ex:
        son = dict(ex.map(isci, gorev, chunksize=1))
    sakli = {(e, c): sakli_oku(env["zip"][e], uye) for (e, c), (uye, T) in env["ozet"].items()}
    sat = []
    for (e, c, r), o in sorted(son.items()):
        if o is None:
            continue
        sat.append(dict(deney=e, hucre=c, sicaklik=env["ozet"][(e, c)][1], set=r, R_sakli=sakli[(e, c)].get(r, float("nan")), **o))
    D = pd.DataFrame(sat)
    D["ilk_sakli"] = D.R_ilk / D.R_sakli
    D["b01_sakli"] = D.R_01 / D.R_sakli
    D["b01_ilk"] = D.R_01 / D.R_ilk
    D.to_csv(os.path.join(CIKTI, "teshis_ani.csv"), index=False)
    Y = ["ADIM 38, KURALDAN SONRA TESHIS: 12. darbe; R_ilk (darbenin ilk ornegi), R_01 (ilk ornekten 0,1 s sonra), sakli '0.1s Resistance'",
         f"test {len(D)}",
         f"R_ilk / R_sakli, hepsi: {oz(D.ilk_sakli)}",
         f"R_01  / R_sakli, hepsi: {oz(D.b01_sakli)}",
         f"|R_ilk/R_sakli - 1| <= 0.005 olan test: {int(((D.ilk_sakli - 1).abs() <= 0.005).sum())}; <= 0.02 olan: {int(((D.ilk_sakli - 1).abs() <= 0.02).sum())}",
         f"0,1 s ornegi: t - t0 {oz(D.dt01)}; darbenin ilk iki ornegi arasi {oz(D.dt_ilk_adim)}"]
    for g_, d in D.groupby("deney"):
        Y.append(f"   deney {g_}: R_ilk/R_sakli {oz(d.ilk_sakli)} | R_01/R_ilk {oz(d.b01_ilk)}")
    for g_, d in D.groupby(D.gecis > 0):
        Y.append(f"   {'gecis kayitli' if g_ else 'gecis kayitsiz'}: R_ilk/R_sakli {oz(d.ilk_sakli)}")
    b = D[(D.deney == "5") & (D.hucre == "A")].sort_values("set")
    Y.append("   deney 5 hucre A (bozuk test set 4), mOhm (R_ilk | R_01 | sakli): " + "; ".join(f"set {int(x.set)}: {x.R_ilk * 1000:.2f} | {x.R_01 * 1000:.2f} | {x.R_sakli * 1000:.2f}" for x in b.itertuples()))
    g = D[(D.deney == "5") & (D.sicaklik == 40)].sort_values(["hucre", "set"])
    Y.append("   deney 5, 40 C (ayrik kosul), mOhm (R_ilk | R_01 | R_1 | sakli):")
    for x in g.itertuples():
        Y.append(f"      hucre {x.hucre} set {int(x.set)}: {x.R_ilk * 1000:.2f} | {x.R_01 * 1000:.2f} | {x.R_1 * 1000:.2f} | {x.R_sakli * 1000:.2f}")
    # hücre içi z (set 0'a göre), üç tanım ve saklı
    zs = []
    for (e, c), d in D.groupby(["deney", "hucre"]):
        d = d.sort_values("set")
        if d.set.iloc[0] != 0:
            continue
        r0 = d.iloc[0]
        for x in d.iloc[1:].itertuples():
            if all(np.isfinite(v) and v > 0 for v in (x.R_ilk, x.R_01, x.R_sakli, r0.R_ilk, r0.R_01, r0.R_sakli)):
                zs.append(dict(deney=e, z_ilk=math.log(x.R_ilk / r0.R_ilk), z_01=math.log(x.R_01 / r0.R_01), z_sakli=math.log(x.R_sakli / r0.R_sakli)))
    Z = pd.DataFrame(zs)
    a_, b_ = Z.z_ilk - Z.z_sakli, Z.z_01 - Z.z_sakli
    Y.append(f"z farki (set 0 disi, n={len(Z)}): z_ilk - z_sakli ortanca {a_.median():+.4f}, |.| %95 {np.percentile(a_.abs(), 95):.4f}, enb {a_.abs().max():.4f}; "
             f"z_01 - z_sakli ortanca {b_.median():+.4f}, |.| %95 {np.percentile(b_.abs(), 95):.4f}, enb {b_.abs().max():.4f}")
    print("\n".join(Y))
    open(os.path.join(CIKTI, "teshis_ani.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
