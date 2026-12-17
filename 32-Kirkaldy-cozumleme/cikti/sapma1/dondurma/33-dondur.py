"""Sapma 1: duzeltilmis kodu, sapma dosyasini, teshis ciktilarini ve ilk calistirmanin ciktilarini sabitler.

Kullanim (2-LLM-calisma-alani klasorunden):
  python -I -X utf8 32-Kirkaldy-cozumleme/betik/sapma1/dondur.py . 32-Kirkaldy-cozumleme/cikti/sapma1/dondurma

Hedef klasor bos degilse durur. Dosyalar notr adlarla bayt bayt kopyalanir; LISTE.sha256 yazilir.
betik/sapma1/calistir.sh, betikleri bu kopyalarla karsilastirir (01-06 ayni adlarla).
"""
import hashlib
import shutil
import sys
from pathlib import Path

A = "32-Kirkaldy-cozumleme/"
B = A + "betik/sapma1/"
C = A + "cikti/sapma1/"
DOSYALAR = [  # (kaynak, kokten goreli; sabit kopyanin adi)
    (B + "kirk_veri.py", "01-veri-katmani.py"),
    (B + "kirk_ist.py", "02-istatistik.py"),
    (B + "kirk_model.py", "03-model.py"),
    (B + "cozumle.py", "04-cozumle.py"),
    (B + "bicim_on_denetim.py", "05-bicim-on-denetimi.py"),
    (B + "calistir.sh", "06-calistir.sh"),
    (B + "sahte_veri_uret.py", "07-sahte-veri-uret.py"),
    (B + "sahte_karsilastir.py", "08-sahte-karsilastir.py"),
    (C + "sahte_temiz_karsilastirma.txt", "09-sahte-temiz-karsilastirma.txt"),
    (C + "sahte_bozuk_karsilastirma.txt", "10-sahte-bozuk-karsilastirma.txt"),
    (C + "sahte_temiz/sonuc.txt", "11-sahte-temiz-sonuc.txt"),
    (C + "sahte_temiz/sonuc.json", "12-sahte-temiz-sonuc.json"),
    (C + "sahte_temiz_on_denetim.txt", "13-sahte-temiz-on-denetim.txt"),
    (C + "sahte_bozuk_on_denetim.txt", "14-sahte-bozuk-on-denetim.txt"),
    (C + "ilk_kod_gecis_kayitli_sahte_karsilastirma.txt", "15-ilk-kod-gecis-kayitli-sahte.txt"),
    (A + "sapma/sapma-1.md", "16-sapma-1.md"),
    (A + "sapma/cikti/kod_farki.diff", "17-kod-farki.diff"),
    (A + "sapma/betik/teshis1.py", "18-teshis1.py"),
    (A + "sapma/cikti/teshis1.txt", "19-teshis1.txt"),
    (A + "sapma/betik/teshis2.py", "20-teshis2.py"),
    (A + "sapma/cikti/teshis2.txt", "21-teshis2.txt"),
    (A + "sapma/betik/teshis3.py", "34-teshis3.py"),
    (A + "sapma/cikti/teshis3.txt", "35-teshis3.txt"),
    (A + "sapma/betik/teshis4.py", "36-teshis4.py"),
    (A + "sapma/cikti/teshis4.txt", "37-teshis4.txt"),
    (C + "ek_kosulsuz_bozuk_sahte_karsilastirma.txt", "38-ek-kosulsuz-bozuk-sahte.txt"),
    (A + "denetim/sapma1/bagimsiz.py", "39-denetci-bagimsiz.py"),
    (A + "denetim/sapma1/bagimsiz.txt", "40-denetci-bagimsiz.txt"),
    (A + "denetim/sapma1/kenar_sapma1.py", "41-denetci-kenar.py"),
    (A + "denetim/sapma1/kenar_sapma1.txt", "42-denetci-kenar.txt"),
    (A + "sapma/cikti/sapma_denetimi.md", "22-sapma-denetimi.md"),
    (A + "sapma/cikti/sapma_denetimi_yanit.md", "23-sapma-denetimi-yaniti.md"),
    # ilk calistirmanin ciktilari (oldugu gibi)
    (A + "cikti/bicim_on_denetim.txt", "24-ilk-calistirma-on-denetim.txt"),
    (A + "cikti/calistirma.log", "25-ilk-calistirma-gunluk.log"),
    (A + "cikti/sonuc/sonuc.txt", "26-ilk-calistirma-sonuc.txt"),
    (A + "cikti/sonuc/sonuc.json", "27-ilk-calistirma-sonuc.json"),
    (A + "cikti/sonuc/test_tablosu.csv", "28-ilk-calistirma-test-tablosu.csv"),
    (A + "cikti/sonuc/nokta_tablosu.csv", "29-ilk-calistirma-nokta-tablosu.csv"),
    (A + "cikti/dondurma/LISTE.sha256", "30-ilk-kod-listesi.sha256"),
    (C + "calistir_sinamasi.txt", "31-calistir-sinamasi.txt"),
    (B + "calistir_sinamasi.sh", "32-calistir-sinamasi.sh"),
    (B + "dondur.py", "33-dondur.py"),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    kok, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    if hedef.exists() and any(hedef.iterdir()):
        sys.exit(f"DURDU: {hedef} bos degil; onceki sabitlemenin uzerine yazilmaz.")
    for kaynak, _ in DOSYALAR:
        if not (kok / kaynak).is_file():
            sys.exit(f"DURDU: kaynak yok: {kaynak}")
    hedef.mkdir(parents=True, exist_ok=True)
    satirlar = []
    for kaynak, ad in DOSYALAR:
        k = kok / kaynak
        shutil.copyfile(k, hedef / ad)
        a, b = sha(k), sha(hedef / ad)
        if a != b:
            sys.exit(f"DURDU: kopya tutmuyor: {kaynak}")
        satirlar.append(f"{b}  {ad}")
        print(f"{b}  {ad}  <- {kaynak}")
    liste = hedef / "LISTE.sha256"
    liste.write_bytes(("\n".join(satirlar) + "\n").encode("utf-8"))
    print(f"\nLISTE.sha256: {sha(liste)}")


if __name__ == "__main__":
    main()
