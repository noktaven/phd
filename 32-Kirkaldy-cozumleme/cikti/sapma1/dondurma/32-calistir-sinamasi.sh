#!/usr/bin/env bash
# betik/sapma1/calistir.sh'in sahte veriyle uctan uca sinamasi. Gercek veriye dokunmaz.
# 32-Kirkaldy-cozumleme klasorunden: bash betik/sapma1/calistir_sinamasi.sh <gecici klasor> <rapor.txt>
# Gecici klasorde calisma alaninin kucuk bir kopyasi kurulur; kopyadaki betik/sapma1/calistir.sh'ta yalniz VERI satiri
# sahte veriyi gosterecek bicimde degistirilir. Sabitlenecek dosyalardan sinama sirasinda henuz bulunmayanlar yer tutucudur.
set -uo pipefail
GEC="$1"; RAPOR="$2"
ASIL="$(pwd)"
: > "$RAPOR"
TUTMAYAN=0

kur() {  # kur <ad> <sahte veri klasoru>
  local K="$GEC/$1/32-Kirkaldy-cozumleme"; rm -rf "$GEC/$1"; mkdir -p "$K/cikti/sapma1" "$K/cikti/sonuc" "$K/cikti/dondurma" "$K/sapma/cikti" "$K/sapma/betik"
  cp -r "$ASIL/betik" "$K/betik"
  # dondur.py'nin istedigi dosyalar: varsa asli, yoksa yer tutucu
  ( cd "$GEC/$1" && uv run --no-project --python 3.12 python -I -X utf8 - <<'PY'
import re, os, shutil, sys
kaynak = open("32-Kirkaldy-cozumleme/betik/sapma1/dondur.py", encoding="utf-8").read()
A = "32-Kirkaldy-cozumleme/"; B = A + "betik/sapma1/"; C = A + "cikti/sapma1/"
for m in re.finditer(r'^\s*\((A|B|C) \+ "([^"]+)", "[^"]+"\),', kaynak, re.M):
    yol = {"A": A, "B": B, "C": C}[m.group(1)] + m.group(2)
    asil = os.path.join(os.environ["ASIL_UST"], yol)
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    if os.path.exists(yol):
        continue
    if os.path.isfile(asil):
        shutil.copyfile(asil, yol)
    else:
        open(yol, "w", encoding="utf-8").write("sinama yer tutucusu\n")
PY
  )
  sed -i "s|^VERI=.*|VERI=\"$2\"|" "$K/betik/sapma1/calistir.sh"
  ( cd "$GEC/$1" && uv run --no-project --python 3.12 python -I -X utf8 32-Kirkaldy-cozumleme/betik/sapma1/dondur.py . 32-Kirkaldy-cozumleme/cikti/sapma1/dondurma > /dev/null ) || echo "dondur basarisiz"
  sha256sum "$K/cikti/sapma1/dondurma/LISTE.sha256" | cut -d' ' -f1 > "$K/cikti/sapma1/dis_kayit_sha.txt"
}

dene() {  # dene <aciklama> <kopya adi> <beklenen cikis kodu> <aranan parca> [ortam]
  local K="$GEC/$2/32-Kirkaldy-cozumleme"
  local CIKTI KOD
  CIKTI=$( cd "$K" && env ${5:-} bash betik/sapma1/calistir.sh 2>&1 ); KOD=$?
  local SON; SON=$(printf '%s\n' "$CIKTI" | tail -n 1)
  local DURUM="TUTTU"
  { [ "$KOD" -eq "$3" ] && printf '%s' "$CIKTI" | grep -qF "$4"; } || { DURUM="TUTMADI"; TUTMAYAN=$((TUTMAYAN + 1)); }
  echo "$DURUM: $1 -- cikis kodu $KOD (beklenen $3); aranan: '$4'; son satir: $SON" | tee -a "$RAPOR"
}

