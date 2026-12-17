# Adım 38 (sonradan): ikinci veri setinde dış doğrulama (B2) ve tek koşula bağlılık (B3). Kural: ..\kural.md (hesaptan önce yazıldı).
# Dondurulmuş katmanlar DEĞİŞTİRİLMEDEN içe aktarılır: kirk_veri (okuma, ek koşullu), kirk_ist (istatistik), cozumle (hücre listesi).
# Kullanım: python saglamlik.py <32-Kirkaldy-cozumleme\betik\sapma1> <veri klasörü (zip'ler)> <çıktı klasörü>
import io
import json
import math
import os
import sys
import zipfile

BETIK, VERI, CIKTI = sys.argv[1:4]
sys.path.insert(0, BETIK)
import numpy as np
import pandas as pd
import kirk_veri as kv
import kirk_ist as ki
import cozumle as cz

SAKLI_SUTUN = "0.1s Resistance"
satirlar = []
J = {}


def yaz(s=""):
    print(s)
    satirlar.append(s)


def sakli_oku(zyol, uye):
    with zipfile.ZipFile(zyol) as z, z.open(uye) as f:
        df = pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), index_col=False)
    cols = [c for c in df.columns if SAKLI_SUTUN.lower() in c.lower()]
    assert len(cols) == 1, f"sakli sutun sayisi {len(cols)}"
    s = pd.to_numeric(df[kv.OZET_SET], errors="coerce").to_numpy(float)
    r = pd.to_numeric(df[cols[0]], errors="coerce").to_numpy(float)
    return {int(a): float(b) for a, b in zip(s, r) if np.isfinite(a)}, cols[0]


def ozet_sayi(v):
    v = np.asarray(v, float)
    if len(v) == 0:
        return "n=0"
    return f"n={len(v)} ortanca={np.median(v):.4f} [%2.5 {np.percentile(v, 2.5):.4f}; %97.5 {np.percentile(v, 97.5):.4f}] enk={v.min():.4f} enb={v.max():.4f}"


def hucre_kur(hucreler0, Rs):
    """Rs: {(e, c): {set: R}}. Ana plan 3.7/4.1 düzeniyle hücre listesi (hücre sırası hucreler0'daki gibi)."""
    out = []
    for h in hucreler0:
        R = Rs.get((h["e"], h["c"]), {})
        R0 = R.get(0, float("nan"))
        if not (np.isfinite(R0) and R0 > 0):
            continue
        dizi = []
        for (r, x, _z) in X_TUM[(h["e"], h["c"])]:
            v = R.get(r, float("nan"))
            if np.isfinite(v) and v > 0:
                dizi.append((r, x, float(math.log(v / R0))))
        out.append({"e": h["e"], "c": h["c"], "T": h["T"], "kos": h["kos"], "dizi": dizi})
    return out


def A20(hucreler, rng):
    g = ki.duzey_gruplari(hucreler, 0.20)
    diziler = [v for _, v in g]
    a = ki.anova(diziler)
    if a["K"] >= 2:
        F, p = ki.perm_p(diziler, rng)
    else:
        F, p = float("nan"), float("nan")
    return dict(K=a["K"], N=a["N"], sw=a["sw"], sb=a["sb"], r=a["r"], F=F, p=p, kosul=[(k, len(v), float(np.mean(v))) for k, v in g])


