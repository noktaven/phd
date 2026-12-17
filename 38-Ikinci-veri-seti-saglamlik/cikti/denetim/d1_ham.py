# Bagimsiz denetim (adim 38, gorev 01, madde 2): ham veriden nokta denetimi. kirk_veri.py'nin hicbir islevi kullanilmaz.
# Kullanim: python d1_ham.py <veri klasoru> <cikti klasoru> <mod: secili|hepsi>
# Okunan uyeler: yalniz "... 25-pulse GITT 0.5C discharge data.csv" ve "Summary Data/Performance Summary/... Processed Data.csv"
# (ozet dosyasindan yalniz 'Ageing Sets' ve '0.1s Resistance [Ohms]' sutunlari; bozunma modu sutunlari okunmaz).
import io
import os
import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

VERI, CIKTI, MOD = sys.argv[1:4]
RE_G = re.compile(r"Expt ([\d,]+) - cell ([A-Za-z]+) - RPT(\d+) - 25-pulse GITT 0\.5C discharge data(?:\s*\(part\s*(\d+)[^)]*\))?\.csv$", re.I)
RE_O = re.compile(r"Summary Data/Performance Summary/Expt ([\d,]+) - cell ([A-Za-z]+) \((-?\d+)degC\) - Processed Data\.csv$", re.I)
SECILI = [("5", "F", 0), ("5", "F", 14), ("5", "A", 4), ("5", "A", 6), ("1", "A", 0), ("2,2", "E", 6), ("3", "D", 2), ("4", "C", 4),
          ("5", "G", 12), ("1", "K", 10), ("4", "C", 6), ("3", "A", 0)]


def envanter():
    gitt, ozet = {}, {}
    for ad in sorted(os.listdir(VERI)):
        if not ad.lower().endswith(".zip"):
            continue
        yol = os.path.join(VERI, ad)
        with zipfile.ZipFile(yol) as z:
            for n in z.namelist():
                m = RE_G.search(n)
                if m:
                    gitt.setdefault((m.group(1), m.group(2).upper(), int(m.group(3))), []).append((int(m.group(4) or 1), yol, n))
                m = RE_O.search(n)
                if m:
                    ozet[(m.group(1), m.group(2).upper())] = (yol, n, int(m.group(3)))
    return gitt, ozet


def sakli_oku(yol, uye):
    with zipfile.ZipFile(yol) as z, z.open(uye) as f:
        bas = pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), nrows=0, index_col=False)
    sut = [c for c in bas.columns if c.strip() in ("Ageing Sets", "0.1s Resistance [Ohms]")]
    assert len(sut) == 2, sut
    with zipfile.ZipFile(yol) as z, z.open(uye) as f:
        df = pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), usecols=sut, index_col=False)
    df.columns = [c.strip() for c in df.columns]
    out = {}
    for s, r in zip(pd.to_numeric(df["Ageing Sets"], errors="coerce"), pd.to_numeric(df["0.1s Resistance [Ohms]"], errors="coerce")):
        if np.isfinite(s):
            out[int(s)] = float(r)
    return out


def test_oku(parcalar):
    dfs = []
    for _, yol, uye in sorted(parcalar):
        with zipfile.ZipFile(yol) as z, z.open(uye) as f:
            dfs.append(pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"),
                                   usecols=["Time (s)", "Voltage (V)", "Current (mA)"], index_col=False))
    df = pd.concat(dfs, ignore_index=True)
    return df["Time (s)"].to_numpy(float), df["Voltage (V)"].to_numpy(float), df["Current (mA)"].to_numpy(float), len(dfs)


def darbeler(t, i):
    """Kendi tanimim: akimi -1000 mA'dan kucuk (desarj; 0,5C yaklasik -2432 mA) kesintisiz ornek dizileri; en az iki ornekli olanlar.
    (Ilk denemede en az 60 s suren diziler alinmisti; yasli hucrelerde son darbeler alt gerilim sinirinda erken kesildigi icin
    25'ten az darbe sayildi. 12. darbe icin fark etmez; sayim icin olcut gevsetildi, ilk 12 darbenin suresi ayrica yazilir.)"""
    yuk = i < -1000.0
    kenar = np.flatnonzero(np.diff(yuk.astype(int)) != 0) + 1
    bas = np.concatenate([[0], kenar])
    son = np.concatenate([kenar, [len(i)]])
    out = []
    for a, b in zip(bas, son):
        if yuk[a] and (b - a) >= 2 and abs(np.median(i[a:b]) + 2432.5) < 250.0:
            out.append((int(a), int(b)))
    return out


