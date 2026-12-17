#!/usr/bin/env bash
# Adim 32, SAPMA 1: duzeltilmis dinlenme ornegi kuraliyla bicim on denetimi ve yeniden calistirma (ana plan 8.4, 8.6).
# 32-Kirkaldy-cozumleme klasorunden calistirilir: bash betik/sapma1/calistir.sh
# Sira: (1) betikler sabit kopyalarla bayt bayt karsilastirilir ve liste dis kayittaki SHA-256 ile karsilastirilir;
# (2) bicim on denetimi gercek veride bir kez calisir; (3) yalniz butun maddeler gecerse cozumleme bir kez calisir.
# Daha once calistirildiysa (cikti dosyasi varsa) yeniden calistirmaz.
set -euo pipefail
VERI="../26-Kirkaldy-veri-on-denetimi/veri/kirkaldy2024"
DON="cikti/sapma1/dondurma"
ON="cikti/sapma1/bicim_on_denetim.txt"
SONUC="cikti/sapma1/sonuc"
GUNLUK="cikti/sapma1/calistirma.log"
BETIK="betik/sapma1"
IS=4
# paket surumleri sabit (sahte sinama bu surumlerle yapildi)
UVR=(uv run --no-project --python 3.12 --with pandas==3.1.1 --with numpy==2.5.5 --with scipy==1.18.1 python -I -B -X utf8)

[ -z "${KIRK_GELISTIRME:-}" ] || { echo "DURDU: KIRK_GELISTIRME tanimli"; exit 1; }
[ -z "${KIRK_EK_KOSULSUZ:-}" ] || { echo "DURDU: KIRK_EK_KOSULSUZ disaridan tanimli"; exit 1; }
[ -f "$DON/LISTE.sha256" ] || { echo "DURDU: sabit kopyalar yok ($DON)"; exit 1; }
[ -f cikti/sapma1/dis_kayit_sha.txt ] || { echo "DURDU: dis kayit yok (cikti/sapma1/dis_kayit_sha.txt)"; exit 1; }
LISTE_SHA=$(sha256sum "$DON/LISTE.sha256" | cut -d' ' -f1)
[ "$LISTE_SHA" = "$(tr -d ' \r\n' < cikti/sapma1/dis_kayit_sha.txt)" ] || { echo "DURDU: liste dis kayittaki SHA-256 ile ayni degil"; exit 1; }
( cd "$DON" && sha256sum --check --quiet LISTE.sha256 ) || { echo "DURDU: sabit kopyalar listeyle tutmuyor"; exit 1; }
while read -r asil kopya; do
  cmp -s "$BETIK/$asil" "$DON/$kopya" || { echo "DURDU: $BETIK/$asil sabit kopyayla ayni degil"; exit 1; }
done <<'ESLEME'
kirk_veri.py 01-veri-katmani.py
kirk_ist.py 02-istatistik.py
kirk_model.py 03-model.py
cozumle.py 04-cozumle.py
bicim_on_denetim.py 05-bicim-on-denetimi.py
calistir.sh 06-calistir.sh
ESLEME
# ortam denetimi: veri klasoru ve bes zip yerinde degilse hicbir sey calistirilmaz, cikti dosyasi olusmaz
[ -d "$VERI" ] || { echo "DURDU: veri klasoru yok ($VERI)"; exit 1; }
ZIP_SAYISI=$(find "$VERI" -maxdepth 1 -type f -name 'Expt *.zip' | wc -l)
[ "$ZIP_SAYISI" -eq 5 ] || { echo "DURDU: veri klasorunde 5 'Expt *.zip' bekleniyordu, bulunan $ZIP_SAYISI"; exit 1; }
command -v uv > /dev/null || { echo "DURDU: uv bulunamadi"; exit 1; }
[ -e "$ON" ] && { echo "DURDU: bicim on denetimi ciktisi zaten var; ikinci kez calistirilmaz"; exit 1; }
[ -e "$SONUC" ] && { echo "DURDU: sonuc klasoru zaten var; ikinci kez calistirilmaz"; exit 1; }
[ -e "${SONUC}_ek_kosulsuz" ] && { echo "DURDU: ek kosulsuz sonuc klasoru zaten var; ikinci kez calistirilmaz"; exit 1; }

echo "basla $(date '+%Y-%m-%d %H:%M:%S %z'); liste $LISTE_SHA" > "$GUNLUK"
set +e
"${UVR[@]}" "$BETIK/bicim_on_denetim.py" "$VERI" "$ON" --is "$IS" > /dev/null 2>> "$GUNLUK"
KOD=$?
set -e
echo "bicim on denetimi cikis kodu $KOD; $(date '+%Y-%m-%d %H:%M:%S')" >> "$GUNLUK"
cat "$ON"
if [ "$KOD" -ne 0 ]; then
  echo "DURDU: bicim on denetimi gecmedi; cozumleme calistirilmadi (ana plan 8.3)" | tee -a "$GUNLUK"
  exit 1
fi
set +e
"${UVR[@]}" "$BETIK/cozumle.py" "$VERI" "$SONUC" --is "$IS" >> "$GUNLUK" 2>&1
KOD=$?
set -e
echo "cozumleme cikis kodu $KOD; bitti $(date '+%Y-%m-%d %H:%M:%S %z')" >> "$GUNLUK"
( cd "$SONUC" && sha256sum * ) >> "$GUNLUK" 2>/dev/null || true
if [ "$KOD" -eq 0 ]; then
  # sapma dosyasinda onceden yazilan karsilastirma calistirmasi: ek kosul kapali (bozuk olcumlu test cozumlemeye girer)
  set +e
  KIRK_EK_KOSULSUZ=1 "${UVR[@]}" "$BETIK/cozumle.py" "$VERI" "${SONUC}_ek_kosulsuz" --is "$IS" >> "$GUNLUK" 2>&1
  KOD2=$?
  set -e
  echo "ek kosulsuz cozumleme cikis kodu $KOD2; bitti $(date '+%Y-%m-%d %H:%M:%S %z')" >> "$GUNLUK"
  ( cd "${SONUC}_ek_kosulsuz" && sha256sum * ) >> "$GUNLUK" 2>/dev/null || true
  [ "$KOD2" -eq 0 ] || KOD=$KOD2
fi
tail -n 12 "$GUNLUK"
exit "$KOD"
