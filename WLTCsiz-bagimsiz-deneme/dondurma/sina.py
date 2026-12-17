"""sina.py: dondurulmus sinama betigi (S2 ve S3'un sinama kismi). Tek komut; calisirken secim gerektirmez; hicbir sey yeniden uydurulmaz.

Cagri:  sina.py <dondurma_klasoru> <veri_klasoru> <sinama_olcum.csv> <cikti_klasoru>
  <veri_klasoru>     : kit_cu_R_egitim.csv, kit_kosul_egitim.csv, sinama_tasarimi.csv
  <sinama_olcum.csv> : kit_cu_R_egitim.csv ile ayni sutunlar; kosul 65-76, 36 hucre
  <cikti_klasoru>    : yok ya da bos olmali; butun sonuclar buraya yazilir

Denetimler (tutmazsa betik durur ve nedenini yazar): LISTE.sha256 icindeki her dosyanin SHA-256'si; dondurma klasorunde listede
olmayan dosya; paket surumleri; girdinin sutunlari, kosul numaralari, hucre sayisi; parametre dosyasinin egitim verisinden
yeniden uretilebilmesi. Eksik olcum, kisa kalan hucre, ikizin kapsamini asan kayip beklenen durumlardir: kurala gore islenir
ve raporlanir. Olcutler: olcutler.md, olcutler_egitim.md; kestiriciler: sinanacaklar.md."""
import sys, os, json, hashlib, datetime, platform

sys.dont_write_bytecode = True
BEKLENEN_PAKETLER = {"python": "3.12", "pandas": "2.2.3", "numpy": "2.1.3", "scipy": "1.14.1"}
BEKLENEN_SOC = {10, 30, 50, 70, 90}


def dur(mesaj):
    sys.stderr.write("SINAMA DURDU: " + mesaj + "\n")
    sys.exit(2)


def sha256_dosya(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


if len(sys.argv) != 5:
    dur("kullanim: sina.py <dondurma_klasoru> <veri_klasoru> <sinama_olcum.csv> <cikti_klasoru>")
DK, VK, SY, CK = [os.path.abspath(p) for p in sys.argv[1:5]]
for p, ad in [(DK, "dondurma klasoru"), (VK, "veri klasoru")]:
    if not os.path.isdir(p):
        dur(f"{ad} yok: {p}")
if not os.path.isfile(SY):
    dur(f"sinama olcum dosyasi yok: {SY}")
if os.path.exists(CK) and (not os.path.isdir(CK) or os.listdir(CK)):
    dur(f"cikti klasoru bos degil (uzerine yazilmaz): {CK}")

# ---------------------------------------------------------------- 1. SHA denetimi (ortak.py ice aktarilmadan once)
LISTE = os.path.join(DK, "LISTE.sha256")
if not os.path.isfile(LISTE):
    dur("LISTE.sha256 yok")
KOK = os.path.dirname(DK)
liste = {}
with open(LISTE, encoding="utf-8") as f:
    for i, satir in enumerate(f):
        s = satir.rstrip("\r\n")
        if not s.strip() or s.startswith("#"):
            continue
        parca = s.split(None, 1)
        if len(parca) != 2 or len(parca[0]) != 64:
            dur(f"LISTE.sha256 {i + 1}. satir okunamadi: {s!r}")
        liste[parca[1].lstrip("*").replace("\\", "/")] = parca[0].lower()
gerekli = ["dondurma/sina.py", "dondurma/ortak.py", "dondurma/parametreler.json", "dondurma/ikiz_esleme.csv", "dondurma/secim_kurali.md",
           "dondurma/olcutler.md", "dondurma/olcutler_egitim.md", "dondurma/sinanacaklar.md", "dondurma/SINAMA_KOMUTU.txt",
           "veri/kit_cu_R_egitim.csv", "veri/kit_kosul_egitim.csv", "veri/sinama_tasarimi.csv", "GOREV.md", "CLAUDE.md"]
for g in gerekli:
    if g not in liste:
        dur(f"LISTE.sha256 icinde yok: {g}")


def coz(yol):
    if yol.startswith("dondurma/"):
        return os.path.join(DK, yol[len("dondurma/"):])
    if yol.startswith("veri/"):
        return os.path.join(VK, yol[len("veri/"):])
    return os.path.join(KOK, yol)


for yol, h in liste.items():
    p = coz(yol)
    if not os.path.isfile(p):
        dur(f"listedeki dosya yok: {yol} ({p})")
    if sha256_dosya(p) != h:
        dur(f"SHA-256 tutmuyor: {yol}")
for kok_, dirs, files in os.walk(DK):
    dirs[:] = [x for x in dirs if x != "__pycache__"]
    for fn in files:
        goreli = "dondurma/" + os.path.relpath(os.path.join(kok_, fn), DK).replace("\\", "/")
        if goreli != "dondurma/LISTE.sha256" and goreli not in liste:
            dur(f"dondurma klasorunde listede olmayan dosya: {goreli}")
if not os.path.samefile(__file__, os.path.join(DK, "sina.py")):
    dur("calisan betik dondurma klasorundeki sina.py degil")

# ---------------------------------------------------------------- 2. paketler
sys.path.insert(0, DK)
import numpy as np
import pandas as pd
import scipy

surumler = {"python": "%d.%d" % sys.version_info[:2], "pandas": pd.__version__, "numpy": np.__version__, "scipy": scipy.__version__}
if surumler != BEKLENEN_PAKETLER:
    dur(f"paket surumleri beklenenden farkli: {surumler} != {BEKLENEN_PAKETLER}")
import ortak as O

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 80); pd.set_option("display.max_rows", 2000)
BASLANGIC = datetime.datetime.now().astimezone().isoformat(timespec="seconds")

