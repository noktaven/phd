"""Ikinci calisma: tek calistirma betigi (ana plan 4-7 ve 9; ek plan 2-5).

Kullanim: python cozumle.py <veri klasoru> <cikti klasoru> [--is N]
Ciktilar yalniz butun hesaplar bitince yazilir (ana plan 8.4): sonuc.json, sonuc.txt, test_tablosu.csv,
nokta_tablosu.csv. Hata olursa yalniz bolum ve hata turu hata.txt'ye ve ekrana yazilir; deger yazilmaz.
Cikis kodu: 0 = tamam, 3 = hata.
"""
import argparse
import csv
import json
import math
import os
import platform
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I ile calisirken betik klasoru yolda degildir
import kirk_ist as ki      # noqa: E402
import kirk_model as km    # noqa: E402
import kirk_veri as kv     # noqa: E402

# olcu adi -> (ana plan 8.5 / ek plan 4'teki m, test sozlugunden direnci secen anahtar)
# Yalniz sahte veriyle gelistirmede: hata izini gosterir. Gercek calistirmada tanimlanmaz (calistir.sh bunu denetler).
GELISTIRME = os.environ.get("KIRK_GELISTIRME") == "1"

KV = "karar verilmez"


class Dur(Exception):
    """Bolumu ve hata turunun adini tasir (ana plan 8.4: yalniz bolum ve hata turu yazilir)."""

    def __init__(self, bolum, tur):
        super().__init__(tur)
        self.bolum, self.tur = bolum, tur


def karar_sil(R):
    """Duyarlilik olculerinde (S1-S3) karar ve etiket verilmez, Holm duzeltmesi yapilmaz (ana plan 6, ek plan 4).
    Nicelikler, araliklar ve p'ler kalir."""
    A, B, C, D = R["A"], R["B"], R["C"], R["D"]
    A["A1"] = A["A2"] = A["A_etiket"] = A["buyume"]["A2"] = KV
    A["holm"] = {}
    for d in B["dilim"].values():
        d["karar"] = KV
    B["B_etiket"] = KV
    C["C1"]["karar"] = C["C1"]["etiket"] = KV
    for k in C["C2"]["katsayi"].values():
        k["okuma"] = KV
    C["C2"]["etiket"] = {k: KV for k in C["C2"]["etiket"]}
    D["D1"] = D["D1_etiket"] = KV


OLCULER = [("ana", 0), ("S1", 1), ("S2", 2), ("S3", 3)]
OLCU_ACIKLAMA = {"ana": "R50, 1 s (ana olcu)", "S1": "12. darbenin 1 s direnci (ana plan)",
                 "S2": "R50, 10 s (ana plan)", "S3": "R50, 0,1 s (ek plan)"}


def direnc(o, olcu):
    if not o.get("gecerli"):
        return float("nan")
    if olcu == "ana":
        return o["R50"]["1s"]
    if olcu == "S1":
        return o["R12_1s"]
    if olcu == "S2":
        return o["R50"]["10s"]
    return o["R50"]["01s"]


def hucre_listesi(V, olcu):
    """Ana plan 3.7 ve 4.1: hucre basina (set, x, z) dizisi; yalniz x'i ve z'si tanimli uzun testler.
    Donus: (hucreler, sayim). Hucre sirasi: kosul (ana plan 8.5), sonra harf."""
    sayim = {"hucre_dusen_R0": [], "hucre_dusen_ozet": [], "atlanan_z_tanimsiz": 0, "atlanan_x_tanimsiz": 0,
             "kosul_disi_hucre": 0}
    hucreler = []
    for kos in kv.KOSULLAR:
        for (e, c), h in sorted(V["hucre"].items()):
            if (e, h["T"]) != kos:
                continue
            testler = sorted(r for (ee, cc, r) in V["test"] if ee == e and cc == c)
            o0 = V["test"].get((e, c, 0))
            if not h["ozet"]["gecerli"] or o0 is None or not np.isfinite(o0.get("x", float("nan"))):
                sayim["hucre_dusen_ozet"].append(f"{e}/{c}")
                continue
            R0 = direnc(o0, olcu)
            if not (np.isfinite(R0) and R0 > 0):
                sayim["hucre_dusen_R0"].append(f"{e}/{c}")
                continue
            dizi = []
            for r in testler:
                o = V["test"][(e, c, r)]
                x, R = o.get("x", float("nan")), direnc(o, olcu)
                if not np.isfinite(x):
                    sayim["atlanan_x_tanimsiz"] += 1
                    continue
                if not (np.isfinite(R) and R > 0):
                    sayim["atlanan_z_tanimsiz"] += 1
                    continue
                dizi.append((r, float(x), float(math.log(R / R0))))
            hucreler.append({"e": e, "c": c, "T": h["T"], "kos": kos, "dizi": dizi})
    sayim["kosul_disi_hucre"] = sum(1 for (e, c), h in V["hucre"].items() if (e, h["T"]) not in kv.KOSULLAR)
    sayim["hucre"] = len(hucreler)
    sayim["nokta_set0_disi"] = sum(len(h["dizi"]) - 1 for h in hucreler)
    return hucreler, sayim


