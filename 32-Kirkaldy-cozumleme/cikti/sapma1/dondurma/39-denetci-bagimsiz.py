"""Denetci, sapma 1: (B) ilk ciktinin teshisle bagdasmasi; (C) gecis kayitli sahte veride R50'nin ham CSV'den
bagimsiz yeniden hesabi. Cozumleme kodunu ICE AKTARMAZ. Gercek veriye dokunmaz (yalniz ilk ciktinin tablolari,
teshis2.txt ve sahte zip'ler).
Kullanim: python bagimsiz.py <32-... klasoru>
"""
import csv
import io
import json
import math
import os
import re
import sys
import zipfile

import numpy as np
import pandas as pd

KOK = sys.argv[1]
Y = []


def yaz(s=""):
    Y.append(s)
    print(s)


# ================================================================ B. ilk cikti ile teshis
bayrak = {}
for satir in open(os.path.join(KOK, "sapma", "cikti", "teshis2.txt"), encoding="utf-8"):
    m = re.match(r"\s+deney (\S+) hucre (\S+): (.*)", satir)
    if m:
        for r, n in re.findall(r"RPT(\d+):(\d+)", m.group(3)):
            bayrak[(m.group(1), m.group(2), int(r))] = int(n)
T = {(r["deney"], r["hucre"], int(r["set"])): r for r in csv.DictReader(open(os.path.join(KOK, "cikti", "sonuc", "test_tablosu.csv"), encoding="utf-8"))}
yaz("== B. ilk cikti (cikti/sonuc) ile teshis2'nin kayit bicimi")
yaz(f"test: tablo {len(T)}, teshis2 {len(bayrak)}; anahtarlar ayni: {set(T) == set(bayrak)}; gecis kayitli {sum(v == 25 for v in bayrak.values())}, kayitsiz {sum(v == 0 for v in bayrak.values())}")


def f(k, sut):
    return float(T[k][sut]) * 1000.0   # mOhm


for sut in ("R50_1s_ohm", "R50_10s_ohm", "R50_01s_ohm", "R12_1s_ohm"):
    g0 = np.array([f(k, sut) for k in T if bayrak[k] == 0])
    g1 = np.array([f(k, sut) for k in T if bayrak[k] == 25])
    yaz(f"  {sut}: kayitsiz {len(g0)} test [{np.nanmin(g0):.2f}; {np.nanmax(g0):.2f}] ortanca {np.nanmedian(g0):.2f} mOhm | "
        f"gecis kayitli {len(g1)} test [{np.nanmin(g1):.2f}; {np.nanmax(g1):.2f}] ortanca {np.nanmedian(g1):.2f} mOhm | "
        f"tanimsiz {int(np.sum(~np.isfinite(g0)))}+{int(np.sum(~np.isfinite(g1)))} | kumeler ayrik: {np.nanmax(g1) < np.nanmin(g0)}")
yaz(f"  sapma dosyasi 2. bolum: 5/B set 2 R50(1 s) {f(('5', 'B', 2), 'R50_1s_ohm'):.1f}, set 4 {f(('5', 'B', 4), 'R50_1s_ohm'):.1f}; "
    f"10 s: {f(('5', 'B', 2), 'R50_10s_ohm'):.1f}, {f(('5', 'B', 4), 'R50_10s_ohm'):.1f} mOhm")
S = json.load(open(os.path.join(KOK, "cikti", "sonuc", "sonuc.json"), encoding="utf-8"))
ko = S["olcu"]["ana"]["A"]["duzey"]["0.10"]["kosul"]
yaz(f"  L=0.10: kosul {len(ko)}; z ortalamasi < -1,5 olan {sum(1 for k in ko if k['ort'] < -1.5)}; en kucuk {min(k['ort'] for k in ko):.2f}")
enk = min(k["ort"] for L in S["olcu"]["ana"]["A"]["duzey"].values() for k in L["kosul"])
yaz(f"  butun duzeylerde en kucuk kosul ortalamasi z = {enk:.2f}")
# baska aciklamalar: sicaklik, k, kapasite kayit bicimine gore
for ad, sut in (("GITT sicaklik ortancasi (degC)", "sic_ortanca"), ("kusatan darbe k", "k")):
    g0 = np.array([float(T[k][sut]) for k in T if bayrak[k] == 0])
    g1 = np.array([float(T[k][sut]) for k in T if bayrak[k] == 25])
    yaz(f"  {ad}: kayitsiz [{g0.min():.2f}; {g0.max():.2f}] ortanca {np.median(g0):.2f} | gecis kayitli [{g1.min():.2f}; {g1.max():.2f}] ortanca {np.median(g1):.2f}")
