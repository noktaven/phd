#!/usr/bin/env bash
# Tek WLTC sınamasının çalıştırılması (yonetici-istemleri.md, İstem 2, 4. adım).
# Dondurulan komut SINAMA_KOMUTU.txt'nin ilk satırından okunur; yalnız iki yer tutucu doldurulur; çalışma klasörü kör klasördür.
# Log, çıktı klasörünün DIŞINA yazılır: sina.py çıktı klasörü boş değilse başlamadan durur (sina.py 40-41).
# Çıktı klasörü ya da log zaten varsa hiçbir şey çalıştırılmaz (ikinci çalıştırmaya karşı).
# Sınamadan önce sahte bir dosyayla geçici klasörde denendi (cikti/on_deneme/sinama_calistir_deneme.txt).
# Kullanım: bash sinama_calistir.sh <kör_klasör> <sinama_olcum.csv> <çıktı_klasörü> <log_dosyası>
set -u
KOR="$1"; SY="$2"; CK="$3"; LOG="$4"
[ -e "$CK" ] && { echo "DURULDU: çıktı klasörü zaten var: $CK (çalıştırılmadı)"; exit 9; }
[ -e "$LOG" ] && { echo "DURULDU: log zaten var: $LOG (çalıştırılmadı)"; exit 9; }
[ -f "$SY" ] || { echo "DURULDU: sınama ölçüm dosyası yok: $SY (çalıştırılmadı)"; exit 9; }
mkdir -p "$(dirname "$LOG")" || exit 9
cd "$KOR" || exit 9
KOMUT="$(head -n 1 dondurma/SINAMA_KOMUTU.txt | tr -d '\r')"
K="${KOMUT/<SINAMA_OLCUM_CSV>/$SY}"
K="${K/<CIKTI_KLASORU>/$CK}"
{
  echo "# komut: $K"
  echo "# çalışma klasörü: $(pwd)"
  echo "# sınama ölçüm dosyası sha256: $(sha256sum "$SY" | cut -d' ' -f1)"
  echo "# LISTE.sha256 sha256: $(sha256sum dondurma/LISTE.sha256 | cut -d' ' -f1)"
  echo "# başlangıç: $(date '+%Y-%m-%d %H:%M:%S %z')"
  eval "$K" 2>&1
  echo "# çıkış kodu: $?"
  echo "# bitiş: $(date '+%Y-%m-%d %H:%M:%S %z')"
} > "$LOG"
tail -n 3 "$LOG"
