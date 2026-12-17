# Bagimsiz denetim (adim 38, gorev 01, madde 2-3): yeniden hesap. kirk_veri / kirk_ist iceri aktarilmaz.
# Kullanim: python d2_hesap.py <38-...\cikti> <32-...\cikti\sapma1\sonuc> <cikti\denetim>
import math
import os
import sys

import numpy as np
import pandas as pd

C38, C32, DEN = sys.argv[1:4]
Y = []


def yaz(s=""):
    print(s)
    Y.append(s)


def oz(v, nd=4):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return (f"n={len(v)} ortanca={np.median(v):.{nd}f} [%2.5 {np.percentile(v, 2.5):.{nd}f}; %97.5 {np.percentile(v, 97.5):.{nd}f}] "
            f"enk={v.min():.{nd}f} enb={v.max():.{nd}f}")


# ------------------------------------------------------------ ana plan 4.1-4.2 (kendi kodum)
def z_L(dizi, L):
    """dizi: [(set, x, z)] set sirasiyla. Plan 4.1: x_j < L - 1e-9 ve x_{j+1} >= L - 1e-9 olan ilk ardisik cift."""
    for (s0, x0, z0), (s1, x1, z1) in zip(dizi[:-1], dizi[1:]):
        if x0 < L - 1e-9 and x1 >= L - 1e-9:
            w = min(max((L - x0) / (x1 - x0), 0.0), 1.0)
            return z0 + w * (z1 - z0)
    return None


def gruplar(hucreler, L):
    """hucreler: {(deney, hucre): (kosul, dizi)} kosul sirasinda. Donus: [(kosul, [z(L)...])], en az iki hucresi ulasanlar."""
    g = {}
    for (e, c), (kos, dizi) in hucreler.items():
        v = z_L(dizi, L)
        if v is not None:
            g.setdefault(kos, []).append(v)
    return [(k, np.array(v)) for k, v in g.items() if len(v) >= 2]


def nicelik(g):
    K = len(g)
    N = sum(len(v) for _, v in g)
    ssw = sum(float(np.sum((v - v.mean()) ** 2)) for _, v in g)
    sw = math.sqrt(ssw / sum(len(v) - 1 for _, v in g))
    ort = np.array([v.mean() for _, v in g])
    sb = float(np.std(ort, ddof=1))
    tum = np.concatenate([v for _, v in g])
    ssb = sum(len(v) * (v.mean() - tum.mean()) ** 2 for _, v in g)
    F = (ssb / (K - 1)) / (ssw / (N - K))
    return dict(K=K, N=N, sw=sw, sb=sb, r=sb / sw, F=F)


def perm(g, n=10000, tohum=1):
    """Plan 4.4: hucre degerleri kosullara, hucre sayilari korunarak rastgele dagitilir. Kendi ureticim (tohum farkli)."""
    rng = np.random.default_rng(tohum)
    boy = [len(v) for _, v in g]
    tum = np.concatenate([v for _, v in g])
    F0 = nicelik(g)["F"]
    say = 0
    for _ in range(n):
        p = rng.permutation(tum)
        gg, k = [], 0
        for b in boy:
            gg.append((None, p[k:k + b]))
            k += b
        if nicelik(gg)["F"] >= F0 * (1 - 1e-12):
            say += 1
    return (1 + say) / (n + 1), say


KOS_SIRA = [(e, T) for e in ["1", "2,2", "3", "4", "5"] for T in (10, 25, 40)]


def hucre_kur(tablo, sutun_x="x", sutun_z=None, sutun_R=None):
    """tablo: deney, hucre, sicaklik, set, x ve ya z ya da R sutunu. z yoksa z = ln(R / R_set0); R'si sonlu ve > 0 olmayan test atlanir."""
    H = {}
    for kos in KOS_SIRA:
        d = tablo[(tablo.deney == kos[0]) & (tablo.sicaklik == kos[1])]
        for c, dc in sorted(d.groupby("hucre"), key=lambda t: t[0]):
            dc = dc.sort_values("set")
            if sutun_z is not None:
                dizi = [(int(r.set), float(getattr(r, sutun_x)), float(getattr(r, sutun_z))) for r in dc.itertuples()]
            else:
                r0 = dc[dc.set == 0]
                if len(r0) != 1 or not (np.isfinite(r0[sutun_R].iloc[0]) and r0[sutun_R].iloc[0] > 0):
                    continue
                R0 = float(r0[sutun_R].iloc[0])
                dizi = [(int(r.set), float(getattr(r, sutun_x)), math.log(getattr(r, sutun_R) / R0)) for r in dc.itertuples()
                        if np.isfinite(getattr(r, sutun_R)) and getattr(r, sutun_R) > 0 and np.isfinite(getattr(r, sutun_x))]
            H[(kos[0], c)] = (kos, dizi)
    return H


