#!/bin/sh
# Direnç modeli çalışması duyarlılık: model biçimi dondurulmuş (B2_lin, fED); her varyantta parametreler YALNIZ eğitimde yeniden uydurulur, sonra WLTC.
# Kullanım: sh duyarlilik.sh <direnç modeli çalışması klasörü>
G="$1"
cd "$G" || exit 1
R="uv run --no-project --python 3.12 --with pandas --with numpy --with scipy python -E -P -W ignore"
V="veri/kit_cu_R.csv veri/kit_kosul.csv"
calistir() { # rd soc r0 takvimsiz
  rd=$1; soc=$2; r0=$3; tk=$4
  et="${rd}_soc${soc}_${r0}"; [ "$tk" = "1" ] && et="${et}_takvimsiz"
  $R betik/dondur.py $V cikti $rd $soc $r0 $tk $et > cikti/dondur_$et.log 2>&1
  $R betik/ek_taban.py $V cikti $rd $soc $r0 $et > cikti/ek_taban_$et.log 2>&1
  $R betik/wltc_sina.py $V cikti cikti/dondurulmus_$et.json cikti/ek_taban_$et.json > cikti/wltc_sina_$et.log 2>&1
  echo "bitti $et"
}
# ana varyant (R_1s, %50, ilk) burada YENİDEN DONDURULMAZ; yalnız sınama yeniden raporlanır
$R betik/wltc_sina.py $V cikti cikti/dondurulmus_R_1s_soc50_ilk.json cikti/ek_taban_R_1s_soc50_ilk.json > cikti/wltc_sina_R_1s_soc50_ilk.log 2>&1 &
calistir Rd_1s 50 ilk 0 &
calistir R_10s 50 ilk 0 &
calistir Z_ref 50 ilk 0 &
calistir R_1s 30 ilk 0 &
calistir R_1s 70 ilk 0 &
calistir R_1s 50 saglam 0 &
calistir R_1s 50 ilk 1 &
wait
date "+%H:%M:%S"