def R(v, i, j, jd):
    return (v[j] - v[jd]) / ((i[j] - i[jd]) / 1000.0)


def cozumle(anahtar, parcalar, dokum):
    t, v, i, npar = test_oku(parcalar)
    d = darbeler(t, i)
    o = dict(deney=anahtar[0], hucre=anahtar[1], set=anahtar[2], n_satir=len(t), n_parca=npar, n_darbe=len(d),
             nan_satir=int(np.sum(~np.isfinite(t + v + i))))
    if len(d) != 25:
        return o, ""
    a, b = d[11]
    t0 = t[a]
    o['sure_ilk12_enk'] = float(min(t[y - 1] - t[x] for x, y in d[:12]))
    o['sure_12'] = float(t[b - 1] - t[a])
    # dinlenme ornegi adaylari: (A) hemen onceki ornek; (B) t0'dan en az 0,05 s once olan son ornek
    jA = a - 1
    jB = a - 1
    while jB >= 0 and t0 - t[jB] < 0.05:
        jB -= 1
    j01 = a + int(np.argmin(np.abs(t[a:b] - (t0 + 0.1))))
    j1 = a + int(np.argmin(np.abs(t[a:b] - (t0 + 1.0))))
    o.update(a=a, t0=float(t0), ara_ornek=int(jA - jB), dt_onceki=float(t0 - t[jA]), dt_dinlenme=float(t0 - t[jB]),
             I_onceki=float(i[jA]), I_dinlenme=float(i[jB]), V_onceki=float(v[jA]), V_dinlenme=float(v[jB]),
             I_ilk=float(i[a]), V_ilk=float(v[a]), I_ikinci=float(i[a + 1]), I_darbe_ortanca=float(np.median(i[a:b])),
             dt_ilk_adim=float(t[a + 1] - t[a]), dt01=float(t[j01] - t0), dt1=float(t[j1] - t0),
             V_01=float(v[j01]), V_1=float(v[j1]),
             R_ilk=float(R(v, i, a, jB)), R_01=float(R(v, i, j01, jB)), R_1=float(R(v, i, j1, jB)),
             R_ilk_A=float(R(v, i, a, jA)), R_01_A=float(R(v, i, j01, jA)),
             dinlenme_ornek_araligi=float(np.median(np.diff(t[max(jB - 20, 0):jB + 1]))),
             dinlenme_son_aralik=float(t[jB] - t[jB - 1]),
             dinlenme_V_egim_uVs=float((v[jB] - v[jB - 5]) / (t[jB] - t[jB - 5]) * 1e6) if jB >= 5 else float("nan"))
    # sakli degerin tam olarak hangi hesaba esit oldugunu aramak icin adaylar (hepsi ilk yuk altindaki ornek cevresinde)
    Iilk = i[a] / 1000.0
    o.update(Rc_medI=float((v[a] - v[jB]) / (np.median(i[a:b]) / 1000.0)),
             Rc_rest5=float((v[a] - np.mean(v[jB - 4:jB + 1])) / Iilk),
             Rc_rest_onceki=float((v[a] - v[jB - 1]) / Iilk),
             Rc_gecis=float((v[jA] - v[jB]) / Iilk) if jA != jB else float("nan"),
             Rc_2500=float((v[a] - v[jB]) / -2.5),
             V_p2=float(v[a + 2]), V_p3=float(v[a + 3]), V_p5=float(v[a + 5]),
             egim_t0_mV_ms=float((v[jA] - v[a]) / (t[a] - t[jA])) if jA != jB else float("nan"))
    s = ""
    if dokum:
        sat = [f"{'sira':>8} {'t (s)':>14} {'t - t0 (s)':>11} {'dt (s)':>8} {'I (mA)':>11} {'V (V)':>9}  not"]
        for j in range(max(a - 3, 0), min(a + 13, len(t))):
            nt = []
            if j == jB:
                nt.append("dinlenme ornegi (t0'dan >= 0,05 s once olan son ornek)")
            if jB < j < a:
                nt.append("ara kayit (t0'a 0,05 s'den yakin)")
            if j == a:
                nt.append("ILK YUK ALTINDAKI ORNEK (t0)")
            if j == j01:
                nt.append("t0 + 0,1 s")
            if j == j1:
                nt.append("t0 + 1 s")
            dt = (t[j] - t[j - 1]) if j > 0 else float("nan")
            sat.append(f"{j:>8d} {t[j]:>14.4f} {t[j] - t0:>+11.4f} {dt:>8.4f} {i[j]:>11.3f} {v[j]:>9.5f}  {'; '.join(nt)}")
        s = "\n".join(sat)
    return o, s