def tam_cozumle(hucreler, ad):
    A = ki.cozumle_A(hucreler, 0)
    B = ki.cozumle_B(hucreler, 0)
    D = ki.cozumle_D(hucreler, 0)
    yaz(f"-- {ad}: hucre {len(hucreler)}; set 0 disi nokta {sum(len(h['dizi']) - 1 for h in hucreler)}")
    for L in ("0.10", "0.15", "0.20"):
        a = A["duzey"][L]
        yaz(f"   A L={L}: K={a['K']} N={a['N']} sigma_w={a['sw']:.4f} sigma_b={a['sb']:.4f} r={a['r']:.3f} [{a['r_boot'][0]:.3f}; {a['r_boot'][1]:.3f}] p={a['p']:.4f}")
    b = A["buyume"]
    yaz(f"   A1: {A['A1']}; A2: {A['A2']} (D={b['D']:.3f} [{b['D_aralik'][0]:.3f}; {b['D_aralik'][1]:.3f}], K_S={b['K_S']})")
    for dl, d in B["dilim"].items():
        yaz(f"   B {dl}: n={d['n']} K_s={d['K_s']} RMSE={d['rmse']:.2f}% F'={d['Fd']:.2f}% Q'={d['Qd']:.3f} [{d['Qd_aralik'][0]:.3f}; {d['Qd_aralik'][1]:.3f}] -> {d['karar']}; "
            f"es hucre tabani {d['rmse_es_hucre']:.2f}% (oran {d['rmse'] / d['rmse_es_hucre']:.2f})")
    for th, d in D["esik"].items():
        yaz(f"   D {th} R0: ulasan {d['ulasan']} K={d['K']} ort. x {d['ort_enk']:.3f}-{d['ort_enb']:.3f} oran {d['oran']:.3f} p={d['p']:.4f}" if d["K"] >= 2 and d["p"] is not None and np.isfinite(d["p"])
            else f"   D {th} R0: ulasan {d['ulasan']} K={d['K']} (p tanimsiz)")
    yaz(f"   D1: birincil esik {D['birincil']} -> {D['D1']}")
    Bk = {dl: {k: d[k] for k in ("n", "K_s", "rmse", "Fd", "Qd", "Qd_aralik", "karar", "rmse_es_hucre")} for dl, d in B["dilim"].items()}
    return dict(A={L: {k: A["duzey"][L][k] for k in ("K", "N", "sw", "sb", "r", "p", "r_boot")} for L in ("0.10", "0.15", "0.20")},
                A1=A["A1"], A2=A["A2"], buyume={k: b[k] for k in ("K_S", "D", "D_aralik")}, B=Bk,
                D={th: {k: d[k] for k in ("K", "ulasan", "ort_enk", "ort_enb", "oran", "p")} for th, d in D["esik"].items()},
                D1=D["D1"], D_birincil=D["birincil"])