# dinlenme ornegine bagli olmayan farklar: R10 - R1 ve R1 - R01 (bicim degisiminde sicrama var mi)
gecis_sic, ic_sic = {"R1": [], "R10-R1": [], "R1-R01": []}, {"R1": [], "R10-R1": [], "R1-R01": []}
hucreler = sorted({(e, c) for (e, c, r) in T})
for (e, c) in hucreler:
    rs = sorted(r for (ee, cc, r) in T if (ee, cc) == (e, c))
    for r0, r1 in zip(rs[:-1], rs[1:]):
        a, b = (e, c, r0), (e, c, r1)
        d = {"R1": f(b, "R50_1s_ohm") - f(a, "R50_1s_ohm"),
             "R10-R1": (f(b, "R50_10s_ohm") - f(b, "R50_1s_ohm")) - (f(a, "R50_10s_ohm") - f(a, "R50_1s_ohm")),
             "R1-R01": (f(b, "R50_1s_ohm") - f(b, "R50_01s_ohm")) - (f(a, "R50_1s_ohm") - f(a, "R50_01s_ohm"))}
        hedef = gecis_sic if bayrak[a] != bayrak[b] else ic_sic
        for kk, vv in d.items():
            if math.isfinite(vv):
                hedef[kk].append(vv)
yaz("  ardisik iki uzun test arasindaki degisim (mOhm), ayni hucrede:")
for kk in ("R1", "R10-R1", "R1-R01"):
    a_, b_ = np.array(gecis_sic[kk]), np.array(ic_sic[kk])
    yaz(f"    {kk}: kayit bicimi degisirken (n={len(a_)}) ortanca {np.median(a_):+.2f} [{a_.min():+.2f}; {a_.max():+.2f}] | "
        f"bicim ayniyken (n={len(b_)}) ortanca {np.median(b_):+.2f} [{b_.min():+.2f}; {b_.max():+.2f}]")
# teshis1'deki alti darbe: ilk kuralin ve duzeltilmis kuralin 1 s direnci (elle, yazili orneklerden)
yaz("  teshis1'deki darbeler, 1 s direnci (mOhm): ilk kural (hemen onceki ornek) / duzeltilmis kural (t0'dan >= 0,05 s onceki son ornek)")
blok, ad = [], None
for satir in open(os.path.join(KOK, "sapma", "cikti", "teshis1.txt"), encoding="utf-8").read().splitlines() + ["== son"]:
    if satir.startswith("=="):
        if blok:
            q = {j: (dt, v, i) for j, dt, v, i in blok}
            jd = max(j for j in q if j < 0 and -q[j][0] >= 0.05)
            r_ilk = (q[10][1] - q[-1][1]) / ((q[10][2] - q[-1][2]) / 1000) * 1000
            r_duz = (q[10][1] - q[jd][1]) / ((q[10][2] - q[jd][2]) / 1000) * 1000
            r_01 = (q[1][1] - q[jd][1]) / ((q[1][2] - q[jd][2]) / 1000) * 1000
            egim01 = (q[2][1] - q[0][1]) / 0.2   # V/s, 0,1 s cevresinde
            yaz(f"    {ad}: {r_ilk:.2f} / {r_duz:.2f}; fark {r_duz - r_ilk:.2f}; dinlenme ornegi j={jd} (t0-t={-q[jd][0]:.3f} s); "
                f"R(0,1 s) duzeltilmis {r_01:.2f}; 0,002 s'lik t0 kaymasinin R(0,1 s)'ye etkisi en cok {abs(egim01) * 0.002 / 2.5 * 1000:.3f} mOhm")
        blok, ad = [], satir.strip("= ").split(":")[0]
        continue
    m = re.match(r"\s+j=([+-]\d+)\s+t-t0=([+-][\d.]+) s\s+V=([\d.]+)\s+I=([-\d.]+) mA", satir)
    if m:
        blok.append((int(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))))

