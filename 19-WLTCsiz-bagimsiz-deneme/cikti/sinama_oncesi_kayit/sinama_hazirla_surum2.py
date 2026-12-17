# Tek WLTC sınamasının ölçüm dosyasını üretir (yonetici-istemleri.md, İstem 2, 2. adım).
# kit_cu_R.csv'den parameter_id 65-76 satırlarını alır. Yol veri_hazirla.py ile aynıdır: pd.read_csv -> süz -> to_csv(index=False);
# satırlar kaynaktaki sırasıyla, değerler dönüştürülmeden yazılır.
# Sürüm 2. İlk sürüm (cikti/sinama_oncesi_kayit/sinama_hazirla.py) kendi yol denetiminde durdu ve dosya yazmadı: pandas 2.2.3'ün
# varsayılan okuyucusu ondalık sayıların son hanesini değiştiriyor. Bu sürüm float_precision="round_trip" ile okur; ayrıca
# yazılacak satırların kaynak tablodaki satırlarla metin olarak birebir aynı olduğunu denetler.
# Yol denetimi: aynı okumadan eğitim satırları (parameter_id <= 64) geçici bir dosyaya yazılır ve kör klasördeki
# kit_cu_R_egitim.csv ile bayt bayt karşılaştırılır; tutmazsa sınama dosyası yazılmaz.
# Ekrana yalnız satır, hücre ve koşul sayısı yazılır; ölçüm değeri yazılmaz. Çıkış dosyası zaten varsa çalışmaz.
# WLTC dosyası üretilmeden önce yazıldı; SHA-256'sı cikti/sinama_oncesi_kayit/ altındaki ek listede.
# Kullanım: python sinama_hazirla.py <kit_cu_R.csv> <kit_cu_R_egitim.csv> <cikis.csv>
import hashlib
import os
import sys
import tempfile

import pandas as pd

BEKLENEN_SATIR = 3875      # cikti/veri_hazirla.log: atılan (WLTC) satır
BEKLENEN_EGITIM = 16120    # cikti/veri_hazirla.log: eğitim satırı
SATIR_SONU = bytes([13, 10])  # kaynak tablo ve pandas'ın Windows'ta yazdığı dosyalar CRLF


def dur(mesaj):
    print("HAZIRLIK DURDU: " + mesaj)
    sys.exit(2)


def oku(yol):
    with open(yol, "rb") as f:
        return f.read()


def sha(yol):
    return hashlib.sha256(oku(yol)).hexdigest()


if len(sys.argv) != 4:
    dur("kullanim: sinama_hazirla.py <kit_cu_R.csv> <kit_cu_R_egitim.csv> <cikis.csv>")
cu, egitim, out = sys.argv[1:4]
if os.path.exists(out):
    dur("cikis dosyasi zaten var: " + out)

d = pd.read_csv(cu, float_precision="round_trip")
e = d[d.parameter_id <= 64]
s = d[d.parameter_id >= 65]

with tempfile.TemporaryDirectory() as g:
    # Yol denetimi: eğitim satırları aynı yoldan yazılınca kör klasördeki dosyayla bayt bayt aynı mı?
    gecici = os.path.join(g, "egitim_yeniden.csv")
    e.to_csv(gecici, index=False)
    if sha(gecici) != sha(egitim):
        dur("egitim satirlari ayni yoldan yazilinca kit_cu_R_egitim.csv ile bayt bayt ayni cikmadi")
    # Değer denetimi için sınama satırlarının geçici yazımı
    gecici = os.path.join(g, "sinama_gecici.csv")
    s.to_csv(gecici, index=False)
    yazilan = [x for x in oku(gecici).split(SATIR_SONU) if x]

if list(s.columns) != pd.read_csv(egitim, nrows=0).columns.tolist():
    dur("sutunlar ya da siralari kit_cu_R_egitim.csv ile ayni degil")
if len(e) != BEKLENEN_EGITIM or len(e) + len(s) != len(d):
    dur(f"egitim satiri {len(e)}, sinama satiri {len(s)}, kaynak satir {len(d)}")
kosullar = sorted(int(p) for p in s.parameter_id.unique())
if kosullar != list(range(65, 77)):
    dur(f"kosul numaralari 65-76 degil: {kosullar}")
if s.hucre.nunique() != 36:
    dur(f"hucre sayisi 36 degil: {s.hucre.nunique()}")
if len(s) != BEKLENEN_SATIR:
    dur(f"satir sayisi {BEKLENEN_SATIR} degil: {len(s)}")

# Değer denetimi: yazılacak satırlar kaynak tablonun 65-76 satırlarıyla metin olarak birebir aynı mı? (satır basılmaz)
kaynak = oku(cu).split(SATIR_SONU)
k = kaynak[0].split(b",").index(b"parameter_id")
beklenen = [kaynak[0]] + [x for x in kaynak[1:] if x and int(float(x.split(b",")[k])) >= 65]
if yazilan != beklenen:
    dur("yazilacak satirlar kaynak tablodaki satirlarla metin olarak ayni degil")

os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
s.to_csv(out, index=False)
print("yol denetimi: egitim satirlari bayt bayt ayni")
print("deger denetimi: sinama satirlari kaynak tabloyla metin olarak ayni")
print("sinama satir", len(s), "hucre", s.hucre.nunique(), "kosul", len(kosullar))
print("sha256", sha(out))
