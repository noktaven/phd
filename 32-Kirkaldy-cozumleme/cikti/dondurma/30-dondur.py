"""Cozumleme kodunu, sahte sinama ciktilarini ve denetim kayitlarini sabitler.

Kullanim (2-LLM-calisma-alani klasorunden):
  python -I -X utf8 32-Kirkaldy-cozumleme/betik/dondur.py . 32-Kirkaldy-cozumleme/cikti/dondurma

1. Hedef klasor varsa ve bos degilse durur (onceki bir sabitlemenin uzerine yazilmaz).
2. Asagidaki dosyalar notr adlarla hedefe bayt bayt kopyalanir; kopya ile aslinin SHA-256'si karsilastirilir.
3. Hedefe LISTE.sha256 yazilir ("<sha256>  <ad>", LF). Listenin kendi SHA-256'si ekrana yazilir.
Dis kayitta (herkese acik depo) yalniz LISTE.sha256 bulunur; notr adlar verinin ve calismanin adini vermez.
calistir.sh, betik dosyalarini bu kopyalarla karsilastirir (ESLEME asagidakiyle ayni olmali).
"""
import hashlib
import shutil
import sys
from pathlib import Path

A = "32-Kirkaldy-cozumleme/"
DOSYALAR = [  # (kaynak, kokten goreli; sabit kopyanin adi)
    (A + "betik/kirk_veri.py", "01-veri-katmani.py"),
    (A + "betik/kirk_ist.py", "02-istatistik.py"),
    (A + "betik/kirk_model.py", "03-model.py"),
    (A + "betik/cozumle.py", "04-cozumle.py"),
    (A + "betik/bicim_on_denetim.py", "05-bicim-on-denetimi.py"),
    (A + "betik/calistir.sh", "06-calistir.sh"),
    (A + "betik/sahte_veri_uret.py", "07-sahte-veri-uret.py"),
    (A + "betik/sahte_karsilastir.py", "08-sahte-karsilastir.py"),
    (A + "cikti/sahte_temiz_karsilastirma.txt", "09-sahte-temiz-karsilastirma.txt"),
    (A + "cikti/sahte_bozuk_karsilastirma.txt", "10-sahte-bozuk-karsilastirma.txt"),
    (A + "cikti/sahte_temiz/sonuc.txt", "11-sahte-temiz-sonuc.txt"),
    (A + "cikti/sahte_temiz/sonuc.json", "12-sahte-temiz-sonuc.json"),
    (A + "cikti/sahte_temiz_on_denetim.txt", "13-sahte-temiz-on-denetim.txt"),
    (A + "cikti/sahte_bozuk_on_denetim.txt", "14-sahte-bozuk-on-denetim.txt"),
    (A + "uygulama-notlari.md", "15-uygulama-notlari.md"),
    (A + "cikti/kod_denetimi.md", "16-kod-denetimi.md"),
    (A + "cikti/kod_denetimi_yanit.md", "17-kod-denetimi-yaniti.md"),
    ("31-Kirkaldy-ek-plan/cikti/dondurma/LISTE.sha256", "18-ek-plan-listesi.sha256"),
    ("28-Kirkaldy-cozumleme-plani/cikti/dondurma/LISTE.sha256", "19-ana-plan-listesi.sha256"),
    (A + "denetim/yeniden_hesap.py", "20-denetci-yeniden-hesap.py"),
    (A + "denetim/yeniden_hesap_ana.txt", "21-denetci-yeniden-hesap-ana.txt"),
    (A + "denetim/yeniden_hesap_S1.txt", "22-denetci-yeniden-hesap-S1.txt"),
    (A + "denetim/yeniden_hesap_S2.txt", "23-denetci-yeniden-hesap-S2.txt"),
    (A + "denetim/yeniden_hesap_S3.txt", "24-denetci-yeniden-hesap-S3.txt"),
    (A + "denetim/kenar_durumlari.py", "25-denetci-kenar-durumlari.py"),
    (A + "denetim/kenar_durumlari.txt", "26-denetci-kenar-durumlari.txt"),
    (A + "denetim/hata_yolu.py", "27-denetci-hata-yolu.py"),
    (A + "denetim/hata_yolu.txt", "28-denetci-hata-yolu.txt"),
    (A + "cikti/calistir_sinamasi.txt", "29-calistir-sinamasi.txt"),
    (A + "betik/dondur.py", "30-dondur.py"),
    (A + "betik/calistir_sinamasi.sh", "31-calistir-sinamasi.sh"),
    (A + "denetim/cikti/calistir_sinamasi_denetci.txt", "32-denetci-calistir-sinamasi.txt"),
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