def satir(ad, g, p=None):
    q = nicelik(g)
    s = f"{ad}: K={q['K']} N={q['N']} sigma_w={q['sw']:.4f} sigma_b={q['sb']:.4f} r={q['r']:.3f} F={q['F']:.3f}"
    if p is not None:
        s += f" p={p[0]:.4f} (asan permutasyon {p[1]}/10000; kendi tohumum)"
    yaz(s)
    return q


# ============================================================ 3a: b2 dosyalarindan Bolum 1 ozetleri
yaz("=== 3a: b2_test_karsilastirma.csv ve b2_z_karsilastirma.csv'den yeniden hesap ===")
T = pd.read_csv(os.path.join(C38, "b2_test_karsilastirma.csv"), dtype={"deney": str})
Z = pd.read_csv(os.path.join(C38, "b2_z_karsilastirma.csv"), dtype={"deney": str})
C = T[(T.R_bizim > 0) & (T.R_sakli > 0) & np.isfinite(T.R_bizim) & np.isfinite(T.R_sakli)].copy()
C["oran"] = C.R_bizim / C.R_sakli
yaz(f"test {len(T)}; cift {len(C)}; cift sutunu toplami {int(T.cift.sum())}; bizimki tanimsiz {int((~np.isfinite(T.R_bizim)).sum())}; sakli tanimsiz {int((~np.isfinite(T.R_sakli)).sum())}")
yaz(f"R_bizim / R_sakli, hepsi: {oz(C.oran)}")
for gk, d in C.groupby("gecis"):
    yaz(f"   gecis={gk}: {oz(d.oran)}")
mg = C.groupby("gecis").oran.median()
yaz(f"   ortancalarin orani (kayitli / kayitsiz) - 1 = {mg[1] / mg[0] - 1:+.4f}")
for ad in ("sicaklik", "deney"):
    for gk, d in C.groupby(ad):
        yaz(f"   {ad} {gk}: {oz(d.oran)}")
# z'yi test dosyasindan kendim kurarim, sonra z dosyasiyla karsilastiririm
zs = []
for (e, c), d in C.groupby(["deney", "hucre"]):
    d = d.sort_values("set")
    if d.set.iloc[0] != 0:
        continue
    for r in d.iloc[1:].itertuples():
        zs.append((e, c, r.set, math.log(r.R_bizim / d.R_bizim.iloc[0]) - math.log(r.R_sakli / d.R_sakli.iloc[0]), r.gecis, d.gecis.iloc[0]))
ZZ = pd.DataFrame(zs, columns=["deney", "hucre", "set", "dz", "gecis", "gecis0"])
m = ZZ.merge(Z, on=["deney", "hucre", "set"], suffixes=("", "_dosya"))
yaz(f"dz (test dosyasindan kendi kurdugum): n={len(ZZ)}; z dosyasinda n={len(Z)}; eslesen {len(m)}; en buyuk |fark| {np.abs(m.dz - m.dz_dosya).max():.2e}")
med = ZZ.dz.median()
yaz(f"dz ortanca {med:+.4f}; |dz - ortanca| %95 yuzdeligi {np.percentile(np.abs(ZZ.dz - med), 95):.4f}; en buyuk |dz| {ZZ.dz.abs().max():.4f}; "
    f"korelasyon {np.corrcoef(Z.z_bizim, Z.z_sakli)[0, 1]:.4f}")
for (g0, g1), d in ZZ.groupby(["gecis0", "gecis"]):
    yaz(f"   set 0 gecis={g0} -> test gecis={g1}: n={len(d)} dz ortanca {d.dz.median():+.4f} [%2.5 {np.percentile(d.dz, 2.5):+.4f}; %97.5 {np.percentile(d.dz, 97.5):+.4f}]")
