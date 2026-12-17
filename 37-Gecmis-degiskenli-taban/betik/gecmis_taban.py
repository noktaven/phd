# Adım 37 (sonradan): koşul etiketi kullanmayan geçmiş değişkenli taban. Kural: ..\kural.md (hesaptan önce yazıldı).
# 04-Direnc-modeli\betik\egitim_ek.py'nin cv/uydur/tasarim işlevleri DEĞİŞTİRİLMEDEN içe aktarılır. Yalnız koşul 1-64; WLTC okunmaz.
# Kullanım: python gecmis_taban.py <04-Direnc-modeli\betik> <kit_cu_R.csv> <kit_kosul.csv> <egitim_ek_cv.csv> <çıktı klasörü>
import os
import sys

BETIK, CU, KS, ESKI, CIKTI = sys.argv[1:6]
sys.path.insert(0, BETIK)
import numpy as np
import pandas as pd
import ortak as O
import egitim_ek as EK

sys.stdout.reconfigure(encoding="utf-8")


def main():
    m = O.yukle(CU, KS, egitim=True)
    assert m.parameter_id.max() <= 64
    P = O.uydurma_noktalari(m)
    P["lngun"] = np.log(P.gun.values)
    P["efck"] = P.efc.values / 1000.0
    P["L"] = P.lngun - 5.5
    P["E"] = P.efck - 0.5
    P["L2"] = P.L ** 2
    P["E2"] = P.E ** 2
    P["LE"] = P.L * P.E
    P["T_grup"] = P["T"]
    P["chg_grup"] = np.where(P.tur == "cevrim", P.chg, np.nan)
    modeller = {
        "TEK": [], "TEK+lngun": ["lngun"], "ANA_B2": ["u", "chg_", "h100", "d0"],
        "G2": ["L", "E"], "G5": ["L", "E", "L2", "E2", "LE"],
    }
    satir = []
    for ad, cols in modeller.items():
        for an, et in (("parameter_id", "LOCO"), ("T_grup", "LOTO"), ("chg_grup", "LOChO")):
            row, _ = EK.cv((ad, cols, P, an))
            row["cv"] = et
            satir.append(row)
    R = pd.DataFrame(satir)
    # yeniden üretim denetimi
    eski = pd.read_csv(ESKI)
    for ad in ("TEK", "TEK+lngun", "ANA_B2"):
        for et in ("LOCO", "LOTO", "LOChO"):
            a = R[(R.model == ad) & (R.cv == et)].iloc[0]
            b = eski[(eski.model == ad) & (eski.cv == et)].iloc[0]
            for c in ("puan", "cevrim_x>20"):
                assert abs(a[c] - b[c]) < 5e-3, f"yeniden uretilemedi: {ad} {et} {c}: {a[c]} / {b[c]}"
    os.makedirs(CIKTI, exist_ok=True)
    R.to_csv(os.path.join(CIKTI, "gecmis_taban_cv.csv"), index=False)
    # tam uydurma katsayıları (betimsel)
    kat = []
    for ad in ("G2", "G5"):
        cols = modeller[ad]
        th = EK.uydur(P.x.values, EK.tasarim(P, cols), P.z.values)
        kat.append(dict(model=ad, **{f"f_{i}": th[i] for i in range(3)}, **{f"g_{c}": v for c, v in zip(cols, th[3:])}))
    Kt = pd.DataFrame(kat)
    Kt.to_csv(os.path.join(CIKTI, "gecmis_taban_katsayi.csv"), index=False)
    pd.set_option("display.width", 250)
    with open(os.path.join(CIKTI, "gecmis_taban.txt"), "w", encoding="utf-8", newline="\n") as fh:
        def p(*a):
            s = " ".join(str(x) for x in a)
            print(s)
            fh.write(s + "\n")
        p("ADIM 37 (SONRADAN): kosul etiketi kullanmayan gecmis degiskenli taban; egitim noktasi", len(P), "| kosul", P.parameter_id.nunique(), "| WLTC yok")
        p("TEK, TEK+lngun ve ANA_B2 satirlari 04-Direnc-modeli\\cikti\\egitim_ek_cv.csv ile ayni (fark < 0.005)")
        cols = ["model", "terimler", "npar", "<=%10", "%10-20", "%20-30", ">%30", "puan", "cevrim_x>20"]
        for c in ("LOCO", "LOTO", "LOChO"):
            p(f"\n== {c} (disarida kalan noktalar; RMSE, R'nin %'si) ==")
            p(R[R.cv == c][cols].round(2).to_string(index=False))
        p("\n== tam uydurma katsayilari (betimsel) ==\n", Kt.round(4).to_string(index=False))
        g = R[R.cv == "LOCO"].set_index("model").puan
        delta = g["TEK"] - g["ANA_B2"]
        en = min(("G2", "G5"), key=lambda k: g[k])
        k = (g["TEK"] - g[en]) / delta
        okuma = "gecmis degiskenleri kosul bagimliliginin buyuk kismini tasiyor" if k >= 0.5 else ("gecmis degiskenleri kosul terimlerinin yerini tutmuyor" if k < 0.25 else "kismen")
        p(f"\n== OKUMA (kural.md) ==\nLOCO: TEK {g['TEK']:.3f}, ANA_B2 {g['ANA_B2']:.3f}, fark {delta:.3f}; G2 {g['G2']:.3f}, G5 {g['G5']:.3f}; en iyi etiketsiz {en}; kapanan pay k = {k:.3f} -> {okuma}")
        p(f"tek terimli bicimler (onceden bilinen): TEK+lngun {g['TEK+lngun']:.3f}, k = {(g['TEK'] - g['TEK+lngun']) / delta:.3f}")


if __name__ == "__main__":
    main()
