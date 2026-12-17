# Adım 36 (sonradan): sıcaklık katmanı içinde koşullar arası fark / eş hücre saçılımı. Kural: ..\kural.md (hesaptan önce yazıldı).
# Girdi: kit_cu_R.csv kit_kosul.csv (ana veri seti; yalnız çevrim koşulları) nokta_tablosu.csv test_tablosu.csv (ikinci veri seti) <çıktı klasörü>
# Yeni direnç çıkarımı yok; ham ölçüm dosyası açılmaz. Önce makaledeki katmansız sayılar yeniden üretilir; tutmazsa betik durur.
import json
import math
import os
import sys

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
CU, KOSUL, NOKTA, TEST, CIKTI = sys.argv[1:6]
KAT = 0.0196
B = 10000
TOHUM = 20261126
satirlar = []
J = {}


def yaz(s=""):
    print(s)
    satirlar.append(s)


# ---------- ortak istatistik ----------
def ozet(e):
    """e: sütunlar kos (koşul), kat (katman), z. Koşul başına n, ortalama, SSW."""
    g = e.groupby("kos", sort=True)
    o = pd.DataFrame({"n": g.z.size(), "ort": g.z.mean(), "ssw": g.z.apply(lambda s: float(((s - s.mean()) ** 2).sum())), "kat": g.kat.first()})
    return o


def katmansiz(o):
    N, K = int(o.n.sum()), len(o)
    sw = math.sqrt(o.ssw.sum() / (N - K))
    sb = float(o.ort.std(ddof=1))
    nbar = K / float((1.0 / o.n).sum())
    return dict(K=K, N=N, sw=sw, sb=sb, r=sb / sw, nbar=nbar, beklenen=1 / math.sqrt(nbar))


def ic_yayilma(ort, kat, n=None, ssw=None):
    """Katman içi yayılma: σb,iç² = ΣT Σc (ort_c − m_T)² / ΣT (K_T − 1), K_T ≥ 2 olan katmanlar."""
    ss, df = 0.0, 0
    for t in np.unique(kat):
        m = ort[kat == t]
        if len(m) >= 2:
            ss += float(((m - m.mean()) ** 2).sum())
            df += len(m) - 1
    return (math.sqrt(ss / df) if df > 0 else float("nan")), df


def F_katmanli(e, katmanlar):
    """F_iç: katman içi koşullar arası kareler ort. / katman içi koşul içi kareler ort.; yalnız verilen katmanlar."""
    ssb = ssw = 0.0
    dfb = dfw = 0
    for t in katmanlar:
        d = e[e.kat == t]
        zt = d.z.mean()
        g = d.groupby("kos").z
        ssb += float((g.size() * (g.mean() - zt) ** 2).sum())
        ssw += float(((d.z - g.transform("mean")) ** 2).sum())
        dfb += g.ngroups - 1
        dfw += len(d) - g.ngroups
    return (ssb / dfb) / (ssw / dfw), dfb, dfw


def perm_katmanli(e, katmanlar, rng):
    """Katmanlı permütasyon: her katmanda hücre değerleri o katmanın koşullarına, hücre sayıları korunarak yeniden dağıtılır."""
    F, dfb, dfw = F_katmanli(e, katmanlar)
    yapi = []
    for t in katmanlar:
        d = e[e.kat == t].sort_values("kos")
        v = d.z.values.astype(float)
        boy = d.groupby("kos", sort=True).size().values
        bas = np.concatenate([[0], np.cumsum(boy)[:-1]])
        sst = float(((v - v.mean()) ** 2).sum())
        yapi.append((v, boy, bas, v.mean(), sst))
    say = 0
    for _ in range(B):
        ssb = ssw = 0.0
        for v, boy, bas, ort, sst in yapi:
            p = v[rng.permutation(len(v))]
            gm = np.add.reduceat(p, bas) / boy
            b = float((boy * (gm - ort) ** 2).sum())
            ssb += b
            ssw += sst - b
        Fs = (ssb / dfb) / (ssw / dfw) if ssw > 0 else float("inf")
        if Fs >= F * (1 - 1e-12):
            say += 1
    return F, (1 + say) / (B + 1), dfb, dfw