# ================================================================ C. sahte veride bagimsiz R50
def oku_zip(klasor):
    testler, ozet = {}, {}
    for zad in sorted(os.listdir(klasor)):
        if not zad.endswith(".zip"):
            continue
        e = zad.split(" - ")[0].replace("Expt ", "")
        with zipfile.ZipFile(os.path.join(klasor, zad)) as z:
            for ad_ in z.namelist():
                taban = ad_.rsplit("/", 1)[-1]
                m = re.match(r"Expt \S+ - cell (\w+) \((\d+)degC\) - Processed Data\.csv", taban)
                if m:
                    df = pd.read_csv(io.BytesIO(z.read(ad_)))
                    ozet[(e, m.group(1))] = dict(zip(df["Ageing Sets"].astype(int), df["C/10 Capacity [mA h]"].astype(float)))
                m = re.match(r"Expt \S+ - cell (\w+) - RPT(\d+) - 25-pulse GITT 0\.5C discharge data(?: \(part (\d+)\))?\.csv", taban)
                if m:
                    testler.setdefault((e, m.group(1), int(m.group(2))), []).append((int(m.group(3) or 1), ad_))
            for k_, uy in list(testler.items()):
                if k_[0] != e:
                    continue
                par = [pd.read_csv(io.BytesIO(z.read(u)), usecols=[0, 1, 2], index_col=False) for _, u in sorted(uy)]
                testler[k_] = pd.concat(par, ignore_index=True).apply(pd.to_numeric, errors="coerce").to_numpy(float)
    return testler, ozet


def r_hesap(dizi, C, kural, ek=False):
    """kural: 'yeni' (t0'dan >= 0,05 s onceki son ornek) ya da 'ilk' (hemen onceki ornek).
    ek: sapma 1'in ek kosulu (V(t*) >= V(t0) ise direnc tanimsiz). Donus: R50 (1 s, 10 s, 0,1 s), R12."""
    t, v, i = dizi[:, 0], dizi[:, 1], dizi[:, 2]
    d = i < -1000.0
    bas = [j for j in range(len(i)) if d[j] and (j == 0 or not d[j - 1])]
    son = [j for j in range(len(i)) if d[j] and (j == len(i) - 1 or not d[j + 1])]
    darbe = [(a, b) for a, b in zip(bas, son) if b > a]
    if len(darbe) != 25:
        return None
    R = {}
    for tau in (1.0, 10.0, 0.1):
        rs = []
        for a, b in darbe:
            jd = a - 1
            if kural == "yeni":
                while jd >= 0 and not (t[a] - t[jd] >= 0.05):
                    jd -= 1
            j = a + int(np.argmin(np.abs(t[a:b + 1] - (t[a] + tau))))
            if ek and not (v[j] < v[a]):
                rs.append(float("nan"))
            else:
                rs.append((v[j] - v[jd]) / ((i[j] - i[jd]) / 1000.0))
        R[tau] = rs
    k = next(kk for kk in range(1, 25) if 1 - 200 * (kk - 1) / C >= 0.5 > 1 - 200 * kk / C)
    sk, sk1 = 1 - 200 * (k - 1) / C, 1 - 200 * k / C
    w = (sk - 0.5) / (sk - sk1)
    return [(1 - w) * R[tau][k - 1] + w * R[tau][k] for tau in (1.0, 10.0, 0.1)] + [R[1.0][11]]


yaz("")
yaz("== C. gecis kayitli sahte veride (veri/sapma1_sahte_temiz) R50'nin ham CSV'den bagimsiz hesabi")
testler, ozet = oku_zip(os.path.join(KOK, "veri", "sapma1_sahte_temiz"))
TS = {(r["deney"], r["hucre"], int(r["set"])): r for r in csv.DictReader(open(os.path.join(KOK, "cikti", "sapma1", "sahte_temiz", "test_tablosu.csv"), encoding="utf-8"))}
sut = ("R50_1s_ohm", "R50_10s_ohm", "R50_01s_ohm", "R12_1s_ohm")
enb = {"yeni": [0.0] * 4, "ilk": [0.0] * 4}
farkli_ilk, n = 0, 0
ornek = []
for k_, dizi in sorted(testler.items()):
    kod = [float(TS[k_][s]) for s in sut]
    for kural in ("yeni", "ilk"):
        ben = r_hesap(dizi, ozet[(k_[0], k_[1])][k_[2]], kural, ek=(kural == "yeni"))
        gf = [abs(x - y) / y for x, y in zip(ben, kod)]
        enb[kural] = [max(p, q) for p, q in zip(enb[kural], gf)]
        if kural == "ilk":
            farkli_ilk += int(gf[0] > 1e-6)
        elif k_ in (("1", "A", 0), ("1", "A", 4), ("1", "J", 0), ("2,2", "C", 4), ("3", "E", 6), ("4", "F", 2), ("5", "G", 2)):
            ornek.append((k_, kod, ben))
    n += 1