def main():
    global X_TUM
    assert kv.EK_KOSUL, "ek kosullu calistirilmali"
    V = kv.veri_kur(VERI, 4)
    hucreler0, sayim = cz.hucre_listesi(V, "ana")
    yaz("ADIM 38 (SONRADAN): ikinci veri setinde dis dogrulama (B2) ve tek kosula baglilik (B3). Kural: kural.md")
    yaz(f"okuma katmani: test {len(V['test'])}, hucre {len(V['hucre'])}; ana olcu: hucre {sayim['hucre']}, set 0 disi nokta {sayim['nokta_set0_disi']}, atlanan test {sayim['atlanan_z_tanimsiz']}")
    # yeniden üretim denetimi (tam veri)
    A0 = ki.cozumle_A(hucreler0, 0)
    B0 = ki.cozumle_B(hucreler0, 0)
    D0 = ki.cozumle_D(hucreler0, 0)
    a20 = A0["duzey"]["0.20"]
    assert round(a20["r"], 3) == 6.814 and round(B0["dilim"]["x>0.20"]["Qd"], 3) == 5.652 and round(D0["esik"]["1.5"]["p"], 4) == 0.0208, "plan ciktisi yeniden uretilemedi"
    yaz("plan ciktisi yeniden uretildi: L=0.20 r=6.814; x>0.20 Q'=5.652; D1 p=0.0208")

    # ================= Bölüm 1 (B2) =================
    yaz()
    yaz("=== BOLUM 1 (B2): 12. darbenin 0,1 s direnci, bizim hesap / veri setindeki sakli deger ===")
    env = V["env"]
    sakli, sutun_adi = {}, None
    for (e, c), (uye, T) in sorted(env["ozet"].items()):
        sakli[(e, c)], sutun_adi = sakli_oku(env["zip"][e], uye)
    yaz(f"sakli sutun: '{sutun_adi}'; hucre {len(sakli)}; sonlu ve > 0 deger {sum(1 for d in sakli.values() for v in d.values() if np.isfinite(v) and v > 0)}")
    bizim = {}
    X_TUM = {}
    for (e, c, r), o in V["test"].items():
        if not o.get("gecerli"):
            continue
        bizim.setdefault((e, c), {})[r] = float(o["R"]["01s"][11])
    for h in hucreler0:
        testler = sorted(r for (ee, cc, r) in V["test"] if ee == h["e"] and cc == h["c"])
        X_TUM[(h["e"], h["c"])] = [(r, float(V["test"][(h["e"], h["c"], r)]["x"]), 0.0) for r in testler
                                   if np.isfinite(V["test"][(h["e"], h["c"], r)].get("x", float("nan")))]
    satir = []
    eslesmeyen = {"bizim_tanimsiz": 0, "sakli_yok_ya_da_gecersiz": 0}
    for (e, c, r), o in sorted(V["test"].items()):
        if not o.get("gecerli"):
            continue
        rb = bizim[(e, c)].get(r, float("nan"))
        rs = sakli.get((e, c), {}).get(r, float("nan"))
        okb, oks = np.isfinite(rb) and rb > 0, np.isfinite(rs) and rs > 0
        if not okb:
            eslesmeyen["bizim_tanimsiz"] += 1
        if not oks:
            eslesmeyen["sakli_yok_ya_da_gecersiz"] += 1
        satir.append(dict(deney=e, hucre=c, sicaklik=V["hucre"][(e, c)]["T"], set=r, x=o["x"], gecis=int(o["gecis_kaydi_darbe"] > 0),
                          R_bizim=rb, R_sakli=rs, cift=int(okb and oks)))
    Tb = pd.DataFrame(satir)
    Tb.to_csv(os.path.join(CIKTI, "b2_test_karsilastirma.csv"), index=False)
    C = Tb[Tb.cift == 1].copy()
    C["oran"] = C.R_bizim / C.R_sakli
    yaz(f"test {len(Tb)}; cift {len(C)}; eslesmeyen: {eslesmeyen}")
    yaz(f"R_bizim / R_sakli, hepsi: {ozet_sayi(C.oran)}")
    for g_, d in C.groupby("gecis"):
        yaz(f"   kayit bicimi {'gecis kayitli' if g_ else 'gecis kayitsiz'}: {ozet_sayi(d.oran)}")
    mg = C.groupby("gecis").oran.median()
    bicim_farki = float(mg.get(1, np.nan) / mg.get(0, np.nan) - 1) if (0 in mg.index and 1 in mg.index) else float("nan")
    yaz(f"   ortancalarin orani (kayitli / kayitsiz) - 1 = {bicim_farki:+.4f} -> " + ("KAYIT BICIMI FARKI SURUYOR (> %3)" if abs(bicim_farki) > 0.03 else "kayit bicimi farki %3'un icinde"))
    for ad in ("sicaklik", "deney"):
        for g_, d in C.groupby(ad):
            yaz(f"   {ad} {g_}: {ozet_sayi(d.oran)}")
    # z farkı
    zs = []
    for (e, c), d in C.groupby(["deney", "hucre"]):
        d = d.sort_values("set")
        if d.set.iloc[0] != 0:
            continue
        b0, s0, g0 = d.R_bizim.iloc[0], d.R_sakli.iloc[0], d.gecis.iloc[0]
        for r_ in d.iloc[1:].itertuples():
            zs.append(dict(deney=e, hucre=c, set=r_.set, x=r_.x, gecis0=g0, gecis=r_.gecis,
                           z_bizim=math.log(r_.R_bizim / b0), z_sakli=math.log(r_.R_sakli / s0)))
    Z = pd.DataFrame(zs)
    Z["dz"] = Z.z_bizim - Z.z_sakli
    Z.to_csv(os.path.join(CIKTI, "b2_z_karsilastirma.csv"), index=False)
    med = float(Z.dz.median())
    p95 = float(np.percentile((Z.dz - med).abs(), 95))
    yaz(f"dz = z_bizim - z_sakli (set 0 disi, n={len(Z)}): ortanca {med:+.4f}; |dz - ortanca| %95 yuzdeligi {p95:.4f}; en buyuk |dz| {Z.dz.abs().max():.4f}; korelasyon {Z.z_bizim.corr(Z.z_sakli):.4f}")
    for (g0, g1), d in Z.groupby(["gecis0", "gecis"]):
        yaz(f"   set 0 {'kayitli' if g0 else 'kayitsiz'} -> test {'kayitli' if g1 else 'kayitsiz'}: n={len(d)} dz ortanca {d.dz.median():+.4f} [%2.5 {np.percentile(d.dz, 2.5):+.4f}; %97.5 {np.percentile(d.dz, 97.5):+.4f}]")
    en = Z.reindex(Z.dz.abs().sort_values(ascending=False).index).head(5)
    yaz("   en buyuk |dz| bes test: " + "; ".join(f"deney {r_.deney} hucre {r_.hucre} set {r_.set} (x={r_.x:.3f}, dz={r_.dz:+.3f})" for r_ in en.itertuples()))
    boz = Tb[(Tb.deney == "5") & (Tb.hucre == "A")].sort_values("set")
    yaz("   bozuk testin hucresi (deney 5, hucre A), sakli deger (mOhm), set sirasiyla: " + "; ".join(f"set {int(r_.set)}: {r_.R_sakli * 1000:.2f}" + ("" if r_.cift else " (bizimki tanimsiz)") for r_ in boz.itertuples()))
    # saklı dirençle A, L = 0,20
    hs = hucre_kur(hucreler0, sakli)
    hb = hucre_kur(hucreler0, bizim)
    As = A20(hs, np.random.default_rng([20261126, 38, 100]))
    Ab = A20(hb, np.random.default_rng([20261126, 38, 101]))
    yaz(f"A, L=0.20, sakli direncle (12. darbe, 0,1 s): K={As['K']} N={As['N']} sigma_w={As['sw']:.4f} sigma_b={As['sb']:.4f} r={As['r']:.3f} F={As['F']:.3f} p={As['p']:.4f}")
    yaz(f"A, L=0.20, bizim 12. darbe 0,1 s direncimizle:    K={Ab['K']} N={Ab['N']} sigma_w={Ab['sw']:.4f} sigma_b={Ab['sb']:.4f} r={Ab['r']:.3f} F={Ab['F']:.3f} p={Ab['p']:.4f}")
    yaz("   kosul ortalamalari (sakli | bizim): " + "; ".join(f"{k[0]}/{k[1]} {m:.3f} | {dict((kk, mm) for kk, _, mm in Ab['kosul']).get(k, float('nan')):.3f}" for k, _, m in As["kosul"]))
    if abs(med) <= 0.02 and p95 <= 0.05 and As["p"] < 0.05:
        okuma = "dogrulandi"
    elif abs(med) > 0.05 or not (As["p"] < 0.05):
        okuma = "dogrulanmadi"
    else:
        okuma = "kismen"
    yaz(f"OKUMA (B2): {okuma}  [olcutler: |ortanca dz| <= 0.02: {abs(med) <= 0.02}; %95 yuzdelik <= 0.05: {p95 <= 0.05}; sakli direncle p < 0.05: {As['p'] < 0.05}]")
    J["B2"] = dict(cift=len(C), eslesmeyen=eslesmeyen, oran_ortanca=float(C.oran.median()), bicim_farki=bicim_farki, dz_ortanca=med, dz_p95=p95, dz_enb=float(Z.dz.abs().max()),
                   A_sakli={k: As[k] for k in ("K", "N", "sw", "sb", "r", "F", "p")}, A_bizim={k: Ab[k] for k in ("K", "N", "sw", "sb", "r", "F", "p")}, okuma=okuma)

    # ================= Bölüm 2 (B3) =================
    yaz()
    yaz("=== BOLUM 2 (B3): tek kosula ve tek olcume baglilik (ana olcu, ek kosullu) ===")
    g20 = ki.duzey_gruplari(hucreler0, 0.20)
    yaz(f"tam veri, L=0.20: K={a20['K']} N={a20['N']} sigma_w={a20['sw']:.4f} sigma_b={a20['sb']:.4f} r={a20['r']:.3f} p={a20['p']:.4f}")
    J["B3"] = {"LOO": []}
    for j, (kos, _) in enumerate(g20):
        a = A20([h for h in hucreler0 if h["kos"] != kos], np.random.default_rng([20261126, 38, j]))
        yaz(f"   K{j + 1}: kosul {kos[0]}/{kos[1]} cikarildi: K={a['K']} N={a['N']} sigma_w={a['sw']:.4f} sigma_b={a['sb']:.4f} r={a['r']:.3f} p={a['p']:.4f}")
        J["B3"]["LOO"].append(dict(cikan=list(kos), **{k: a[k] for k in ("K", "N", "sw", "sb", "r", "F", "p")}))
    rs_ = [d["r"] for d in J["B3"]["LOO"]]
    ps_ = [d["p"] for d in J["B3"]["LOO"]]
    J["B3"]["A1_okuma"] = "A1 tek kosula bagli degil" if max(ps_) < 0.05 else "A1 tek kosula bagli"
    yaz(f"   oran araligi K1-K7: {min(rs_):.2f} - {max(rs_):.2f}; en buyuk p {max(ps_):.4f} -> {J['B3']['A1_okuma']}")
    yaz()
    J["B3"]["tam"] = tam_cozumle(hucreler0, "tam veri (karsilastirma icin)")
    J["B3"]["V1"] = tam_cozumle([h for h in hucreler0 if h["kos"] != ("5", 40)], "V1: kosul 5/40 C cikarildi")
    J["B3"]["V2"] = tam_cozumle([h for h in hucreler0 if h["kos"] not in (("5", 40), ("3", 10))], "V2: kosul 5/40 C ve 3/10 C cikarildi")
    h3 = [dict(h, dizi=[t for t in h["dizi"] if not (h["e"] == "4" and h["c"] == "C" and t[0] == 4)]) for h in hucreler0]
    assert sum(len(h["dizi"]) for h in hucreler0) - sum(len(h["dizi"]) for h in h3) == 1
    J["B3"]["V3"] = tam_cozumle(h3, "V3: aykiri kontrol testi (deney 4, hucre C, set 4) cikarildi")
    sapan = {(e, c, r) for (e, c, r), o in V["test"].items() if o.get("gecerli") and np.isfinite(o["sic_ortanca"]) and abs(o["sic_ortanca"] - 25.0) > 2.0}
    dusen = {(e, c) for (e, c, r) in sapan if r == 0}
    h4 = [dict(h, dizi=[t for t in h["dizi"] if (h["e"], h["c"], t[0]) not in sapan]) for h in hucreler0 if (h["e"], h["c"]) not in dusen]
    yaz(f"   (V4: sapan test {len(sapan)}: {sorted(sapan)}; dusen hucre {sorted(dusen)})")
    J["B3"]["V4"] = tam_cozumle(h4, "V4: sicakligi sapan testler cikarildi")
    v1 = J["B3"]["V1"]["B"]["x>0.20"]
    J["B3"]["B_okuma"] = "B tek kosula bagli degil" if v1["karar"] == "asiyor" else "B'nin buyuklugu ve karari tek kosula bagli"
    yaz()
    yaz(f"OKUMA (B3): {J['B3']['A1_okuma']}; x>0.20, V1: Q'={v1['Qd']:.2f} [{v1['Qd_aralik'][0]:.2f}; {v1['Qd_aralik'][1]:.2f}], K_s={v1['K_s']} -> {v1['karar']} -> {J['B3']['B_okuma']}")
    tam = J["B3"]["tam"]
    for ad in ("V3", "V4"):
        v = J["B3"][ad]
        deg = []
        if v["A1"] != tam["A1"]:
            deg.append(f"A1 {tam['A1']} -> {v['A1']}")
        if v["A2"] != tam["A2"]:
            deg.append(f"A2 {tam['A2']} -> {v['A2']}")
        for dl in tam["B"]:
            if v["B"][dl]["karar"] != tam["B"][dl]["karar"]:
                deg.append(f"B {dl} {tam['B'][dl]['karar']} -> {v['B'][dl]['karar']}")
        if v["D1"] != tam["D1"] or v["D_birincil"] != tam["D_birincil"]:
            deg.append(f"D1 {tam['D1']} (esik {tam['D_birincil']}) -> {v['D1']} (esik {v['D_birincil']})")
        yaz(f"   {ad}: degisen karar: " + ("; ".join(deg) if deg else "yok"))
        J["B3"][ad]["degisen_karar"] = deg

    open(os.path.join(CIKTI, "saglamlik.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(satirlar) + "\n")
    json.dump(cz.temizle(J), open(os.path.join(CIKTI, "saglamlik.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(CIKTI, exist_ok=True)
    main()