def boot_ic(o, rng):
    """Katmanlı koşul bootstrap'ı: r_iç = σb,iç / σw (σw çekilen bütün koşullardan)."""
    kat = o.kat.values
    n, ort, ssw = o.n.values.astype(float), o.ort.values, o.ssw.values
    idx_kat = [np.where(kat == t)[0] for t in np.unique(kat)]
    deger, atilan = [], 0
    for _ in range(B):
        sec = np.concatenate([ix[rng.integers(0, len(ix), len(ix))] for ix in idx_kat])
        sw2 = ssw[sec].sum() / (n[sec] - 1).sum()
        if sw2 <= 0:
            atilan += 1
            continue
        sbi, df = ic_yayilma(ort[sec], kat[sec])
        deger.append(sbi / math.sqrt(sw2))
    lo, hi = np.percentile(deger, [2.5, 97.5])
    return float(lo), float(hi), atilan


def holm(p):
    ad = sorted(p, key=lambda k: p[k])
    m, son, c = len(ad), 0.0, {}
    for i, k in enumerate(ad):
        son = max(son, min(1.0, (m - i) * p[k]))
        c[k] = son
    return c


def cozumle(e, etiket, v, l, birincil):
    """e: bir düzeye giren hücreler (kos, kat, z). Katmansız, katman içi, katman başına."""
    o = ozet(e)
    ks = katmansiz(o)
    kat_say = o.groupby("kat").size()
    katki = [t for t in kat_say.index if kat_say[t] >= 2]
    sbi, df = ic_yayilma(o.ort.values, o.kat.values)
    r_ic = sbi / ks["sw"]
    F, p, dfb, dfw = perm_katmanli(e, katki, np.random.default_rng([TOHUM, 1, v, l]))
    lo, hi, atilan = boot_ic(o, np.random.default_rng([TOHUM, 2, v, l]))
    yaz(f"  {etiket}: K={ks['K']} N={ks['N']} sigma_w={ks['sw']:.4f} | katmansiz sigma_b={ks['sb']:.4f} r={ks['r']:.3f} | "
        f"katman ici sigma_b={sbi:.4f} (sd {df}) r_ic={r_ic:.3f} [{lo:.3f}; {hi:.3f}] F_ic={F:.3f} p={p:.4f} | beklenen (etki yokken) {ks['beklenen']:.3f}"
        + (f" | bootstrap atilan {atilan}" if atilan else "") + ("  <-- BIRINCIL" if birincil else ""))
    kayit = dict(ks, sb_ic=sbi, sd_ic=df, r_ic=r_ic, r_ic_aralik=[lo, hi], F_ic=F, p_ic=p, dfb=dfb, dfw=dfw, katki_veren_katman=[str(t) for t in katki], boot_atilan=atilan, katman={})
    pk = {}
    for ti, t in enumerate(sorted(kat_say.index)):
        ot = o[o.kat == t]
        Kt, Nt = len(ot), int(ot.n.sum())
        swt = math.sqrt(ot.ssw.sum() / (Nt - Kt)) if Nt > Kt else float("nan")
        sbt = float(ot.ort.std(ddof=1)) if Kt >= 2 else float("nan")
        k = dict(K=Kt, N=Nt, sw=swt, sb=sbt, r=(sbt / swt if Kt >= 2 and swt > 0 else float("nan")), ort_enk=float(ot.ort.min()), ort_enb=float(ot.ort.max()))
        if Kt >= 4:
            Ft, pt, _, _ = perm_katmanli(e, [t], np.random.default_rng([TOHUM, 3, v, l, ti]))
            k.update(F=Ft, p=pt)
            pk[str(t)] = pt
        kayit["katman"][str(t)] = k
    hp = holm(pk) if pk else {}
    for t, k in kayit["katman"].items():
        if t in hp:
            k["p_holm"] = hp[t]
        yaz(f"      katman {t}: K={k['K']} N={k['N']} sigma_w={k['sw']:.4f} sigma_b={k['sb']:.4f} r={k['r']:.3f} kosul ort. {k['ort_enk']:.3f}..{k['ort_enb']:.3f}"
            + (f" F={k['F']:.3f} p={k['p']:.4f} Holm p={k['p_holm']:.4f}" if "p" in k else " (betimsel)"))
    return kayit


# ---------- ana veri seti ----------
QS = (0.10, 0.20, 0.30)
K = pd.read_csv(KOSUL)