def olcu_cozumle(gorev):
    """Bir olcu icin A, B, C, D. Hata olursa (bolum, hata turu) doner; deger donmez."""
    olcu, m, hucreler = gorev
    bolum = "A"
    try:
        A = ki.cozumle_A(hucreler, m)
        bolum = "B"
        B = ki.cozumle_B(hucreler, m)
        bolum = "C"
        C = km.cozumle_C(hucreler, B["_P"], B["_noktalar"], B["_b2_noktalar"])
        bolum = "D"
        D = ki.cozumle_D(hucreler, m)
        # 5.5-7.5 icin: ardisik uzun testler arasinda kaybin 5 yuzde puanindan cok arttigi aralik sayisi
        kaba = sum(1 for h in hucreler for a, b in zip(h["dizi"][:-1], h["dizi"][1:]) if b[1] - a[1] > 0.05)
        B = {k: v for k, v in B.items() if not k.startswith("_")}
        R = {"A": A, "B": B, "C": C, "D": D, "kaba_aralik": kaba}
        if m != 0:
            bolum = "karar_sil"
            karar_sil(R)
        return olcu, R, None
    except Exception as ex:  # deger icermez
        if GELISTIRME:
            raise
        return olcu, None, (f"{olcu}/{bolum}", type(ex).__name__)


# ---------------------------------------------------------------- ana plan 7: veri ozellikleri (betimsel)
def veri_ozellikleri(V, hucreler_ana):
    T = V["test"]
    gecerli = {k: o for k, o in T.items() if o.get("gecerli")}
    O = {"test": len(T), "gecerli_test": len(gecerli),
         "gecis_kaydi_atlanan_darbe": sum(o["gecis_kaydi_darbe"] for o in gecerli.values()),
         "gecis_kaydi_bulunan_test": sum(1 for o in gecerli.values() if o["gecis_kaydi_darbe"] > 0),
         "cok_parcali_test": sum(1 for o in T.values() if o.get("n_parca", 1) > 1)}
    neden = {}
    for o in T.values():
        if not o.get("gecerli"):
            neden[str(o.get("neden"))] = neden.get(str(o.get("neden")), 0) + 1
    O["gecersiz_test_nedeni"] = neden
    O["x_tanimsiz_test"] = sum(1 for o in T.values() if not np.isfinite(o.get("x", float("nan"))))
    # darbe duzeyi: direnci tanimsiz darbeler, nedenine gore (her sure icin)
    O["darbe_R_tanimsiz"] = {}
    for ad in kv.TAU:
        say = {}
        for o in gecerli.values():
            for n_ in o["Rneden"][ad]:
                if n_ is not None:
                    say[n_] = say.get(n_, 0) + 1
        O["darbe_R_tanimsiz"][ad] = say
    O["tam_olmayan_darbe"] = int(sum(int(np.sum(~o["tam"])) for o in gecerli.values()))
    O["R50_tanimsiz"] = {}
    for ad in kv.TAU:
        say = {}
        for o in gecerli.values():
            n_ = o["R50neden"][ad]
            if n_ is not None:
                say[n_] = say.get(n_, 0) + 1
        O["R50_tanimsiz"][ad] = say
    O["R12_tanimsiz"] = sum(1 for o in gecerli.values() if not np.isfinite(o["R12_1s"]))
    # 7.2 eksi zaman adimi
    O["eksi_adim"] = []
    for (e, c, r), o in sorted(gecerli.items()):
        if o["eksi_adim"] > 0:
            O["eksi_adim"].append({
                "deney": e, "hucre": c, "RPT": r, "adim": o["eksi_adim"], "yer": o["eksi_yerler"],
                "direnci_eksi_adimdan_tanimsiz_darbe": {ad: sum(1 for n_ in o["Rneden"][ad] if n_ == "eksi_adim") for ad in kv.TAU},
                "suresi_tanimsiz_darbe": int(np.sum(o["eksi_icinde"])),
                "R50_tanimli": {ad: bool(np.isfinite(o["R50"][ad])) for ad in kv.TAU}})
    # 7.3 sicaklik
    sic = np.array([o["sic_ortanca"] for o in gecerli.values()], float)
    O["sicaklik"] = {"ortanca_enk": float(np.nanmin(sic)) if len(sic) else None, "ortanca_enb": float(np.nanmax(sic)) if len(sic) else None,
                     "25ten_2den_cok_sapan_test": int(np.sum(np.abs(sic - 25.0) > 2.0)), "sicakligi_okunamayan_test": int(np.sum(~np.isfinite(sic)))}
    # 7.4 kullanilan darbe numarasi ve s_12, kayip dilimine gore
    O["darbe_no"] = {}
    for s, ad in enumerate(ki.DILIM_ADI):
        ks, s12 = {}, []
        for o in gecerli.values():
            x = o.get("x", float("nan"))
            if not np.isfinite(x) or ki.dilim_no(x) != s or o["k_anma"] is None:
                continue
            ks[str(o["k_anma"])] = ks.get(str(o["k_anma"]), 0) + 1
            s12.append(o["s12_anma"])
        O["darbe_no"][ad] = {"k": dict(sorted(ks.items(), key=lambda kv_: int(kv_[0]))),
                             "s12": [float(np.min(s12)), float(np.median(s12)), float(np.max(s12))] if s12 else None}
    # 7.6 baskin grup disi kesimler
    say = {}
    for o in gecerli.values():
        for (yer, yon), n_ in o["diger_sayim"].items():
            say[f"{yer}/{yon}"] = say.get(f"{yer}/{yon}", 0) + n_
    O["baskin_disi_kesim"] = say
    O["tek_ornekli_parca"] = int(sum(o["tek_ornek"] for o in gecerli.values()))
    O["bozuk_i"] = sum(1 for o in gecerli.values() if o["bozuk_i"])
    O["bozuk_ii"] = sum(1 for o in gecerli.values() if o["bozuk_ii"])
    # 7.7 olculen yuk - anma yuku (R50'yi kusatan ikinci darbenin girisinde)
    q = np.array([o["Q_fark"] for o in gecerli.values()], float)
    q = q[np.isfinite(q)]
    O["Q_fark_mAh"] = {"n": int(len(q)), "yuzdelik_0_5_50_95_100": [float(v) for v in np.percentile(q, [0, 5, 50, 95, 100])] if len(q) else None}
    return O