try:
    # ------------------------------------------------------------ 3. girdiler
    par = json.load(open(os.path.join(DK, "parametreler.json"), encoding="utf-8"))
    if par["paketler"] != BEKLENEN_PAKETLER:
        dur("parametre dosyasindaki paket surumleri beklenenle uyusmuyor")
    ikiz = pd.read_csv(os.path.join(DK, "ikiz_esleme.csv"))
    d_e = O.oku_cu(os.path.join(VK, "kit_cu_R_egitim.csv"))
    kos_e = O.oku_kosul(os.path.join(VK, "kit_kosul_egitim.csv"))
    kos_s = O.oku_kosul(os.path.join(VK, "sinama_tasarimi.csv"))
    d_s = O.oku_cu(SY)
    beklenen_pid = sorted(int(p) for p in kos_s.index)
    gelen_pid = sorted(int(p) for p in d_s.parameter_id.unique())
    if gelen_pid != beklenen_pid:
        dur(f"sinama dosyasindaki kosul numaralari beklenenle ayni degil: gelen {gelen_pid}, beklenen {beklenen_pid}")
    if set(int(p) for p in d_e.parameter_id.unique()) & set(beklenen_pid):
        dur("egitim dosyasinda sinama kosul numarasi var")
    hk = d_s[["hucre", "parameter_id", "parameter_nr"]].drop_duplicates()
    if len(hk) != 3 * len(beklenen_pid):
        dur(f"hucre sayisi {len(hk)}; beklenen {3 * len(beklenen_pid)}")
    for p, g in hk.groupby("parameter_id"):
        if sorted(g.parameter_nr.tolist()) != [1, 2, 3]:
            dur(f"kosul {p}: kopya numaralari {sorted(g.parameter_nr.tolist())}; beklenen [1, 2, 3]")
    if not set(d_s.soc.unique()) <= BEKLENEN_SOC:
        dur(f"beklenmeyen SOC duzeyi: {sorted(set(d_s.soc.unique()) - BEKLENEN_SOC)}")
    if sorted(ikiz.sinama_pid.unique().tolist()) != beklenen_pid:
        dur("ikiz_esleme.csv sinama kosullariyla uyusmuyor")
    for c in ["T", "soc_min", "soc_max", "chg", "dch"]:
        if kos_s[c].isna().any():
            dur(f"sinama tasariminda bos deger: {c}")

    # ------------------------------------------------------------ 4. parametre dosyasi egitimden yeniden uretiliyor mu
    yeniden = O.egitim_parametreleri(d_e, kos_e, par["yapilar"])
    fark = O.sozluk_farki(par["tanimlar"], yeniden, tol=1e-6)
    if fark:
        dur("parametreler.json egitim verisinden yeniden uretilemedi: " + "; ".join(fark[:5]))
    tab_e_ana, _ = O.tanim_hazirla(d_e, "ana", par["tanimlar"]["ana"])
    fark = O.sozluk_farki(par["esikler"], O.s3_esikleri(tab_e_ana), tol=1e-6)
    if fark:
        dur("S3 esikleri egitim verisinden yeniden uretilemedi: " + "; ".join(fark[:5]))
    if par["tohum"] != O.TOHUM or par["delta"] != O.DELTA:
        dur("tohum ya da delta parametre dosyasiyla uyusmuyor")

    os.makedirs(CK, exist_ok=True)
    R = []          # rapor satirlari

    def P(*a):
        R.append(" ".join(str(x) for x in a))

    def yaz(df, ad):
        df.to_csv(os.path.join(CK, ad), index=False, lineterminator="\n")

    def tablo(df, sutunlar=None, ond=4):
        if df is None or len(df) == 0:
            return "(bos)"
        x = df if sutunlar is None else df[[c for c in sutunlar if c in df.columns]]
        return x.round(ond).to_string(index=False)

    TEMEL = ["a", "b", "c", "d"]
    HEPSI = ["a", "a2", "b", "b2", "c", "c2", "d", "sifir"]
    K_CIFT = [("K1 model(b) - tek egri(a)", "b", "a"), ("K2 ikiz(c) - tek egri(a)", "c", "a"), ("K3 model(b) - ikiz(c)", "b", "c")]
    IK_CIFT = [("b2 - a", "b2", "a"), ("b - b2", "b", "b2"), ("c2 - a", "c2", "a"), ("b - c2", "b", "c2"), ("a - a2", "a", "a2")]
    TABAN_CIFT = [(f"{k} - d", k, "d") for k in ["a", "a2", "b", "b2", "c", "c2", "sifir"]]
    BONF = 1 - 0.05 / 3

    P("SINAMA RAPORU  (dondurulmus betik: sina.py)")
    P("baslangic:", BASLANGIC)
    P("sinama dosyasi SHA-256:", sha256_dosya(SY))
    P("LISTE.sha256 SHA-256:", sha256_dosya(LISTE))
    P("paketler:", surumler)
    P("ana model (b):", par["yapilar"]["b"], "| tek egri (a):", par["yapilar"]["a"])
    P("esdegerlik siniri delta =", O.DELTA, "| tohum =", O.TOHUM, "| bootstrap B =", O.B_BOOT)
    P("")

    gunlukler = []
    duy_ozet = []; duy_kars = []; duy_taban = []
    for tanim, tp in par["tanimlar"].items():
        tab_e, gun_e = O.tanim_hazirla(d_e, tanim, tp)
        tab_s, gun_s = O.tanim_hazirla(d_s, tanim, tp)
        gun_s.insert(0, "tanim", tanim); gunlukler.append(gun_s)
        T = O.nokta_tablosu(tab_s, kos_s, tp, tab_e, ikiz)
        if tanim != "ana":
            o1 = O.s2_ozet(T, TEMEL, O.ARALIKLAR["birincil"], etiket=tanim)
            k1, _ = O.s2_karsilastirmalar(T, K_CIFT, O.ARALIKLAR["birincil"], BONF, etiket=tanim)
            t1, _ = O.s2_karsilastirmalar(T, [(f"{k} - d", k, "d") for k in ["a", "b", "c"]], O.ARALIKLAR["birincil"], 0.95, etiket=tanim, tur="taban")
            duy_ozet.append(o1); duy_kars.append(k1); duy_taban.append(t1)
            continue

        # ======================================================== ANA TANIM
        yaz(T, "nokta_kestirimleri.csv")
        n_hucre = T.hucre.nunique(); n_kullan = int(T.kullan.sum())
        P("== 0. On isleme (ana tanim: R_1s, SOC 50, N1) ==")
        P(f"hucre: {n_hucre} / {len(hk)}; kosul: {T.pid.nunique()} / {len(beklenen_pid)}; degerlendirilen nokta (cu>0, gecerli, aykiri degil): {n_kullan}")
        P("on isleme gunlugu (neden -> sayi):", gun_s.neden.value_counts().to_dict() if len(gun_s) else "{}")
        disarida = sorted(set(hk.hucre) - set(T.hucre))
        if disarida:
            P("UYARI: tumuyle disarida kalan hucreler:", disarida)
        P(f"aykiri isaretli nokta: {int(T.aykiri.sum())}; direnci gecersiz CU (cu>0): {int((~T.gecerli & (T.cu > 0)).sum())}")
        qd = T[T.kullan & T.q_disi]
        P(f"egitim kayip araliginin disinda (q > {tp['Q_EGITIM_MAX']:.4f}) nokta: {len(qd)} (ozetlere girmez; aralik_disi.csv)")
        x = qd[["hucre", "pid", "cu", "q", "y"] + ["y_" + k for k in HEPSI]].copy()
        for k in HEPSI:
            x["e_" + k] = x["y_" + k] - x.y
        yaz(x, "aralik_disi.csv")
        K = T[T.kullan & ~T.q_disi]
        P(f"ikizin kestirim vermedigi nokta (kapsam otesi): {int((~np.isfinite(K.y_c)).sum())} / {len(K)}; kopya tabani olmayan nokta: {int((~np.isfinite(K.y_d)).sum())} / {len(K)}")
        kap = K.groupby("pid").agg(n_nokta=("q", "size"), q_max=("q", "max"), ikiz_kap=("c_kap", "first"), ikiz_var=("y_c", lambda v: int(np.isfinite(v).sum())),
                                   taban_var=("y_d", lambda v: int(np.isfinite(v).sum()))).reset_index()
        yaz(kap, "kosul_kapsam.csv")
        P("kosul basina nokta, en buyuk kayip, ikiz kapsami:\n" + tablo(kap))
        P("")

        # -------------------------------------------------------- S2 birincil
        P("== 1. S2 BIRINCIL COZUMLEME: CU noktalari, dilim dengeli, q in (0; 0.30] ==")
        oz = O.s2_ozet(T, HEPSI, O.ARALIKLAR["birincil"], etiket="birincil")
        P("kestirici basina kosullar arasi ortalama E (kendi destegi; %95 bootstrap):\n" + tablo(oz, ["kestirici", "E", "E_alt", "E_ust", "yan", "n_kosul", "n_nokta", "durum"]))
        ks, kf = O.s2_karsilastirmalar(T, K_CIFT, O.ARALIKLAR["birincil"], BONF, etiket="birincil")
        P("\nbirincil karsilastirmalar (A - B; ortak destek; Bonferroni %98.33):\n" + tablo(ks, ["karsilastirma", "fark", "alt", "ust", "E_A", "E_B", "n_kosul", "A_iyi", "isaret_p", "n_nokta_ortak", "n_nokta_A", "n_nokta_B", "karar"]))
        for _, r in ks.iterrows():
            P(f"  KARAR {r.karsilastirma}: {r.karar}")
            if str(r.karar).startswith("kararsiz"):
                P(f"    -> 12 kosulla fark gosterilemedi, esdegerlik de gosterilemedi; nokta kestirimi {r.fark:.4f}, aralik [{r.alt:.4f}, {r['ust']:.4f}], A {int(r.A_iyi)}/{int(r.n_kosul)} kosulda daha iyi, isaret p = {r.isaret_p:.4f}. Yon hakkinda hukum kurulmaz.")
        tb, tf = O.s2_karsilastirmalar(T, TABAN_CIFT, O.ARALIKLAR["birincil"], 0.95, etiket="birincil", tur="taban")
        P("\nkopya tabanina gore (kestirici - d; ortak destek; %%95; delta = %.3f):\n" % O.DELTA + tablo(tb, ["karsilastirma", "fark", "alt", "ust", "E_A", "E_B", "n_kosul", "A_iyi", "n_nokta_ortak", "karar"]))
        iks, ikf = O.s2_karsilastirmalar(T, IK_CIFT, O.ARALIKLAR["birincil"], 0.95, etiket="birincil-ikincil")
        P("\nikincil kestirici farklari (%95; karar sutunu yalniz bilgi):\n" + tablo(iks, ["karsilastirma", "fark", "alt", "ust", "E_A", "E_B", "n_kosul", "A_iyi", "isaret_p", "karar"]))
        # kosul puanlari
        kp = []
        for k in HEPSI:
            E = O.kosul_puani(T.pid.values, T.q.values, O.hata_sutunu(T, k)).reset_index()
            E.insert(0, "kestirici", k); kp.append(E)
        kp = pd.concat(kp, ignore_index=True); yaz(kp, "s2_kosul_puanlari.csv")
        P("\nkosul puanlari E_c (birincil aralik):\n" + kp.pivot(index="pid", columns="kestirici", values="E").round(4).to_string())
        P("")

        # -------------------------------------------------------- S2 ikincil: araliklar
        P("== 2. S2 ikincil: derin (0.30; 0.50] ve butun aralik ==")
        ozl = [oz]; ksl = [ks, iks]; tbl = [tb]; kfl = [kf, tf, ikf]
        for ar in ["derin", "butun"]:
            o2 = O.s2_ozet(T, HEPSI, O.ARALIKLAR[ar], etiket=ar); ozl.append(o2)
            k2, f2 = O.s2_karsilastirmalar(T, K_CIFT, O.ARALIKLAR[ar], BONF, etiket=ar); ksl.append(k2); kfl.append(f2)
            t2, f3 = O.s2_karsilastirmalar(T, TABAN_CIFT, O.ARALIKLAR[ar], 0.95, etiket=ar, tur="taban"); tbl.append(t2); kfl.append(f3)
            P(f"-- {ar} --\n" + tablo(o2, ["kestirici", "E", "E_alt", "E_ust", "yan", "n_kosul", "n_nokta", "durum"]))
            P(tablo(k2, ["karsilastirma", "fark", "alt", "ust", "n_kosul", "A_iyi", "isaret_p", "karar"]))
            P(tablo(t2, ["karsilastirma", "fark", "alt", "ust", "n_kosul", "karar"]))
        # duyarlilik: aykirilar dahil, ikiz boslugu, ikiz kopya sayisi
        o3 = O.s2_ozet(T, TEMEL, O.ARALIKLAR["birincil"], aykiri_dahil=True, etiket="aykirilar dahil"); ozl.append(o3)
        k3, _ = O.s2_karsilastirmalar(T, K_CIFT, O.ARALIKLAR["birincil"], BONF, aykiri_dahil=True, etiket="aykirilar dahil"); ksl.append(k3)
        mb = {"c": (T.c_bosluk.values <= 0.10 + 1e-12)}; mn = {"c": (T.c_n.values >= 2)}
        for et, mk in [("ikiz boslugu <= 0.10", mb), ("ikizde en az 2 kopya", mn)]:
            o4 = O.s2_ozet(T, ["c"], O.ARALIKLAR["birincil"], maskeler=mk, etiket=et); ozl.append(o4)
            k4, _ = O.s2_karsilastirmalar(T, K_CIFT[1:], O.ARALIKLAR["birincil"], BONF, maskeler=mk, etiket=et); ksl.append(k4)
        P("\n-- duyarlilik: aykirilar dahil / ikiz boslugu <= 0.10 / ikizde en az 2 kopya --")
        P(tablo(pd.concat(ozl[3:]), ["cozumleme", "kestirici", "E", "E_alt", "E_ust", "n_kosul", "n_nokta"]))
        P(tablo(pd.concat(ksl[4:]), ["cozumleme", "karsilastirma", "fark", "alt", "ust", "n_kosul", "karar"]))
        duz = O.s2_duz_ortalama(T, HEPSI); yaz(duz, "s2_duz_ortalama.csv")
        P("\n-- duz nokta ortalamasi (dilimsiz; birincil aralik) --\n" + tablo(duz))
        P("")

        # -------------------------------------------------------- dilimler
        P("== 3. S2 ikincil: kayip dilimleri ==")
        dl = []; dk_ = []
        dilimler = [(round(i * 0.05, 2), round((i + 1) * 0.05, 2), "0.05") for i in range(11)] + [(round(i * 0.10, 2), round((i + 1) * 0.10, 2), "0.10") for i in range(5)]
        for alt, ust, gen in dilimler:
            o5 = O.s2_ozet(T, HEPSI, (alt, ust), etiket=f"dilim {gen}"); dl.append(o5)
            k5, _ = O.s2_karsilastirmalar(T, K_CIFT, (alt, ust), 0.95, etiket=f"dilim {gen}")
            t5, _ = O.s2_karsilastirmalar(T, TABAN_CIFT[:6], (alt, ust), 0.95, etiket=f"dilim {gen}", tur="taban")
            dk_ += [k5, t5]
        dl = pd.concat(dl, ignore_index=True); dk_ = pd.concat(dk_, ignore_index=True)
        yaz(dl, "s2_dilim.csv"); yaz(dk_, "s2_dilim_farklar.csv")
        for gen in ["0.05", "0.10"]:
            x = dl[dl.cozumleme == f"dilim {gen}"]
            P(f"-- genislik {gen}: kosullar uzerinde ortalama RMSE (ust uc) --\n" + x.pivot(index="ust_q", columns="kestirici", values="E").round(4).to_string())
            P("kosul sayisi:\n" + x.pivot(index="ust_q", columns="kestirici", values="n_kosul").to_string())
            P("yan (ortalama hata):\n" + x.pivot(index="ust_q", columns="kestirici", values="yan").round(4).to_string())
        x = dk_[dk_.cozumleme == "dilim 0.10"]
        P("-- 0.10'luk araliklarda farklar (%95; < 6 kosul yetersiz) --\n" + tablo(x, ["ust_q", "karsilastirma", "fark", "alt", "ust", "n_kosul", "durum"]))
        P("")

        # -------------------------------------------------------- esit kayip duzeyleri
        P("== 4. S2 ikincil: esit kayip duzeyleri (olculen deger ara degerle; bosluk <= 0.10) ==")
        Hd, Od = O.s2_duzeyler(T, kos_s, tp, tab_e, ikiz)
        yaz(Hd, "s2_duzey_hucre.csv"); yaz(Od, "s2_duzey.csv")
        if len(Od):
            P("RMSE:\n" + Od.pivot(index="duzey", columns="kestirici", values="RMSE").round(4).to_string())
            P("kosul sayisi:\n" + Od.pivot(index="duzey", columns="kestirici", values="n_kosul").to_string())
            P("yan:\n" + Od.pivot(index="duzey", columns="kestirici", values="yan").round(4).to_string())
        else:
            P("(hicbir hucrede duzey degeri yok)")
        P("")

        # -------------------------------------------------------- alt gruplar
        P("== 5. S2 ikincil: alt gruplar (betimsel; %95) ==")
        ag_o = []; ag_k = []
        gruplar = [("sarj 0.33 C", kos_s.index[np.abs(kos_s.chg - 0.33) < 1e-6]), ("sarj 1.67 C (egitimde olmayan birlesim)", kos_s.index[np.abs(kos_s.chg - 1.67) < 1e-6]),
                   ("pencere 10-100", kos_s.index[kos_s.soc_max == 100]), ("pencere 10-90", kos_s.index[kos_s.soc_max == 90])]
        for Tv in sorted(kos_s["T"].unique()):
            gruplar.append((f"T = {Tv:g} C", kos_s.index[kos_s["T"] == Tv]))
        for ad, pids in gruplar:
            Tg = T[T.pid.isin([int(p) for p in pids])]
            if len(Tg) == 0:
                continue
            ag_o.append(O.s2_ozet(Tg, TEMEL + ["b2"], O.ARALIKLAR["birincil"], etiket=ad))
            ag_k.append(O.s2_karsilastirmalar(Tg, K_CIFT + TABAN_CIFT[:1] + TABAN_CIFT[2:3] + TABAN_CIFT[4:5], O.ARALIKLAR["birincil"], 0.95, etiket=ad)[0])
        ici = np.isfinite(T.y_c.values)
        for ad, mk in [("ikizin kapsadigi noktalar", ici), ("ikizin kapsamadigi noktalar", ~ici)]:
            m = {k: mk for k in ["a", "b", "b2", "d"]}
            ag_o.append(O.s2_ozet(T, ["a", "b", "b2", "d"], O.ARALIKLAR["butun"], maskeler=m, etiket=ad + " (butun aralik)"))
            ag_k.append(O.s2_karsilastirmalar(T, K_CIFT[:1], O.ARALIKLAR["butun"], 0.95, maskeler=m, etiket=ad + " (butun aralik)")[0])
        ag_o = pd.concat(ag_o, ignore_index=True); ag_k = pd.concat(ag_k, ignore_index=True)
        yaz(ag_o, "s2_altgrup.csv"); yaz(ag_k, "s2_altgrup_farklar.csv")
        P(tablo(ag_o, ["cozumleme", "kestirici", "E", "E_alt", "E_ust", "yan", "n_kosul", "n_nokta"]))
        P(tablo(ag_k, ["cozumleme", "karsilastirma", "fark", "alt", "ust", "n_kosul", "A_iyi"]))
        P("")
        yaz(pd.concat(ozl, ignore_index=True), "s2_ozet.csv"); yaz(pd.concat(ksl, ignore_index=True), "s2_karsilastirma.csv")
        yaz(pd.concat(tbl, ignore_index=True), "s2_tabana_gore.csv"); yaz(pd.concat([x for x in kfl if len(x)], ignore_index=True), "s2_kosul_farklari.csv")

        # -------------------------------------------------------- S3
        P("== 6. S3: direnc olcutlu omur sonu ==")
        es = par["esikler"]
        P(f"esikler: E1 = {es['theta20']['oran']:.4f} (q >= 0.20 ile), E2 = {es['theta30']['oran']:.4f} (q >= 0.30 ile), E3 = 1.5 (q >= 0.20 ile)")
        S3K = ["a", "a2", "b", "b2", "c", "c2", "d"]
        Oh, Kh = O.s3_hucre_tablosu(T, S3K, es)
        yaz(Oh, "s3_hucre_olculen.csv"); yaz(Kh, "s3_hucre_kestirilen.csv")
        ou, ok_ = O.s3_olculen_uyum(Oh); yaz(ou, "s3_olculen_uyum.csv"); yaz(ok_, "s3_kosul_olculen.csv")
        P("olculen hucre gecisleri (gun): ulasan / toplam\n" + Oh[Oh.eksen == "gun"].groupby("olcut").ulasti.agg(["sum", "size"]).to_string())
        P("\nolculen kapasite olcutu ile olculen direnc olcutu (kosul sirasi):\n" + tablo(ou, ["rol", "eksen", "kapasite", "direnc", "n_kosul", "ikisi", "yalniz_A", "yalniz_B", "hicbiri", "spearman", "spearman_alt", "spearman_ust", "kendall", "C", "C_karsilastirilabilir", "lnBA_ort", "lnBA_sd", "lnBA_min", "lnBA_max", "okuma"], 3))
        so = O.s3_ozet(Kh, S3K); yaz(so, "s3_ozet.csv")
        for eksen, olcut, bas in [("gun", "E1", "BIRINCIL (E1, gun)"), ("gun", "E2", "ikincil (E2, gun)"), ("gun", "E3", "ikincil (E3, gun)"), ("efc", "E1", "ikincil (E1, efc)")]:
            x = so[(so.eksen == eksen) & (so.olcut == olcut)]
            P(f"\n-- {bas}: kestirilen gecis ani; eps = ln(t_kestirilen / t_olculen) --")
            P(tablo(x, ["kestirici", "n_ikisi", "n_kacirildi", "n_erken_alarm", "n_hicbiri", "n_kapsam_disi", "mutlak_eps", "mutlak_eps_alt", "mutlak_eps_ust", "eps", "eps_alt", "eps_ust", "n_kosul_eps", "durum_eps"], 3))
            P(tablo(x, ["kestirici", "sira_n_ikisi", "spearman", "spearman_alt", "spearman_ust", "kendall", "durum_sira", "C", "C_karsilastirilabilir", "durum_C", "okuma"], 3))
        sk = O.s3_karsilastirmalar(Kh, K_CIFT, BONF); yaz(sk, "s3_karsilastirma.csv")
        P("\nS3 karsilastirmalari (kosul ortalamasi |eps| farki, A - B; %98.33; ikincil):\n" + tablo(sk[(sk.eksen == "gun")], ["olcut", "karsilastirma", "fark", "alt", "ust", "n_kosul", "A_iyi", "isaret_p", "karar"], 3))
        P("")

    # ------------------------------------------------------------ duyarlilik tanimlari
    P("== 7. Duyarlilik: baska direnc tanimlari ve SOC duzeyleri (birincil aralik) ==")
    tn = {k: f"{v['kol']}@{v['soc']} {v['norm']}" for k, v in par["tanimlar"].items()}
    if duy_ozet:
        do = pd.concat(duy_ozet, ignore_index=True); dkk = pd.concat(duy_kars, ignore_index=True); dt = pd.concat(duy_taban, ignore_index=True)
        for x in (do, dkk, dt):
            x.insert(1, "tanim", x.cozumleme.map(tn))
        yaz(do, "s2_duyarlilik_ozet.csv"); yaz(dkk, "s2_duyarlilik_karsilastirma.csv"); yaz(dt, "s2_duyarlilik_tabana_gore.csv")
        P(tablo(do, ["cozumleme", "tanim", "kestirici", "E", "E_alt", "E_ust", "yan", "n_kosul", "n_nokta"]))
        P(tablo(dkk, ["cozumleme", "tanim", "karsilastirma", "fark", "alt", "ust", "n_kosul", "A_iyi", "karar"]))
        P(tablo(dt, ["cozumleme", "tanim", "karsilastirma", "fark", "alt", "ust", "n_kosul", "karar"]))
    yaz(pd.concat(gunlukler, ignore_index=True), "on_isleme_gunlugu.csv")
    BITIS = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    P(""); P("bitis:", BITIS)
    with open(os.path.join(CK, "rapor.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(R) + "\n")
    bilgi = {"baslangic": BASLANGIC, "bitis": BITIS, "argumanlar": {"dondurma": DK, "veri": VK, "sinama": SY, "cikti": CK},
             "sinama_sha256": sha256_dosya(SY), "liste_sha256": sha256_dosya(LISTE), "paketler": surumler, "platform": platform.platform(),
             "python": sys.version, "tohum": O.TOHUM, "delta": O.DELTA}
    with open(os.path.join(CK, "calisma_bilgisi.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(bilgi, f, indent=1, ensure_ascii=False); f.write("\n")
    print("SINAMA TAMAM. Rapor:", os.path.join(CK, "rapor.txt"))
except (O.VeriHatasi, O.ModelHatasi) as ex:  # veri ya da model denetimi tutmadi
    dur(str(ex))
except Exception:  # beklenmeyen durum: sessizce surmez
    import traceback
    traceback.print_exc()
    dur("beklenmeyen hata (yukaridaki iz); cikti klasorundeki dosyalar eksik olabilir, sonuc sayilmaz")