def ana_duzeyler(duzelt):
    M = pd.read_csv(CU)
    eksik = 0
    if duzelt:
        ok = M.t_pls.notna()
        M.loc[ok, "R_1s"] = M.loc[ok, "R_1s"] * np.exp(KAT * (M.loc[ok, "t_pls"] - 25.0))
    m = M[M.soc == 50].dropna(subset=["R_1s", "cap_Ah"]).merge(K, on="parameter_id").sort_values(["hucre", "cu"])
    m = m[m.tur == "cevrim"]
    assert m.parameter_id.max() <= 64 and m.parameter_id.nunique() == 48
    eksik = int(m.t_pls.isna().sum())
    g = m.groupby("hucre")
    m = m.assign(x=1 - m.cap_Ah / g.cap_Ah.transform("first"), z=np.log(m.R_1s) - np.log(g.R_1s.transform("first")))
    rows = []
    for hc, d in m.groupby("hucre"):
        xs = np.maximum.accumulate(d.x.values)
        zs = d.z.values
        r = d.iloc[0]
        for q in QS:
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            w = (q - xs[j - 1]) / (xs[j] - xs[j - 1])
            rows.append(dict(hucre=hc, kos=int(r.parameter_id), kat=float(r["T"]), q=q, z=zs[j - 1] + w * (zs[j] - zs[j - 1])))
    L = pd.DataFrame(rows)
    return L, eksik, len(m), m


def giren(L, q):
    e = L[L.q == q]
    return e[e.groupby("kos").z.transform("size") >= 2].copy()


yaz("ADIM 36 (SONRADAN): sicaklik katmani icinde kosullar arasi fark / es hucre saciliimi")
yaz("Kural: kural.md (hesaptan once yazildi). Karar: katmanli permutasyon p < 0.05; ana sette surum D, L = 0.30; ikinci sette L = 0.20.")
yaz()
yaz("=== ANA VERI SETI (yalniz cevrim kosullari; katman = yaslandirma sicakligi) ===")
J["ana"] = {}
for v, (ad, duzelt) in enumerate((("H (duzeltmesiz, makaledeki gibi)", False), ("D (25 C'ye duzeltilmis; kararin okundugu)", True))):
    L, eksik, nsatir, m = ana_duzeyler(duzelt)
    yaz(f"-- surum {ad}: kullanilan olcum {nsatir}, darbe sicakligi eksik {eksik}")
    if duzelt:
        tp = m.t_pls.dropna()
        yaz(f"   darbe sicakligi (t_pls): en kucuk {tp.min():.2f} ortanca {tp.median():.2f} en buyuk {tp.max():.2f}; |t-25| > 2 olan olcum {int(((tp - 25).abs() > 2).sum())}")
    J["ana"]["D" if duzelt else "H"] = {}
    for l, q in enumerate(QS):
        e = giren(L, q)
        if not duzelt:
            ks = katmansiz(ozet(e))
            bek = {0.10: (48, 1.22), 0.20: (44, 1.84), 0.30: (33, 3.59)}[q]
            assert ks["K"] == bek[0] and round(ks["r"], 2) == bek[1], f"makaledeki sayi yeniden uretilemedi: q={q} K={ks['K']} r={ks['r']:.4f}"
        J["ana"]["D" if duzelt else "H"][f"{q:.2f}"] = cozumle(e, f"L={q:.2f}", v, l, birincil=(duzelt and q == 0.30))
yaz("   (surum H'de makaledeki katmansiz oranlar 1.22 / 1.84 / 3.59 ve kosul sayilari 48 / 44 / 33 yeniden uretildi)")

# ---------- ikinci veri seti ----------
yaz()
yaz("=== IKINCI VERI SETI (LG M50T; katman = yaslandirma sicakligi = duzenek); L = 0.20; sicaklik duzeltmesi yok ===")
P = pd.read_csv(NOKTA, dtype={"deney": str, "hucre": str})
P = P[P.olcu == "ana"].copy()
T = pd.read_csv(TEST, dtype={"deney": str, "hucre": str})


def z_at(x, z, Lv):
    for j in range(len(x) - 1):
        if x[j] < Lv - 1e-9 and x[j + 1] >= Lv - 1e-9:
            w = min(max((Lv - x[j]) / (x[j + 1] - x[j]), 0.0), 1.0)
            return z[j] + w * (z[j + 1] - z[j])
    return None


def ikinci_duzey(P, Lv):
    rows = []
    for (dy, hc), d in P.groupby(["deney", "hucre"]):
        d = d.sort_values("set")
        zz = z_at(d.x.values, d.z.values, Lv)
        if zz is not None:
            rows.append(dict(hucre=f"{dy}/{hc}", kos=f"{dy}/{int(d.sicaklik.iloc[0])}", kat=int(d.sicaklik.iloc[0]), z=zz))
    e = pd.DataFrame(rows)
    return e[e.groupby("kos").z.transform("size") >= 2].copy()