yaz("   |dz| > 0.05 olan testlerin dagilimi (deney, sicaklik): " + str(ZZ.merge(T[["deney", "hucre", "set", "sicaklik"]], on=["deney", "hucre", "set"])[lambda d: d.dz.abs() > 0.05].groupby(["deney", "sicaklik"]).size().to_dict())
    + f"; toplam {int((ZZ.dz.abs() > 0.05).sum())}")
yaz("   deney 5 / 40 C disinda: " + (lambda d: f"n={len(d)} ortanca {d.dz.median():+.4f}; |dz - ortanca| %95 {np.percentile(np.abs(d.dz - d.dz.median()), 95):.4f}; en buyuk |dz| {d.dz.abs().max():.4f}")(
    ZZ.merge(T[["deney", "hucre", "set", "sicaklik"]], on=["deney", "hucre", "set"])[lambda d: ~((d.deney == "5") & (d.sicaklik == 40))]))
# sakli ve bizim 12. darbe 0,1 s direnciyle A, L = 0,20 (kendi kodum)
yaz("A, L=0.20 (kendi 4.1-4.2 kodum; x b2_test dosyasindan):")
Hs = hucre_kur(T, sutun_R="R_sakli")
Hb = hucre_kur(T, sutun_R="R_bizim")
gs, gb = gruplar(Hs, 0.20), gruplar(Hb, 0.20)
satir("   sakli direncle", gs, perm(gs, tohum=11))
satir("   bizim 12. darbe 0,1 s", gb, perm(gb, tohum=12))
yaz("   kosul ortalamalari (sakli | bizim): " + "; ".join(f"{k[0]}/{k[1]} {v.mean():.3f} | {dict(gb)[k].mean():.3f}" for k, v in gs))
# bozuk test (5/A set 4) sakli dizide duruyor; cikarilirsa
T2 = T[~((T.deney == "5") & (T.hucre == "A") & (T.set == 4))]
satir("   sakli direncle, bozuk test (5/A set 4) cikarilirsa", gruplar(hucre_kur(T2, sutun_R="R_sakli"), 0.20))

# ============================================================ 3b: nokta_tablosu'ndan K1-K7, V1, V3
yaz()
yaz("=== 3b: nokta_tablosu.csv (olcu = ana), plan 4.1-4.2 kendi kodumla ===")
P = pd.read_csv(os.path.join(C32, "nokta_tablosu.csv"), dtype={"deney": str})
P = P[P.olcu == "ana"]
H = hucre_kur(P, sutun_z="z")
yaz(f"hucre {len(H)}; set 0 disi nokta {sum(len(d) - 1 for _, d in H.values())}")
g = gruplar(H, 0.20)
satir("tam veri L=0.20", g, perm(g, tohum=20))
for j, (kos, _) in enumerate(g):
    gg = gruplar({k: v for k, v in H.items() if v[0] != kos}, 0.20)
    satir(f"   K{j + 1} ({kos[0]}/{kos[1]} cikarildi)", gg, perm(gg, tohum=30 + j))
H1 = {k: v for k, v in H.items() if v[0] != ("5", 40)}
for L in (0.10, 0.15, 0.20):
    gg = gruplar(H1, L)
    satir(f"V1 (5/40 cikarildi) L={L:.2f}", gg, perm(gg, tohum=40 + int(L * 100)))
H3 = {k: (v[0], [t for t in v[1] if not (k == ("4", "C") and t[0] == 4)]) for k, v in H.items()}
assert sum(len(v[1]) for v in H.values()) - sum(len(v[1]) for v in H3.values()) == 1
for L in (0.10, 0.15, 0.20):
    gg = gruplar(H3, L)
    satir(f"V3 (4/C set 4 cikarildi) L={L:.2f}", gg, perm(gg, tohum=50 + int(L * 100)))
g10 = gruplar(H, 0.10)
satir("tam veri L=0.10", g10, perm(g10, tohum=60))
# V3'te L = 0,10: hangi kosulun kosul ici kareler toplami degisti
yaz("   L=0.10, kosul ici kareler toplami (tam | V3): " + "; ".join(
    f"{k[0]}/{k[1]} {np.sum((v - v.mean()) ** 2):.5f} | {np.sum((dict(gruplar(H3, 0.10))[k] - dict(gruplar(H3, 0.10))[k].mean()) ** 2):.5f}" for k, v in g10))
