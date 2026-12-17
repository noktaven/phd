"""Sahte veride bulunan degerleri ureticinin tasarimdan hesapladigi beklenen degerlerle karsilastirir.

Kullanim: python sahte_karsilastir.py <sahte veri klasoru> <cozumle.py cikti klasoru> <bicim on denetimi ciktisi.txt> <rapor.txt>
Yalniz sahte veriyle kullanilir. Cikis kodu: 0 = hepsi tuttu, 1 = tutmayan var.
"""
import csv
import json
import math
import os
import sys

TOL = 1e-9


def yakin(a, b):
    return abs(a - b) <= TOL * max(1.0, abs(a), abs(b))


def main():
    sahte, cikti, on_txt, rapor = sys.argv[1:5]
    B = json.load(open(os.path.join(sahte, "beklenen.json"), encoding="utf-8"))
    S = json.load(open(os.path.join(cikti, "sonuc.json"), encoding="utf-8"))
    T = {f"{r['deney']}|{r['hucre']}|{r['set']}": r for r in csv.DictReader(open(os.path.join(cikti, "test_tablosu.csv"), encoding="utf-8"))}
    on = open(on_txt, encoding="utf-8").read()
    Y, hata = [], 0

    def den(ad, ok, ek=""):
        nonlocal hata
        hata += 0 if ok else 1
        Y.append(f"{'TUTTU' if ok else 'TUTMADI'}: {ad}" + (f" -- {ek}" if ek else ""))

    bozuk = "tanimsiz" in B
    tanimsiz = B.get("tanimsiz", {})
    gecersiz_hucre = set(B.get("hucre_gecersiz", []))
    x_tanimsiz = set(B.get("x_tanimsiz", []))
    den("test sayisi", len(T) == len(B["test"]), f"bulunan {len(T)}, beklenen {len(B['test'])}")
    # ---- test basina x, k, R50 (uc sure), R12
    enb = {"x": 0.0, "R50_1s": 0.0, "R50_10s": 0.0, "R50_01s": 0.0, "R12_1s": 0.0}
    sayi = {k: 0 for k in enb}
    k_yanlis, neden_yanlis, tanimsiz_olmali = 0, [], 0
    for anahtar, b in B["test"].items():
        r = T.get(anahtar)
        if r is None:
            continue
        e, c, n = anahtar.split("|")
        hucre_bozuk = f"{e}|{c}" in gecersiz_hucre
        if hucre_bozuk or anahtar in x_tanimsiz:
            if not math.isnan(float(r["x"])):
                tanimsiz_olmali += 1
        else:
            enb["x"] = max(enb["x"], abs(float(r["x"]) - b["x"]))
            sayi["x"] += 1
        bek_neden = tanimsiz.get(anahtar)
        if hucre_bozuk and bek_neden is None:
            bek_neden = "k_yok"
        if bek_neden == "darbe_sayisi":
            if r["gecerli"] != "0" or r["neden"] != "darbe_sayisi":
                neden_yanlis.append(anahtar)
            continue
        if bek_neden is not None:
            if r["R50_1s_neden"] != bek_neden or not math.isnan(float(r["R50_1s_ohm"])):
                neden_yanlis.append(anahtar)
            continue
        if r["R50_1s_neden"] != "":
            neden_yanlis.append(anahtar)
            continue
        if int(r["k"]) != b["k"]:
            k_yanlis += 1
        for ad, sut in (("R50_1s", "R50_1s_ohm"), ("R50_10s", "R50_10s_ohm"), ("R50_01s", "R50_01s_ohm"), ("R12_1s", "R12_1s_ohm")):
            v = float(r[sut])
            if math.isnan(v):
                enb[ad] = float("inf")
                continue
            enb[ad] = max(enb[ad], abs(v - b[ad]) / b[ad])
            sayi[ad] += 1
    for ad, v in enb.items():
        den(f"test basina {ad} (en buyuk {'mutlak' if ad == 'x' else 'goreli'} fark, {sayi[ad]} test)", v <= TOL, f"{v:.2e}")
    den("R50'yi kusatan darbe numarasi k", k_yanlis == 0, f"yanlis {k_yanlis}")
    den("tanimsizlik nedenleri (beklenen tanimsiz testler tanimsiz, obur testler tanimli)", not neden_yanlis, ", ".join(neden_yanlis[:8]))
    if bozuk:
        den("gecersiz ozetli hucrenin ve inf C/10'lu testin x'i tanimsiz", tanimsiz_olmali == 0, f"tanimli kalan {tanimsiz_olmali}")
    # ---- A'nin temel nicelikleri ve omur sonu (yalniz temiz veri)
    if "duzey" in B:
        A = S["olcu"]["ana"]["A"]["duzey"]
        for L, b in B["duzey"].items():
            a = A[L]
            ok = a["K"] == b["K"] and a["N"] == b["N"]
            ek = f"K {a['K']}/{b['K']}, N {a['N']}/{b['N']}"
            for ad, bad in (("sw", "sigma_w"), ("sb", "sigma_b"), ("r", "r"), ("F", "F")):
                if bad in b:
                    ok = ok and a[ad] is not None and yakin(a[ad], b[bad])
                    ek += f"; {bad} {a[ad]:.6g}/{b[bad]:.6g}"
            den(f"A, L={L}", ok, ek)
        D = S["olcu"]["ana"]["D"]["esik"]
        for th in ("1.25", "1.5"):
            yanlis = 0
            for h in D[th]["hucre"]:
                b = B["eol"][f"{h['e']}|{h['c']}|{th}"]
                if (b is None) != (h["x_esik"] is None) or (b is not None and not yakin(b, h["x_esik"])):
                    yanlis += 1
            den(f"D, {th} R0: hucre basina esige ulasilan kayip (40 hucre)", yanlis == 0, f"yanlis {yanlis}")
    # ---- bicim on denetimi
    bo = B["on_denetim"]
    den("on denetim sonucu", ("SONUC: GECTI" in on) == (bo["sonuc"] == "GECTI"), bo["sonuc"])
    if not bozuk:
        for parca in ("gecen hucre 40/40", "toplam 265", "gecen test 265/265", "6625/6625", "O5 GECTI", "O6 GECTI", "O7 GECTI", "O8 GECTI"):
            den(f"on denetim: '{parca}'", parca in on)
    else:
        for parca in (f"gecen hucre {bo['O1_gecen']}/40", f"cift sette eksik dosya {bo['O2_eksik_gitt']}", f"toplam {bo['O2_test']}",
                      f"gecen test {bo['O3_gecen']}/{bo['O2_test']}", f"{bo['O3_gecen'] * 25 - bo['O4_gecmeyen_darbe']}/{bo['O3_gecen'] * 25}",
                      f"sayisi 2 -- bulunan {bo['O5']}", f"bulunan {bo['O6']} ((i): 1, (ii): 1)", f"yok -- bulunan {bo['O7']};",
                      "SONUC: KALDI (O1, O2, O3, O4, O5, O6, O7)"):
            den(f"on denetim: '{parca}'", parca in on)
    Y.append("")
    Y.append(f"SONUC: {'HEPSI TUTTU' if hata == 0 else str(hata) + ' MADDE TUTMADI'}")
    open(rapor, "w", encoding="utf-8", newline="\n").write("\n".join(Y) + "\n")
    print("\n".join(Y))
    sys.exit(0 if hata == 0 else 1)


if __name__ == "__main__":
    main()