def isci(g):
    anahtar, parcalar = g
    try:
        return cozumle(anahtar, parcalar, False)[0]
    except Exception as ex:
        return dict(deney=anahtar[0], hucre=anahtar[1], set=anahtar[2], hata=type(ex).__name__ + ": " + str(ex)[:80])


def main():
    gitt, ozet = envanter()
    sakli = {k: sakli_oku(y, u) for k, (y, u, T) in ozet.items()}
    if MOD == "secili":
        Y = []
        for k in SECILI:
            o, s = cozumle(k, gitt[k], True)
            rs = sakli[(k[0], k[1])].get(k[2], float("nan"))
            Y.append(f"### deney {k[0]}, hucre {k[1]} ({ozet[(k[0], k[1])][2]} C), set {k[2]}: satir {o['n_satir']}, darbe {o['n_darbe']}, parca {o['n_parca']}; 12. darbenin suresi {o.get('sure_12', float('nan')):.1f} s, ilk 12 darbenin en kisasi {o.get('sure_ilk12_enk', float('nan')):.1f} s")
            if o["n_darbe"] != 25:
                Y.append("   darbe sayisi 25 degil")
                continue
            Y.append(s)
            Y.append(f"   dinlenme ornegi: t0'dan {o['dt_dinlenme']:.4f} s once, V = {o['V_dinlenme']:.5f} V, I = {o['I_dinlenme']:.3f} mA; ara kayit sayisi {o['ara_ornek']}"
                     f" (hemen onceki ornek t0'dan {o['dt_onceki']:.4f} s once, V = {o['V_onceki']:.5f}); dinlenmede ornekleme araligi (ortanca) {o['dinlenme_ornek_araligi']:.3f} s;"
                     f" dinlenme sonu egimi {o['dinlenme_V_egim_uVs']:+.1f} uV/s")
            Y.append(f"   ilk yuk altindaki ornek: I = {o['I_ilk']:.2f} mA (darbe ortancasi {o['I_darbe_ortanca']:.2f}), V = {o['V_ilk']:.5f}; sonraki ornek {o['dt_ilk_adim']:.4f} s sonra")
            Y.append(f"   R_ilk = {o['R_ilk'] * 1e3:.3f} mOhm | R(t0+{o['dt01']:.3f} s) = {o['R_01'] * 1e3:.3f} | R(t0+{o['dt1']:.3f} s) = {o['R_1'] * 1e3:.3f} | SAKLI = {rs * 1e3:.3f} mOhm")
            Y.append(f"   oranlar: R_ilk/sakli = {o['R_ilk'] / rs:.4f}; R_01/sakli = {o['R_01'] / rs:.4f}; R_1/sakli = {o['R_1'] / rs:.4f};"
                     f" (dinlenme = hemen onceki ornek alinirsa R_ilk/sakli = {o['R_ilk_A'] / rs:.4f})")
            Y.append("")
        open(os.path.join(CIKTI, "d1_ham_secili.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
        print("\n".join(Y))
    else:
        gor = sorted(gitt.items())
        with ProcessPoolExecutor(max_workers=4) as ex:
            son = list(ex.map(isci, gor, chunksize=1))
        D = pd.DataFrame(son)
        D["R_sakli"] = [sakli.get((r.deney, r.hucre), {}).get(r.set, float("nan")) for r in D.itertuples()]
        D["sicaklik"] = [ozet[(r.deney, r.hucre)][2] for r in D.itertuples()]
        D.to_csv(os.path.join(CIKTI, "d1_ham_hepsi.csv"), index=False)
        print("test", len(D), "25 darbeli", int((D.n_darbe == 25).sum()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