d4 = P[(P.deney == "4") & (P.sicaklik == 10)].sort_values(["hucre", "set"])
yaz("   deney 4 / 10 C, ana olcu z (set: x, z): " + " | ".join(f"hucre {c}: " + ", ".join(f"{int(r.set)}: {r.x:.3f}, {r.z:+.3f}" for r in d.itertuples()) for c, d in d4.groupby("hucre")))

# ============================================================ 2: ham taramanin (d1_ham_hepsi.csv) cozumlemesi
yaz()
yaz("=== 2: ham veriden kendi kodumla butun testler (d1_ham_hepsi.csv) ===")
D = pd.read_csv(os.path.join(DEN, "d1_ham_hepsi.csv"), dtype={"deney": str})
yaz(f"test {len(D)}; 25 darbeli {int((D.n_darbe == 25).sum())}; sonlu olmayan satiri olan test {int((D.nan_satir > 0).sum())}; cok parcali {int((D.n_parca > 1).sum())}")
TS = pd.read_csv(os.path.join(C38, "teshis_ani.csv"), dtype={"deney": str})
m = D.merge(TS, on=["deney", "hucre", "set"], suffixes=("", "_t"))
yaz(f"teshis_ani.csv ile eslesen {len(m)}; en buyuk bagil fark: R_ilk {np.abs(m.R_ilk / m.R_ilk_t - 1).max():.2e}, R_01 {np.abs(m.R_01 / m.R_01_t - 1).max():.2e}, "
    f"R_1 {np.abs(m.R_1 / m.R_1_t - 1).max():.2e}, sakli {np.abs(m.R_sakli / m.R_sakli_t - 1).max():.2e}")
mb = D.merge(T, on=["deney", "hucre", "set"])
ok = np.isfinite(mb.R_bizim)
yaz(f"b2_test (dondurulmus katmanin 12. darbe 0,1 s direnci) ile: n={int(ok.sum())}; en buyuk bagil fark {np.abs(mb.R_01[ok] / mb.R_bizim[ok] - 1).max():.2e}")
TT = pd.read_csv(os.path.join(C32, "test_tablosu.csv"), dtype={"deney": str})
mt = D.merge(TT, on=["deney", "hucre", "set"])
ok = np.isfinite(mt.R12_1s_ohm)
yaz(f"test_tablosu R12_1s_ohm ile: n={int(ok.sum())}; en buyuk bagil fark {np.abs(mt.R_1[ok] / mt.R12_1s_ohm[ok] - 1).max():.2e}")
D["bozuk"] = (D.deney == "5") & (D.hucre == "A") & (D.set == 4)
N_ = D[~D.bozuk]
for ad, s in (("R_ilk", "R_ilk"), ("R(t0+0,1 s)", "R_01"), ("R(t0+1 s)", "R_1")):
    yaz(f"{ad} / sakli (bozuk test haric): {oz(N_[s] / N_.R_sakli)}")
yaz(f"   |R_ilk/sakli - 1| <= 0.005: {int((np.abs(N_.R_ilk / N_.R_sakli - 1) <= 0.005).sum())}; <= 0.01: {int((np.abs(N_.R_ilk / N_.R_sakli - 1) <= 0.01).sum())}; "
    f"<= 0.02: {int((np.abs(N_.R_ilk / N_.R_sakli - 1) <= 0.02).sum())} / {len(N_)}")
yaz(f"   saklı degere en yakin olan: R_ilk {int((np.abs(np.log(N_.R_ilk / N_.R_sakli)) < np.abs(np.log(N_.R_01 / N_.R_sakli))).sum())} testte, R(t0+0,1 s) {int((np.abs(np.log(N_.R_ilk / N_.R_sakli)) >= np.abs(np.log(N_.R_01 / N_.R_sakli))).sum())} testte")
yaz("   saklı degerin tam olarak hangi hesaba esit oldugu (oranin ortancasi ve ln oranin standart sapmasi; kucuk sapma = daha iyi aday):")
for ad, s in (("ilk ornek, dinlenme = >= 0,05 s onceki son ornek, I = ilk ornegin akimi", "R_ilk"), ("ayni, I = darbe akimi ortancasi", "Rc_medI"),
              ("ayni, I = 2500 mA", "Rc_2500"), ("dinlenme = son bes dinlenme orneginin ortalamasi", "Rc_rest5"), ("dinlenme = bir onceki dinlenme ornegi", "Rc_rest_onceki"),
              ("yuk gerilimi = ara kaydin gerilimi (yalniz ara kayitli testler)", "Rc_gecis"), ("t0 + 0,1 s", "R_01")):
    v = np.log(N_[s] / N_.R_sakli)
    v = v[np.isfinite(v)]
    yaz(f"      {ad}: n={len(v)} ortanca oran {math.exp(np.median(v)):.4f}; ln oran ss {np.std(v, ddof=1):.4f}; enb |ln oran| {np.abs(v).max():.4f}")