say() { if eval "$2"; then echo "TUTTU: $1" | tee -a "$RAPOR"; else echo "TUTMADI: $1" | tee -a "$RAPOR"; TUTMAYAN=$((TUTMAYAN + 1)); fi; }

export ASIL_UST="$(cd .. && pwd)"
TEMIZ="$ASIL/veri/sapma1_sahte_temiz"; BOZUK="$ASIL/veri/sapma1_sahte_bozuk"
kur a "$TEMIZ"
dene "gelistirme anahtari tanimliyken durur" a 1 "KIRK_GELISTIRME tanimli" "KIRK_GELISTIRME=1"
dene "gecis kayitli temiz sahte veride on denetim gecer ve cozumleme bir kez calisir" a 0 "cozumleme cikis kodu 0"
say "sonuc.json cikti/sapma1/sonuc altina yazildi" "[ -f '$GEC/a/32-Kirkaldy-cozumleme/cikti/sapma1/sonuc/sonuc.json' ]"
say "calistir.sh ile yazilan sonuc.json dogrudan calistirmadakiyle bayt bayt ayni" "cmp -s '$GEC/a/32-Kirkaldy-cozumleme/cikti/sapma1/sonuc/sonuc.json' '$ASIL/cikti/sapma1/sahte_temiz/sonuc.json'"
say "ilk calistirmanin klasorune (cikti/sonuc) dosya yazilmadi" "[ -z \"\$(find '$GEC/a/32-Kirkaldy-cozumleme/cikti/sonuc' -newer '$GEC/a/32-Kirkaldy-cozumleme/cikti/sapma1/dis_kayit_sha.txt' -type f)\" ]"
say "ek kosulsuz karsilastirma ciktisi da yazildi ve etiketi tasiyor" "grep -q 'EK KOSULSUZ' '$GEC/a/32-Kirkaldy-cozumleme/cikti/sapma1/sonuc_ek_kosulsuz/sonuc.txt'"
say "ek kosullu ciktinin etiketi ek kosulu aniyor" "grep -q 'ek kosul: gerilim dusmuyorsa' '$GEC/a/32-Kirkaldy-cozumleme/cikti/sapma1/sonuc/sonuc.txt'"
dene "KIRK_EK_KOSULSUZ disaridan tanimliyken durur" a 1 "KIRK_EK_KOSULSUZ disaridan tanimli" "KIRK_EK_KOSULSUZ=1"
dene "ikinci calistirma durur" a 1 "ikinci kez calistirilmaz"
kur b "$BOZUK"
dene "bozuk sahte veride on denetim kalir, cozumleme calistirilmaz" b 1 "cozumleme calistirilmadi"
say "bozuk veride sonuc klasoru olusmadi" "[ ! -e '$GEC/b/32-Kirkaldy-cozumleme/cikti/sapma1/sonuc' ]"
kur c "$TEMIZ"; echo "# degisti" >> "$GEC/c/32-Kirkaldy-cozumleme/betik/sapma1/kirk_veri.py"
dene "sabit kopyadan sapmis betik durdurur" c 1 "sabit kopyayla ayni degil"
kur d "$TEMIZ"; echo "0000" > "$GEC/d/32-Kirkaldy-cozumleme/cikti/sapma1/dis_kayit_sha.txt"
dene "dis kayittaki SHA-256 tutmazsa durur" d 1 "dis kayittaki SHA-256 ile ayni degil"
kur e "$GEC/yok-klasor"
dene "veri klasoru yoksa durur" e 1 "veri klasoru yok"
say "veri klasoru yokken on denetim ciktisi olusmadi" "[ ! -e '$GEC/e/32-Kirkaldy-cozumleme/cikti/sapma1/bicim_on_denetim.txt' ]"
echo "" >> "$RAPOR"
[ "$TUTMAYAN" -eq 0 ] && echo "SONUC: HEPSI TUTTU" | tee -a "$RAPOR" || echo "SONUC: $TUTMAYAN MADDE TUTMADI" | tee -a "$RAPOR"
exit "$TUTMAYAN"
