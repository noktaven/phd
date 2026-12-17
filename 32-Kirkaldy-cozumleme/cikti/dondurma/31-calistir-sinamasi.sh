#!/usr/bin/env bash
# calistir.sh'in sahte veriyle uctan uca sinamasi (kod denetimi, bulgu 4). Gercek veriye dokunmaz.
# 32-Kirkaldy-cozumleme klasorunden: bash betik/calistir_sinamasi.sh <gecici klasor> <rapor.txt>
# Gecici klasorde calisma alaninin kucuk bir kopyasi kurulur; kopyadaki calistir.sh'ta yalniz VERI satiri sahte veriyi
# gosterecek bicimde degistirilir. Her durum icin beklenen ve bulunan cikis kodu ile son satir rapora yazilir.
set -uo pipefail
GEC="$1"; RAPOR="$2"
ASIL="$(pwd)"
UST="$(cd .. && pwd)"
: > "$RAPOR"
TUTMAYAN=0

kur() {  # kur <ad> <sahte veri klasoru>
  local K="$GEC/$1"; rm -rf "$K"; mkdir -p "$K/32-Kirkaldy-cozumleme/cikti" "$K/31-Kirkaldy-ek-plan/cikti/dondurma" "$K/28-Kirkaldy-cozumleme-plani/cikti/dondurma"
  cp -r "$ASIL/betik" "$K/32-Kirkaldy-cozumleme/betik"
  cp -r "$ASIL/denetim" "$K/32-Kirkaldy-cozumleme/denetim" 2>/dev/null
  cp "$ASIL/uygulama-notlari.md" "$K/32-Kirkaldy-cozumleme/"
  cp "$ASIL"/cikti/sahte_*_karsilastirma.txt "$ASIL"/cikti/sahte_*_on_denetim.txt "$K/32-Kirkaldy-cozumleme/cikti/"
  mkdir -p "$K/32-Kirkaldy-cozumleme/cikti/sahte_temiz"
  cp "$ASIL/cikti/sahte_temiz/sonuc.txt" "$ASIL/cikti/sahte_temiz/sonuc.json" "$K/32-Kirkaldy-cozumleme/cikti/sahte_temiz/"
  for f in kod_denetimi.md kod_denetimi_yanit.md calistir_sinamasi.txt; do
    [ -f "$ASIL/cikti/$f" ] && cp "$ASIL/cikti/$f" "$K/32-Kirkaldy-cozumleme/cikti/$f" || echo "sinama yer tutucusu" > "$K/32-Kirkaldy-cozumleme/cikti/$f"
  done
  cp "$UST/28-Kirkaldy-cozumleme-plani/cikti/dondurma/LISTE.sha256" "$K/28-Kirkaldy-cozumleme-plani/cikti/dondurma/"
  echo "sinama yer tutucusu" > "$K/31-Kirkaldy-ek-plan/cikti/dondurma/LISTE.sha256"
  sed -i "s|^VERI=.*|VERI=\"$2\"|" "$K/32-Kirkaldy-cozumleme/betik/calistir.sh"
  ( cd "$K" && uv run --no-project --python 3.12 python -I -X utf8 32-Kirkaldy-cozumleme/betik/dondur.py . 32-Kirkaldy-cozumleme/cikti/dondurma > /dev/null ) || echo "dondur basarisiz"
  sha256sum "$K/32-Kirkaldy-cozumleme/cikti/dondurma/LISTE.sha256" | cut -d' ' -f1 > "$K/32-Kirkaldy-cozumleme/cikti/dis_kayit_sha.txt"
}

dene() {  # dene <aciklama> <kopya adi> <beklenen cikis kodu> <beklenen son satir parcasi> [ortam]
  local K="$GEC/$2/32-Kirkaldy-cozumleme"
  local CIKTI KOD
  CIKTI=$( cd "$K" && env ${5:-} bash betik/calistir.sh 2>&1 ); KOD=$?
  local SON; SON=$(printf '%s\n' "$CIKTI" | tail -n 1)
  local DURUM="TUTTU"
  { [ "$KOD" -eq "$3" ] && printf '%s' "$CIKTI" | grep -qF "$4"; } || { DURUM="TUTMADI"; TUTMAYAN=$((TUTMAYAN + 1)); }
  echo "$DURUM: $1 -- cikis kodu $KOD (beklenen $3); aranan: '$4'; son satir: $SON" | tee -a "$RAPOR"
}