e = ikinci_duzey(P, 0.20)
ks = katmansiz(ozet(e))
Fk, _, _ = F_katmanli(e.assign(kat=0), [0])
assert ks["K"] == 7 and ks["N"] == 18 and round(ks["sw"], 4) == 0.0145 and round(ks["sb"], 4) == 0.0989 and round(ks["r"], 3) == 6.814 and round(Fk, 3) == 131.637, \
    f"plan ciktisi yeniden uretilemedi: {ks} F={Fk}"
yaz("-- ek kosullu cozumleme (kararlarin okundugu): plan ciktisi yeniden uretildi (K=7 N=18 sigma_w=0.0145 sigma_b=0.0989 r=6.814 F=131.637)")
J["ikinci"] = {"0.20": cozumle(e, "L=0.20", 2, 1, birincil=True)}
yaz("      kosul ortalamalari: " + "; ".join(f"{k} {v:.3f} (n={n})" for k, v, n in zip(ozet(e).index, ozet(e).ort, ozet(e).n)))

sap = T[(T.sic_ortanca - 25).abs() > 2]
yaz(f"-- duyarlilik: sicaklik ortancasi 25 C'den 2 C'den cok sapan test {len(sap)} (beklenen 6): "
    + "; ".join(f"deney {r.deney} hucre {r.hucre} set {int(r.set)} ({r.sic_ortanca:.1f} C, x={r.x:.3f})" for r in sap.itertuples()))
anahtar = set(zip(sap["deney"], sap["hucre"], sap["set"]))
dusen = sorted({(d, h) for d, h, s in anahtar if s == 0})
P2 = P[[(d, h, s) not in anahtar for d, h, s in zip(P["deney"], P["hucre"], P["set"])]]
P2 = P2[[(d, h) not in dusen for d, h in zip(P2.deney, P2.hucre)]]
yaz(f"   atlanan nokta {len(P) - len(P2)}; set 0'i atlandigi icin dusen hucre {len(dusen)}: {dusen}")
e2 = ikinci_duzey(P2, 0.20)
J["ikinci_duyarlilik"] = {"0.20": cozumle(e2, "L=0.20, sapan testler atlanarak", 3, 1, birincil=False), "atlanan_test": len(sap), "dusen_hucre": [list(x) for x in dusen]}
degisen = int((~np.isclose(e.set_index("hucre").z.reindex(e2.hucre).values, e2.z.values, equal_nan=False)).sum()) if len(e2) else -1
yaz(f"   L=0.20'ye giren hucre {len(e)} -> {len(e2)}; z(0.20) degeri degisen hucre {degisen}")

# ---------- okuma ----------
yaz()
yaz("=== OKUMA (kural.md) ===")
a = J["ana"]["D"]["0.30"]
b = J["ikinci"]["0.20"]
J["karar"] = {"ana": "katman icinde de suruyor" if a["p_ic"] < 0.05 else "katman icinde gosterilemedi",
              "ikinci": "katman icinde de suruyor" if b["p_ic"] < 0.05 else "katman icinde gosterilemedi"}
yaz(f"Ana veri seti (surum D, L=0.30): katmanli permutasyon p={a['p_ic']:.4f} -> {J['karar']['ana']}; r_ic={a['r_ic']:.2f} [{a['r_ic_aralik'][0]:.2f}; {a['r_ic_aralik'][1]:.2f}], katmansiz r={a['r']:.2f} (surum H katmansiz 3.59)")
yaz(f"Ikinci veri seti (L=0.20): katmanli permutasyon p={b['p_ic']:.4f} -> {J['karar']['ikinci']}; r_ic={b['r_ic']:.2f} [{b['r_ic_aralik'][0]:.2f}; {b['r_ic_aralik'][1]:.2f}], katmansiz r={b['r']:.2f}")
yaz("Ikinci veri setinde yon hesaptan once biliniyordu (kural.md, 'Hesaptan once bilinenler'); o karar dogrulayici degildir.")

os.makedirs(CIKTI, exist_ok=True)
open(os.path.join(CIKTI, "sicaklik_ici.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(satirlar) + "\n")
json.dump(J, open(os.path.join(CIKTI, "sicaklik_ici.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
