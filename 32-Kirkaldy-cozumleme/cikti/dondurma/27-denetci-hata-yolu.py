"""Denetci: cozumle.py'nin hata yolu (AP 8.4). Kod degistirilmez; bir islev bellekte gecici olarak degistirilir.
Kullanim: python hata_yolu.py <32-... klasoru> kur|cozumleme
  kur: okunamayan bir GITT dosyasi iceren kucuk sahte veri klasoru yazar (denetim/cikti/veri_hata).
  cozumleme: sahte_temiz veride B bolumunde, iletisinde sayi tasiyan bir istisna firlatir; hata.txt'ye ne yazildigina bakar.
"""
import contextlib
import io
import os
import sys
import zipfile

KOK, IS = sys.argv[1], sys.argv[2]
if IS == "kur":
    d = os.path.join(KOK, "denetim", "cikti", "veri_hata")
    os.makedirs(d, exist_ok=True)
    with zipfile.ZipFile(os.path.join(d, "Expt 1 - X.zip"), "w") as z:
        z.writestr("Expt 1 - X/Summary Data/Performance Summary/Expt 1 - cell A (10degC) - Processed Data.csv",
                   "Ageing Sets,C/10 Capacity [mA h]\n0,4800\n")
        z.writestr("Expt 1 - X/Processed Timeseries Data/GITT Voltage Curves/cell A/Expt 1 - cell A - RPT0 - 25-pulse GITT 0.5C discharge data.csv",
                   "Time (s),Current (mA),Charge (mA.h),Temperature (degC)\n0,0,0,25\n1,0,0,25\n")   # gerilim sutunu yok
    print("yazildi", d)
else:
    sys.path.insert(0, os.path.join(KOK, "betik"))
    import cozumle as cz

    def bozuk(*a, **k):
        raise ValueError("R50 = 0.0123456 ohm")   # iletide deger var; ciktiya gecmemeli

    cz.ki.cozumle_B = bozuk
    cikti = os.path.join(KOK, "denetim", "cikti", "hata2")
    sys.argv = ["cozumle.py", os.path.join(KOK, "veri", "sahte_temiz"), cikti, "--is", "1"]
    tampon = io.StringIO()
    kod = None
    with contextlib.redirect_stdout(tampon):
        try:
            cz.main()
        except SystemExit as e:
            kod = e.code
    print("cikis kodu:", kod)
    print("ekran:", tampon.getvalue().strip())
    print("klasordeki dosyalar:", sorted(os.listdir(cikti)))
    print("hata.txt:", open(os.path.join(cikti, "hata.txt"), encoding="utf-8").read().strip())
    print("deger sizdi mi:", "0.0123" in tampon.getvalue() or "0.0123" in open(os.path.join(cikti, "hata.txt"), encoding="utf-8").read())