yaz(f"test {n}; duzeltilmis kodun tablosu ile denetcinin 'yeni kural' hesabi, en buyuk goreli fark (R50 1 s, 10 s, 0,1 s, R12): "
    + ", ".join(f"{x:.1e}" for x in enb["yeni"]))
yaz(f"ayni tablo ile denetcinin 'ilk kural' hesabi: en buyuk goreli fark " + ", ".join(f"{x:.2f}" for x in enb["ilk"]) + f"; R50 (1 s) farkli test {farkli_ilk}")
for k_, kod, ben in ornek:
    yaz(f"  {k_[0]}/{k_[1]}/RPT{k_[2]}: kod {kod[0] * 1000:.6f} / {kod[1] * 1000:.6f} / {kod[2] * 1000:.6f} mOhm; denetci {ben[0] * 1000:.6f} / {ben[1] * 1000:.6f} / {ben[2] * 1000:.6f}")
# ================================================================ D. ikinci tur: ek kosul (V(t*) >= V(t0) ise tanimsiz)
yaz("")
yaz("== D. ek kosul")
# D1. 'tanimli test kumesi ayni kaliyor' iddiasi: teshis4 + ilk ciktinin tablosu
t4 = {}
sure = None
for satir in open(os.path.join(KOK, "sapma", "cikti", "teshis4.txt"), encoding="utf-8"):
    m = re.match(r"(1s|10s|01s): V\(t\*\) >= V\(t0\) olan darbe (\d+); test (\d+)", satir)
    if m:
        sure = m.group(1)
        t4[sure] = {"n": int(m.group(2)), "test": int(m.group(3)), "liste": {}}
        continue
    m = re.match(r"\s+deney (\S+) hucre (\S+) RPT(\d+): darbeler \[([\d, ]+)\]", satir)
    if m and sure:
        t4[sure]["liste"][(m.group(1), m.group(2), int(m.group(3)))] = [int(x) for x in m.group(4).split(",")]
    if not satir.strip():
        sure = None
k5 = int(T[("5", "A", 4)]["k"])
yaz(f"teshis4: kosula takilan darbe 1 s {t4['1s']['n']}, 10 s {t4['10s']['n']}, 0,1 s {t4['01s']['n']}; test sayisi {[t4[s]['test'] for s in ('1s', '10s', '01s')]}; "
    f"testler {sorted({k for s in t4.values() for k in s['liste']})}")
yaz(f"ilk ciktida 5/A RPT4: k = {k5}; R50 (1 s, 10 s, 0,1 s) ve R12: {[T[('5', 'A', 4)][s] for s in ('R50_1s_ohm', 'R50_10s_ohm', 'R50_01s_ohm', 'R12_1s_ohm')]}")
for s_ in ("1s", "10s", "01s"):
    l_ = t4[s_]["liste"].get(("5", "A", 4), [])
    yaz(f"  {s_}: {k5}. ve {k5 + 1}. darbe kosula takiliyor: {k5 in l_ and k5 + 1 in l_}; takilmayan darbeler: {[d for d in range(1, 26) if d not in l_]}")
