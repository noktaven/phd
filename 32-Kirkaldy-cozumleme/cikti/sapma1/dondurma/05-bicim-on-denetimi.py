"""Ikinci calisma: bicim on denetimi (ana plan 8.3, O1-O8).

Kullanim: python bicim_on_denetim.py <veri klasoru> <cikti.txt> [--is N]
Cozumlemeyle ayni okuma ve darbe bulma islevlerini (kirk_veri.py) kullanir. Ciktiya yalniz GECTI/KALDI,
sayimlar, yer bilgisi ve O8'in plandaki dort sayisi yazilir; direnc, gerilim, kapasite ve kayip degeri yazilmaz.
Cikis kodu: 0 = butun maddeler gecti, 1 = en az bir madde kaldi, 2 = betik hatasi.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I ile calisirken betik klasoru yolda degildir
import kirk_veri as kv  # noqa: E402

BEKLENEN_TEST = {"1": 63, "2,2": 42, "3": 56, "4": 40, "5": 64}   # AP 8.3 O2
BEKLENEN_EKSI_ADIM = 2                                             # AP 8.3 O5
Q_ALT, Q_UST = 190.0, 210.0                                        # AP 8.3 O8


def calistir(veri_klasoru, is_sayisi):
    V = kv.veri_kur(veri_klasoru, is_sayisi)
    H, T = V["hucre"], V["test"]
    Y, gecti = [], {}

    def den(kod, aciklama, ok, ek=""):
        gecti[kod] = bool(ok)
        Y.append(f"  {kod} {'GECTI' if ok else 'KALDI'}: {aciklama}" + (f" -- {ek}" if ek else ""))

    beklenen_T = {(e, c): Tc for (e, Tc), harfler in kv.BEKLENEN_HUCRE.items() for c in harfler}
    beklenen = list(beklenen_T)
    # ---- O1
    iyi, fazla = 0, sorted(set(H) - set(beklenen))
    sic_tutmaz = sum(1 for k in beklenen if k in H and H[k]["T"] != beklenen_T[k])
    for k in beklenen:
        h = H.get(k)
        if h and h["ozet"]["gecerli"] and h["ozet"]["n_set"] == h["c10_sayisi"] and "hata_turu" not in h["ozet"] \
                and h["T"] == beklenen_T[k]:
            iyi += 1
    den("O1", "40 hucrenin ozet dosyasi okunuyor; set numaralari 0'dan birer artiyor, yinelenmiyor; set sayisi C/10 dosya sayisini tutuyor; "
        "dosya adindaki sicaklik plandaki kosul tablosunu tutuyor",
        iyi == len(beklenen) and not fazla,
        f"gecen hucre {iyi}/{len(beklenen)}; beklenmeyen hucre {len(fazla)}; sicakligi tabloyu tutmayan hucre {sic_tutmaz}")
    # ---- O2
    sayim = {e: 0 for e in kv.DENEYLER}
    eksik, fazla_test, sonlu_degil = 0, 0, 0
    for (e, c, r), o in T.items():
        if e in sayim:
            sayim[e] += 1
        h = H.get((e, c))
        if r % 2 != 0 or not h or r not in h["ozet"]["C"]:
            fazla_test += 1
        if not np.isfinite(o.get("C_n", float("nan"))):
            sonlu_degil += 1
    for k in beklenen:
        h = H.get(k)
        if not h:
            continue
        for n in h["ozet"]["C"]:
            if n % 2 == 0 and (k[0], k[1], n) not in T:
                eksik += 1
    sayim_ok = all(sayim[e] == BEKLENEN_TEST[e] for e in kv.DENEYLER)
    den("O2", "Her cift sette 25 darbeli GITT dosyasi var (deney basina 63, 42, 56, 40, 64; toplam 265); her uzun testin C/10 kapasitesi sonlu",
        sayim_ok and eksik == 0 and fazla_test == 0 and sonlu_degil == 0,
        "test sayisi " + ", ".join(f"{e}: {sayim[e]}" for e in kv.DENEYLER) + f"; toplam {sum(sayim.values())}; "
        f"cift sette eksik dosya {eksik}; ozette karsiligi olmayan ya da tek setteki dosya {fazla_test}; C/10'u sonlu olmayan test {sonlu_degil}")
    # ---- O3
    gecerli = {k: o for k, o in T.items() if o.get("gecerli")}
    neden = {}
    for o in T.values():
        if not o.get("gecerli"):
            neden[o.get("neden")] = neden.get(o.get("neden"), 0) + 1
    hata_tur = {}
    for o in T.values():
        if "hata_turu" in o:
            hata_tur[o["hata_turu"]] = hata_tur.get(o["hata_turu"], 0) + 1
    cok_parca = sum(1 for o in T.values() if o.get("n_parca", 1) > 1)
    den("O3", "Her testte baskin grup (eksi, 0,5C, sinif ici) ve 25 darbe", len(gecerli) == len(T) and len(T) > 0,
        f"gecen test {len(gecerli)}/{len(T)}" + ("; " + ", ".join(f"{k}: {v}" for k, v in sorted(neden.items(), key=str)) if neden else "")
        + ("; okuma hatasinin turu: " + ", ".join(f"{k}: {v}" for k, v in sorted(hata_tur.items())) if hata_tur else "")
        + f"; birden cok parcali test {cok_parca}")
    # ---- O4
    n_darbe = sum(kv.DARBE_SAYISI for _ in gecerli)
    ok4 = sum(int(np.sum(o["v_sonlu_1s"])) for o in gecerli.values())
    on_s = sum(int(np.sum(o["nokta"]["10s"])) for o in gecerli.values())
    gk_darbe = sum(o["gecis_kaydi_darbe"] for o in gecerli.values())
    gk_test = sum(1 for o in gecerli.values() if o["gecis_kaydi_darbe"] > 0)
    gk_enb = max((o["gecis_kaydi_enb"] for o in gecerli.values()), default=0)
    den("O4", "Her darbede dinlenme ornegi (SAPMA 1: t0'dan en az 0,05 s onceki son ornek) ve atlanan gecis kayitlari akimsiz, "
        "1 s noktasinda (+-0,05 s) darbe ornegi var ve gerilim bu iki ornekte sonlu",
        ok4 == n_darbe and n_darbe > 0, f"{ok4}/{n_darbe} (bilgi: 10 s noktasinda ornegi olan darbe {on_s}/{n_darbe}; "
        f"gecis kaydi atlanan darbe {gk_darbe}, bunlarin bulundugu test {gk_test}, bir darbede atlanan en cok kayit {gk_enb})")
    # ---- O5
    eksili = sorted(k for k, o in gecerli.items() if o["eksi_adim"] > 0)
    den("O5", f"Eksi zaman adimi bulunan test sayisi {BEKLENEN_EKSI_ADIM}", len(eksili) == BEKLENEN_EKSI_ADIM, f"bulunan {len(eksili)}")
    for (e, c, r) in eksili:
        o = gecerli[(e, c, r)]
        Y.append(f"      deney {e}, hucre {c}, RPT{r}: {o['eksi_adim']} adim; yer: " + "; ".join(o["eksi_yerler"]))
    # ---- O6
    n6 = sum(1 for o in gecerli.values() if o["bozuk_i"] or o["bozuk_ii"])
    n6i = sum(1 for o in gecerli.values() if o["bozuk_i"])
    n6ii = sum(1 for o in gecerli.values() if o["bozuk_ii"])
    den("O6", "AP 3.5'teki (i) ya da (ii) durumu bulunan test yok", n6 == 0, f"bulunan {n6} ((i): {n6i}, (ii): {n6ii})")
    # ---- O7, O8 (O5'teki testler disinda)
    kalan = {k: o for k, o in gecerli.items() if o["eksi_adim"] == 0}
    k_yok = sum(1 for o in kalan.values() if o["k_anma"] is None)
    n7 = sum(1 for o in kalan.values() if o["onceki_tam_degil"])
    den("O7", "O5'teki testler disinda, R50'yi kusatan ikinci darbeden once tam olmayan darbesi bulunan test yok", n7 == 0,
        f"bulunan {n7}; kusatan darbesi belirlenemeyen (C/10 sonlu degil ya da %50 25 darbe icinde degil) test {k_yok}")
    q = np.concatenate([o["q_ic"][:o["k_anma"]] for o in kalan.values() if o["k_anma"] is not None]) \
        if any(o["k_anma"] is not None for o in kalan.values()) else np.array([])
    if len(q):
        ort = float(np.median(q))
        dis = int(np.sum((q < Q_ALT) | (q > Q_UST)))
        den("O8", "O5'teki testler disinda, R50'yi kusatan ikinci darbeden onceki darbelerin darbe ici yukunun ortancasi 190-210 mAh icinde",
            Q_ALT <= ort <= Q_UST, f"darbe {len(q)}; en kucuk {q.min():.1f}, ortanca {ort:.1f}, en buyuk {q.max():.1f} mAh; 190-210 disinda {dis}")
    else:
        den("O8", "Darbe ici yuk hesaplanabilen darbe var", False, "darbe yok")
    hepsi = all(gecti.values())
    bas = ["BICIM ON DENETIMI (ana plan 8.3), SAPMA 1 ile: calistirmadan sonra duzeltilen dinlenme ornegi kurali.",
           "Yalniz GECTI/KALDI, sayim ve yer; direnc hesaplanip yazilmaz.",
           f"hucre (ozet dosyasi bulunan): {len(H)}; 25 darbeli GITT testi: {len(T)}", ""]
    son = ["", f"SONUC: {'GECTI (butun maddeler)' if hepsi else 'KALDI (' + ', '.join(k for k, v in gecti.items() if not v) + ')'}"]
    return bas + Y + son, hepsi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("veri")
    ap.add_argument("cikti")
    ap.add_argument("--is", dest="is_sayisi", type=int, default=4)
    a = ap.parse_args()
    try:
        satirlar, hepsi = calistir(a.veri, a.is_sayisi)
    except Exception as e:  # deger icermez
        satirlar, hepsi = [f"BETIK HATASI: {type(e).__name__}"], None
    with open(a.cikti, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(satirlar) + "\n")
    print("\n".join(satirlar))
    sys.exit(2 if hepsi is None else (0 if hepsi else 1))


if __name__ == "__main__":
    main()