def temizle(v):
    """JSON icin: numpy turleri, demet anahtarlar, nan/inf -> None/'inf'."""
    if isinstance(v, dict):
        return {(k if isinstance(k, str) else str(k)): temizle(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [temizle(x) for x in v]
    if isinstance(v, np.ndarray):
        return [temizle(x) for x in v.tolist()]
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        v = float(v)
        if math.isnan(v):
            return None
        if math.isinf(v):
            return "inf" if v > 0 else "-inf"
        return v
    return v


def g(v, nd=3):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "tanimsiz"
    if isinstance(v, str):   # temizle() sonsuzu "inf" dizgesine cevirir
        return v
    return f"{v:.{nd}f}"


def metin_ozeti(S):
    """Okunur ozet (sonuc.txt). Sayilarin tamami sonuc.json'da."""
    Y = ["IKINCI CALISMA: CALISTIRMADAN SONRA DUZELTILDI (SAPMA 1: dinlenme ornegi kurali"
         + ("; ek kosul: gerilim dusmuyorsa direnc tanimsiz)" if kv.EK_KOSUL else "; EK KOSULSUZ karsilastirma calistirmasi)"),
         "Ilk calistirmanin ciktisi cikti/sonuc/ altinda oldugu gibi durur; gerekce sapma/sapma-1.md.",
         "Planlar: ana plan (AP) ve ek plan (EP). Sayilarin tamami sonuc.json'da.", ""]
    for olcu, _ in OLCULER:
        R = S["olcu"][olcu]
        A, B, C, D = R["A"], R["B"], R["C"], R["D"]
        Y.append(f"=== OLCU: {olcu} ({OLCU_ACIKLAMA[olcu]}){'' if olcu == 'ana' else ' -- duyarlilik, karar verilmez'} ===")
        sy = S["sayim"][olcu]
        Y.append(f"hucre {sy['hucre']}; set 0 disi nokta {sy['nokta_set0_disi']}; R0'i tanimsiz oldugu icin dusen hucre {len(sy['hucre_dusen_R0'])}; "
                 f"z'si tanimsiz oldugu icin atlanan test {sy['atlanan_z_tanimsiz']}")
        Y.append("-- A (AP 4): esit kayipta kosullar arasi fark")
        for L, a in A["duzey"].items():
            Y.append(f"  L={L}: K={a['K']} N={a['N']} sigma_w={g(a['sw'], 4)} sigma_b={g(a['sb'], 4)} r={g(a['r'])} "
                     f"[{g(a['r_boot'][0])}; {g(a['r_boot'][1])}] r_d={g(a['rd'])} F={g(a['F_perm'])} p={g(a['p'], 4)}"
                     + (f" Holm p={g(A['holm'][L], 4)}" if L in A["holm"] else "") + ("" if a["cikarim"] else " (betimsel)"))
        b = A["buyume"]
        Y.append(f"  A1 (L=0.20): {A['A1']}; Soru A etiketi (AP 9): {A['A_etiket']}")
        Y.append(f"  buyume: K_S={b['K_S']} r_S(0.05..0.20)={', '.join(g(b['r_S'][k]) for k in ('0.05', '0.10', '0.15', '0.20'))} "
                 f"D={g(b['D'])} [{g(b['D_aralik'][0])}; {g(b['D_aralik'][1])}] -> A2: {A['A2']}; "
                 f"ilk uzun testte gecmis hucre (0.05/0.10/0.20): {b['ilk_test_gecmis']['0.05']}/{b['ilk_test_gecmis']['0.10']}/{b['ilk_test_gecmis']['0.20']}")
        Y.append("-- B (AP 5): disarida tutulan kosullarda tek egri")
        for ad, d in B["dilim"].items():
            Y.append(f"  {ad}: n={d['n']} K_s={d['K_s']} RMSE={g(d['rmse'], 2)}% F={g(d['F'], 2)}% F'={g(d['Fd'], 2)}% Q={g(d['Q'])} "
                     f"Q'={g(d['Qd'])} [{g(d['Qd_aralik'][0])}; {g(d['Qd_aralik'][1])}] -> {d['karar']}")
        Y.append(f"  Soru B etiketi (x>0.20): {B['B_etiket']}; ortak kume {B['sayim']['ortak']}/{B['sayim']['nokta']}; egri otesi {B['sayim']['egri_otesi']}")
        Y.append("  B2 (betimsel): " + "; ".join(f"{ad}: n={d['n']} RMSE={g(d['rmse'], 2)}% Q'={g(d['Qd'])}" for ad, d in B["B2"]["dilim"].items()))
        Y.append("-- C (EP 2): stres etkenli model")
        c1 = C["C1"]
        Y.append("  kosul disarida, dilim RMSE (%) ve S: " + "; ".join(
            f"{m_}: {', '.join(g(v, 2) for v in C['betimsel']['model'][m_]['rmse'])} S={g(C['betimsel']['model'][m_]['S'], 2)}" for m_ in km.MODELLER))
        Y.append(f"  C1: Lambda={g(c1['Lambda'])} [{g(c1['aralik'][0])}; {g(c1['aralik'][1])}] -> {c1['karar']} ({c1['etiket']})")
        for ad in ("beta_T", "beta_V", "beta_D"):
            k_ = C["C2"]["katsayi"][ad]
            Y.append(f"  C2 {ad}: {g(k_['deger'])} [{g(k_['aralik'][0])}; {g(k_['aralik'][1])}] -> {k_['okuma']}"
                     + (f" ({C['C2']['etiket'][ad]})" if ad in C["C2"]["etiket"] else ""))
        Y.append(f"  isaret sinamasi: K_d={C['isaret_sinamasi']['K_d']} eksi={C['isaret_sinamasi']['eksi_sayisi']} p={g(C['isaret_sinamasi']['p'], 4)}; "
                 f"disa uzatma noktasi (ana tur, dilime gore): {C['disa_uzatma']['ana_tur_dilim']}")
        Y.append("-- D (EP 3): direnc olcutlu omur sonu")
        for th, d in D["esik"].items():
            Y.append(f"  {th} R0: ulasan {d['ulasan']} sansurlu {d['sansurlu']} K={d['K']} ort. x araligi {g(d['ort_enk'])}-{g(d['ort_enb'])} "
                     f"SD kosul {g(d['sd_kosul'], 4)} SD es hucre {g(d['sd_es_hucre'], 4)} oran {g(d['oran'])} p={g(d['p'], 4)} "
                     f"(yalniz tam kosullar K={d['K_tam']}: p={g(d['p_tam'], 4)}) tek egri esigi {g(d['tek_egri_esigi'])}")
        Y.append(f"  D1: birincil esik {D['birincil']} -> {D['D1']} ({D['D1_etiket']})")
        Y.append("")
    return Y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("veri")
    ap.add_argument("cikti")
    ap.add_argument("--is", dest="is_sayisi", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    bolum = "veri"
    try:
        V = kv.veri_kur(a.veri, a.is_sayisi)
        turler = {}
        for o in list(V["test"].values()) + [h["ozet"] for h in V["hucre"].values()]:
            if "hata_turu" in o:
                turler[o["hata_turu"]] = turler.get(o["hata_turu"], 0) + 1
        if turler:   # bicim on denetiminden gecmis veride beklenmez
            raise Dur("veri okuma", ", ".join(f"{k} ({v} dosya)" for k, v in sorted(turler.items())))
        bolum = "hucre listeleri"
        gorevler, sayim = [], {}
        for olcu, m in OLCULER:
            hucreler, sayim[olcu] = hucre_listesi(V, olcu)
            gorevler.append((olcu, m, hucreler))
        bolum = "veri ozellikleri"
        ozellik = veri_ozellikleri(V, gorevler[0][2])
        bolum = "cozumleme"
        sonuc = {}
        if a.is_sayisi and a.is_sayisi > 1:
            with ProcessPoolExecutor(max_workers=min(a.is_sayisi, len(gorevler))) as ex:
                donen = list(ex.map(olcu_cozumle, gorevler))
        else:
            donen = [olcu_cozumle(g_) for g_ in gorevler]
        for olcu, R, hata in donen:
            if hata is not None:
                raise Dur(hata[0], hata[1])
            sonuc[olcu] = R
        bolum = "cikti"
        import pandas
        import scipy
        S = {"etiket": "calistirmadan sonra duzeltildi (sapma 1: dinlenme ornegi kurali; "
                       + ("ek kosullu)" if kv.EK_KOSUL else "ek kosulsuz karsilastirma calistirmasi)"),
             "surum": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                       "pandas": pandas.__version__},
             "olcu_aciklama": OLCU_ACIKLAMA, "sayim": sayim, "veri_ozellikleri": ozellik, "olcu": sonuc}
        ozellik["kaba_aralik_5yp"] = {olcu: sonuc[olcu]["kaba_aralik"] for olcu, _ in OLCULER}
        S = temizle(S)
        metin = metin_ozeti(S)
        test_satir = [["deney", "hucre", "sicaklik", "set", "C10_mAh", "x", "gecerli", "neden", "k", "s12", "R50_1s_ohm",
                       "R50_10s_ohm", "R50_01s_ohm", "R12_1s_ohm", "R50_1s_neden", "sic_ortanca", "eksi_adim"]]
        for (e, c, r), o in sorted(V["test"].items(), key=lambda t: (kv.DENEYLER.index(t[0][0]) if t[0][0] in kv.DENEYLER else 99, t[0][1], t[0][2])):
            h = V["hucre"].get((e, c), {})
            if o.get("gecerli"):
                test_satir.append([e, c, h.get("T"), r, repr(o["C_n"]), repr(o["x"]), 1, "", o["k_anma"], repr(o["s12_anma"]),
                                   repr(o["R50"]["1s"]), repr(o["R50"]["10s"]), repr(o["R50"]["01s"]), repr(o["R12_1s"]),
                                   o["R50neden"]["1s"] or "", repr(o["sic_ortanca"]), o["eksi_adim"]])
            else:
                test_satir.append([e, c, h.get("T"), r, repr(o.get("C_n")), repr(o.get("x")), 0, o.get("neden"), "", "", "", "", "", "", "", "", ""])
        nokta_satir = [["olcu", "deney", "hucre", "sicaklik", "set", "x", "z"]]
        for olcu, m, hucreler in gorevler:
            for h in hucreler:
                for (n_, x, z) in h["dizi"]:
                    nokta_satir.append([olcu, h["e"], h["c"], h["T"], n_, repr(x), repr(z)])
    except Exception as ex:  # deger icermez
        if GELISTIRME:
            raise
        if isinstance(ex, Dur):
            ileti = f"HATA: bolum {ex.bolum}; tur {ex.tur}"
        else:
            ileti = f"HATA: bolum {bolum}; tur {type(ex).__name__}"
        with open(os.path.join(a.cikti, "hata.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ileti + "\n")
        print(ileti)
        sys.exit(3)
    with open(os.path.join(a.cikti, "sonuc.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(S, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.cikti, "sonuc.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(metin) + "\n")
    for ad, satirlar in (("test_tablosu.csv", test_satir), ("nokta_tablosu.csv", nokta_satir)):
        with open(os.path.join(a.cikti, ad), "w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(satirlar)
    print("TAMAM: ciktilar yazildi:", a.cikti)


if __name__ == "__main__":
    main()