yaz(f"  S1 (12. darbenin 1 s direnci): 12. darbe 1 s listesinde: {12 in t4['1s']['liste'].get(('5', 'A', 4), [])}")
yaz(f"  ilk ciktida R50'si tanimsiz testler: {[k for k in T if T[k]['R50_1s_neden']]}; R12'si tanimsiz: {[k for k in T if T[k]['R12_1s_ohm'] == 'nan']}")
xs = [(r, float(T[('5', 'A', r)]['x'])) for r in sorted(r for (e, c, r) in T if (e, c) == ('5', 'A'))]
yaz("  5/A hucresinde set: x = " + ", ".join(f"{r}: {x:.3f}" for r, x in xs))
yaz("  (ek kosulsuz cozumlemede set 4'un noktasi bu x'te diziye girer ve onu kusatan duzeylerin aradegerlemesine katilir)")
# teshis3'teki ham orneklerden: 11.-13. darbelerde ek kosul ve yalniz dinlenme duzeltmesiyle 1 s direncinin komsu teste orani
blok, ad = [], None
for satir in open(os.path.join(KOK, "sapma", "cikti", "teshis3.txt"), encoding="utf-8").read().splitlines() + ["-- son"]:
    if satir.startswith("-- "):
        if blok:
            q = {j: (dt, v_, i_) for j, dt, v_, i_ in blok}
            jd = max(j for j in q if j < 0 and -q[j][0] >= 0.05)
            r1 = (q[10][1] - q[jd][1]) / ((q[10][2] - q[jd][2]) / 1000) * 1000
            yaz(f"  teshis3 {ad}: V(t0) {q[0][1]:.4f}; V(0,1 s) {q[1][1]:.4f}; V(1 s) {q[10][1]:.4f}; V(10 s) {q[100][1]:.4f}; ek kosula takilan sureler: "
                + ", ".join(n for n, j in (("0,1 s", 1), ("1 s", 10), ("10 s", 100)) if not q[j][1] < q[0][1])
                + f"; yalniz dinlenme duzeltmesiyle R(1 s), ilk ciktida ayni hucrenin set 2 R50'sine orani {r1 / f(('5', 'A', 2), 'R50_1s_ohm'):.1f}")
        blok, ad = [], satir.strip("- ")
        continue
    m = re.match(r"\s+j=([+-]\d+)\s+t-t0=([+-][\d.]+) s\s+V=([\d.]+)\s+I=([-\d.]+) mA", satir)
    if m and ad:
        blok.append((int(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))))
# D2. bozuk sahte veride ek kosullu ve ek kosulsuz tablo ile bagimsiz hesap
testler_b, ozet_b = oku_zip(os.path.join(KOK, "veri", "sapma1_sahte_bozuk"))
TB = {(r["deney"], r["hucre"], int(r["set"])): r for r in csv.DictReader(open(os.path.join(KOK, "cikti", "sapma1", "sahte_bozuk", "test_tablosu.csv"), encoding="utf-8"))}
yol_ks = os.path.join(KOK, "denetim", "sapma1", "cikti", "bozuk_ek_kosulsuz", "test_tablosu.csv")
TK = {(r["deney"], r["hucre"], int(r["set"])): r for r in csv.DictReader(open(yol_ks, encoding="utf-8"))} if os.path.exists(yol_ks) else None


def esit(a, b):
    return (math.isnan(a) and math.isnan(b)) or (not math.isnan(a) and not math.isnan(b) and abs(a - b) <= 1e-12 * abs(b))


yaz("bozuk sahte veri (veri/sapma1_sahte_bozuk): secilen testlerde R50 (1 s, 10 s, 0,1 s) ve R12; tablo / denetci")
for k_ in (("5", "F", 4), ("5", "F", 2), ("5", "F", 6), ("1", "D", 2), ("2,2", "C", 4)):
    C_ = ozet_b[(k_[0], k_[1])][k_[2]]
    for ad_, tablo, ek_ in (("ek kosullu (saklanan)", TB, True), ("ek kosulsuz (denetcinin calistirmasi)", TK, False)):
        if tablo is None:
            continue
        kod = [float(tablo[k_][s]) for s in sut]
        ben = r_hesap(testler_b[k_], C_, "yeni", ek=ek_)
        yaz(f"  {k_[0]}/{k_[1]}/RPT{k_[2]} {ad_}: " + " ".join(f"{x * 1000:.4f}/{y * 1000:.4f}" for x, y in zip(kod, ben))
            + f" mOhm; neden '{tablo[k_]['R50_1s_neden']}'; tuttu: {all(esit(x, y) for x, y in zip(kod, ben))}")
open(os.path.join(KOK, "denetim", "sapma1", "bagimsiz.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