TEMIZ="$ASIL/veri/sahte_temiz"; BOZUK="$ASIL/veri/sahte_bozuk"
kur a "$TEMIZ"
dene "gelistirme anahtari tanimliyken durur" a 1 "KIRK_GELISTIRME tanimli" "KIRK_GELISTIRME=1"
dene "temiz sahte veride on denetim gecer ve cozumleme bir kez calisir" a 0 "cozumleme cikis kodu 0"
[ -f "$GEC/a/32-Kirkaldy-cozumleme/cikti/sonuc/sonuc.json" ] && echo "TUTTU: sonuc.json yazildi" | tee -a "$RAPOR" || { echo "TUTMADI: sonuc.json yok" | tee -a "$RAPOR"; TUTMAYAN=$((TUTMAYAN + 1)); }
cmp -s "$GEC/a/32-Kirkaldy-cozumleme/cikti/sonuc/sonuc.json" "$ASIL/cikti/sahte_temiz/sonuc.json" && echo "TUTTU: calistir.sh ile yazilan sonuc.json dogrudan calistirmadakiyle bayt bayt ayni" | tee -a "$RAPOR" || { echo "TUTMADI: sonuc.json farkli" | tee -a "$RAPOR"; TUTMAYAN=$((TUTMAYAN + 1)); }
dene "ikinci calistirma durur" a 1 "ikinci kez calistirilmaz"
kur b "$BOZUK"
dene "bozuk sahte veride on denetim kalir, cozumleme calistirilmaz" b 1 "cozumleme calistirilmadi"
[ ! -e "$GEC/b/32-Kirkaldy-cozumleme/cikti/sonuc" ] && echo "TUTTU: bozuk veride sonuc klasoru olusmadi" | tee -a "$RAPOR" || { echo "TUTMADI: sonuc klasoru olustu" | tee -a "$RAPOR"; TUTMAYAN=$((TUTMAYAN + 1)); }
kur c "$TEMIZ"; echo "# degisti" >> "$GEC/c/32-Kirkaldy-cozumleme/betik/kirk_ist.py"
dene "sabit kopyadan sapmis betik durdurur" c 1 "sabit kopyayla ayni degil"
kur d "$TEMIZ"; echo "0000" > "$GEC/d/32-Kirkaldy-cozumleme/cikti/dis_kayit_sha.txt"
dene "dis kayittaki SHA-256 tutmazsa durur" d 1 "dis kayittaki SHA-256 ile ayni degil"
kur e "$TEMIZ"; echo "x" >> "$GEC/e/32-Kirkaldy-cozumleme/cikti/dondurma/04-cozumle.py"
dene "sabit kopya listeyle tutmazsa durur" e 1 "DURDU"
kur f "$GEC/yok-klasor"
dene "veri klasoru yoksa durur, cikti dosyasi olusmaz" f 1 "veri klasoru yok"
[ ! -e "$GEC/f/32-Kirkaldy-cozumleme/cikti/bicim_on_denetim.txt" ] && echo "TUTTU: veri klasoru yokken on denetim ciktisi olusmadi" | tee -a "$RAPOR" || { echo "TUTMADI: on denetim ciktisi olustu" | tee -a "$RAPOR"; TUTMAYAN=$((TUTMAYAN + 1)); }
mkdir -p "$GEC/bos-veri"; kur g "$GEC/bos-veri"
dene "veri klasorunde zip yoksa durur" g 1 "5 'Expt *.zip' bekleniyordu"
echo "" >> "$RAPOR"
[ "$TUTMAYAN" -eq 0 ] && echo "SONUC: HEPSI TUTTU" | tee -a "$RAPOR" || echo "SONUC: $TUTMAYAN MADDE TUTMADI" | tee -a "$RAPOR"
exit "$TUTMAYAN"