b = D[D.bozuk].iloc[0]
yaz(f"   bozuk test (5/A set 4): R_ilk {b.R_ilk * 1e3:.2f}, R(t0+0,1 s) {b.R_01 * 1e3:.2f}, R(t0+1 s) {b.R_1 * 1e3:.2f}, sakli {b.R_sakli * 1e3:.2f} mOhm")
for gk, d in N_.groupby("deney"):
    yaz(f"   deney {gk}: R_ilk/sakli {oz(d.R_ilk / d.R_sakli)}")
for gk, d in N_.groupby(N_.ara_ornek > 0):
    yaz(f"   {'ara kayitli (12. darbede)' if gk else 'ara kayitsiz (12. darbede)'}: R_ilk/sakli {oz(d.R_ilk / d.R_sakli)}")
yaz("-- zamanlama (12. darbe) --")
yaz(f"12. darbede ara kayit sayisi dagilimi: {D.ara_ornek.value_counts().sort_index().to_dict()}; b2 dosyasindaki 'gecis' (testte herhangi bir darbede) ile ayni olan test: "
    f"{int(((mb.ara_ornek > 0).astype(int) == mb.gecis).sum())} / {len(mb)}")
yaz(f"son dinlenme ornegi -> ilk yuk altindaki ornek (s): {oz(D.dt_dinlenme)}")
ak = D[D.ara_ornek > 0]
yaz(f"ara kayit -> ilk yuk altindaki ornek (s), ara kayitli testler: {oz(ak.dt_onceki)}; ara kaydin akimi (mA): {oz(ak.I_onceki, 3)}")
yaz(f"ara kayitta gerilim dususunun ilk yuk altindaki ornekteki dususe orani (V_din - V_ara) / (V_din - V_ilk): {oz((ak.V_dinlenme - ak.V_onceki) / (ak.V_dinlenme - ak.V_ilk))}")
yaz(f"ilk yuk altindaki ornegin akimi / darbe akimi ortancasi: {oz(D.I_ilk / D.I_darbe_ortanca, 5)}; darbe akimi ortancasi (mA): {oz(D.I_darbe_ortanca, 1)}")
yaz(f"ilk iki yuk ornegi arasi (s): {oz(D.dt_ilk_adim)}; '0,1 s' ornegi t - t0: {oz(D.dt01)}; '1 s' ornegi t - t0: {oz(D.dt1)}")
yaz(f"dinlenmede ornekleme araligi (ortanca, s): {oz(D.dinlenme_ornek_araligi)}")
# (ara kayit -> t0 egimi ve deney 5 / 40 C dokumu d4_ozet.py'de; buradaki ilk surumde birim hatasi vardi, cikarildi)
# es hucreler arasinda R_ilk tutarliligi ile son dinlenme->t0 araliginin iliskisi (deney 5 / 40 C)
g5 = D[(D.deney == "5") & (D.sicaklik == 40)]
for st, d in g5.groupby("set"):
    yaz(f"   deney 5 / 40 C set {st}: R_ilk (mOhm) {', '.join(f'{v * 1e3:.2f}' for v in d.R_ilk)}; son dinlenme->t0 (s) {', '.join(f'{v:.3f}' for v in d.dt_dinlenme)}")
yaz(f"son dinlenme->t0 araligi ile ln(R_ilk/sakli) korelasyonu (bozuk haric): {np.corrcoef(N_.dt_dinlenme, np.log(N_.R_ilk / N_.R_sakli))[0, 1]:+.3f}")
# z farklari, kuralin istatistigiyle
yaz("-- z farklari (kuralin Bolum 1 istatistigi: ortanca, |dz - ortanca| %95, en buyuk |dz|) --")
D = D.merge(TT[["deney", "hucre", "set", "x"]], on=["deney", "hucre", "set"])


def zfark(tab, sut):
    out = []
    for (e, c), d in tab.groupby(["deney", "hucre"]):
        d = d.sort_values("set")
        if d.set.iloc[0] != 0:
            continue
        r0 = d.iloc[0]
        for r in d.iloc[1:].itertuples():
            out.append((e, c, r.set, r.sicaklik, math.log(getattr(r, sut) / r0[sut]) - math.log(r.R_sakli / r0.R_sakli),
                        math.log(r.R_01 / r0.R_01) - math.log(r.R_ilk / r0.R_ilk)))
    return pd.DataFrame(out, columns=["deney", "hucre", "set", "sicaklik", "dz", "z01_eksi_zilk"])


for ad, tab in (("butun testler", D), ("bozuk test haric", D[~D.bozuk])):
    for sut in ("R_ilk", "R_01", "R_1"):
        q = zfark(tab, sut)
        md = q.dz.median()
        yaz(f"   {ad}, z({sut}) - z(sakli): n={len(q)} ortanca {md:+.4f}; |dz - ortanca| %95 {np.percentile(np.abs(q.dz - md), 95):.4f}; en buyuk |dz| {q.dz.abs().max():.4f}"
            f" -> kuralin iki olcutu: {abs(md) <= 0.02}, {np.percentile(np.abs(q.dz - md), 95) <= 0.05}")
q = zfark(D[~D.bozuk], "R_01")
yaz(f"   ayristirma: z(R_01) - z(sakli) = [z(R_01) - z(R_ilk)] + [z(R_ilk) - z(sakli)]; ilk terimin toplamla korelasyonu {np.corrcoef(q.dz, q.z01_eksi_zilk)[0, 1]:.4f}; "
    f"|dz| > 0.05 olan {int((q.dz.abs() > 0.05).sum())} testte ilk terimin payi (ortanca) {np.median(q.z01_eksi_zilk[q.dz.abs() > 0.05] / q.dz[q.dz.abs() > 0.05]):.3f}")
# kendi ilk ornek direncimle A, L = 0,20
yaz("A, L=0.20, uc zaman noktasi ve sakli deger (kendi ham hesabim + kendi 4.1-4.2 kodum; bozuk test haric):")
DD = D[~D.bozuk]
for ad, sut in (("sakli deger", "R_sakli"), ("R_ilk (ilk yuk altindaki ornek)", "R_ilk"), ("R(t0+0,1 s), 12. darbe", "R_01"), ("R(t0+1 s), 12. darbe", "R_1")):
    gg = gruplar(hucre_kur(DD, sutun_R=sut), 0.20)
    satir(f"   {ad}", gg)
    yaz("      kosul ortalamalari: " + "; ".join(f"{k[0]}/{k[1]} {v.mean():.3f}" for k, v in gg))
for ad, sut in (("sakli deger", "R_sakli"), ("R_ilk", "R_ilk"), ("R(t0+0,1 s)", "R_01"), ("R(t0+1 s)", "R_1")):
    gg = gruplar({k: v for k, v in hucre_kur(DD, sutun_R=sut).items() if v[0] != ("5", 40)}, 0.20)
    satir(f"   5/40 C cikarilinca, {ad}", gg)
# R_01 - R_ilk'in yasla buyumesi, kosula gore (L = 0,20'ye giren kosullar)
yaz("R(t0+0,1 s) / R_ilk ve R(t0+1 s) / R_ilk, kosula gore: set 0 ortancasi -> x >= 0,18 olan testlerin ortancasi (n)")
for kos in KOS_SIRA:
    d = D[(D.deney == kos[0]) & (D.sicaklik == kos[1]) & ~D.bozuk]
    a, b2 = d[d.set == 0], d[d.x >= 0.18]
    if len(b2):
        yaz(f"   {kos[0]}/{kos[1]}: 0,1 s: {np.median(a.R_01 / a.R_ilk):.3f} -> {np.median(b2.R_01 / b2.R_ilk):.3f}; 1 s: {np.median(a.R_1 / a.R_ilk):.3f} -> {np.median(b2.R_1 / b2.R_ilk):.3f} (n={len(b2)})")

open(os.path.join(DEN, "d2_hesap.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
