#!/usr/bin/env bash
# Regenerates every figure and table that needs no raw data, and reruns the model test and the reanalysis test.
# Run from the archive root: bash reproduce.sh [output folder]     (default: reproduced; nothing in the archive is overwritten)
# Needs uv (https://docs.astral.sh/uv/). The frozen reanalysis script accepts only its pinned package versions.
set -euo pipefail
O="${1:-reproduced}"
[ -e "$O" ] && { echo "STOP: $O exists"; exit 1; }
F="$O/figures"; T="$O/tables"; M="$O/checks"; mkdir -p "$F" "$T" "$M/model_test" "$M/s11" "$M/s12"
UV="uv run --no-project --python 3.12"
PY() { $UV --with pandas --with numpy --with scipy --with matplotlib python -I -B -X utf8 "$@"; }
G2=04-Direnc-modeli; C2=$G2/cikti; CU=$G2/veri/kit_cu_R.csv; KO=$G2/veri/kit_kosul.csv
D1=02-Plan-denetimi/cikti; G3=05-Veri-kalitesi/cikti; G6=08-Uctan-uca-sinama/cikti
S19=19-WLTCsiz-bagimsiz-deneme/cikti/sinama; S32=32-Kirkaldy-cozumleme/cikti/sapma1/sonuc
B=53-JTAC-donusumu/betik/sekil; K=09-Sekiller-ve-tablolar/betik

echo "== figures"
PY $B/sekil1.py $KO $CU $G3/g3_hucre_sayilari_kosul.csv "$F"                                              # Fig. 1
PY $B/sekil2.py $C2/sekil_gozlem_noktalari.csv $C2/sekil_model_egrileri.csv "$F"                          # Fig. 2
PY $B/sekil3.py $D1/egitim_R0_sigma.csv 10-Makale-metni/cikti/g8_betimsel.log "$F"                        # Fig. 3
PY $B/sekil4.py $D1/direnc_eol_hucre.csv "$F"                                                             # Fig. 4
PY $B/sekil5_v9.py $C2/hakem_kosul_agirlikli.csv $C2/hakem_kosul_agirlikli_fark.csv $C2/hakem_esdegerlik.csv $C2/ikiz_dilim.csv "$F"  # Figs. 5, S9
PY $B/sekil7.py $C2/sekil_gozlem_noktalari.csv $C2/sekil_model_egrileri.csv $C2/hakem_kosul_tablosu.csv "$F"                          # Fig. 6
PY $B/sekil_ikinci.py $S32 $B "$F"                                                                        # Fig. 7
PY $B/ek_sekiller.py $CU $C2/sekil_gozlem_noktalari.csv $D1/egitim_R0_sigma.csv "$F"                      # Figs. S1-S3
PY $B/ek_yanlilik.py $C2/wltc_kosul_yanlilik_dilim.csv $KO "$F"                                           # Fig. S4
PY $B/ek_g6.py $G6/zaman_olcegi.csv $G6/guc_isi.csv $G6/guc_isi_mutlak_ornek.csv $G6/wltc_kosul_eoc.csv "$F"                          # Fig. S5
PY $B/ek_wltc_tum.py $C2/ana_tablo_wltc_dilim.csv $C2/wltc_ortak_bootstrap.csv $C2/wltc_kosul_fark_terim.csv "$F"                     # Fig. S6
PY $B/sekil5.py $C2/dondurulmus_R_1s_soc50_ilk.json $C2/boot_parametre_ANA_B2.csv $KO $C2/model_karsilastirma_R_1s_soc50.csv $D1/egitim_loco_dilim.csv $C2/ana_carpanlar.csv "$F"  # Fig. S7
PY $B/sekil8.py $G6/reol_hucre.csv $G6/reol_uclu.csv "$F"                                                 # Fig. S8
PY $B/sekil_A8.py $S19/s2_karsilastirma.csv $S19/s2_dilim_farklar.csv $B "$F"                             # Fig. S10

echo "== tables"
PY $K/tablo2.py $KO $CU $G3/g3_hucre_sayilari_tur.csv "$T"                                                # Table 2
PY $K/tablo4.py $C2/ana_tablo_wltc_dilim.csv $C2/hakem_sifir_kestirici.csv $C2/hakem_kosul_agirlikli.csv $C2/ikiz_dilim.csv $C2/wltc_ortak_bootstrap.csv $C2/wltc_isaret_testi.csv $C2/wltc_kosul_yanlilik_dilim.csv "$T"  # Table 3
PY $K/ek_g6.py $G6/zaman_olcegi.csv $G6/guc_isi.csv $G6/guc_isi_mutlak_ornek.csv $G6/wltc_kosul_eoc.csv "$T"                          # Tables S3, S4
PY $K/ek_hakem.py $C2/hakem_esdegerlik.csv $C2/hakem_egitim_ikiz.csv $C2/hakem_ikiz_duyarlilik.csv "$T"   # Tables S5-S7
PY $K/tablo3.py $C2/dondurulmus_R_1s_soc50_ilk.json $C2/boot_parametre_ANA_B2.csv $C2/boot_parametre_D2f_iki_yol.csv $C2/boot_parametre_B3_uc.csv $C2/model_karsilastirma_R_1s_soc50.csv "$T"  # Table S10
PY 36-Sicaklik-ici-oran/betik/sicaklik_ici.py $CU $KO $S32/nokta_tablosu.csv $S32/test_tablosu.csv "$M/s11" > /dev/null              # Table S11
PY 37-Gecmis-degiskenli-taban/betik/gecmis_taban.py $G2/betik $CU $KO $C2/egitim_ek_cv.csv "$M/s12" > /dev/null                       # Table S12
$UV python -I -B -X utf8 34-Tek-makale-kurgusu/betik/sayilar.py $S32 > "$M/second_dataset_numbers.txt"                                # Tables 4, S18

echo "== tests with the frozen files"
PY $G2/betik/wltc_sina.py $CU $KO "$M/model_test" $C2/dondurulmus_R_1s_soc50_ilk.json > "$M/model_test.log"                           # frozen resistance model
A="$(pwd)"; case "$O" in /*|?:*) R="$O" ;; *) R="$A/$O" ;; esac
( cd WLTCsiz-bagimsiz-deneme && $UV --with pandas==2.2.3 --with numpy==2.1.3 --with scipy==1.14.1 python -I -X utf8 dondurma/sina.py dondurma veri \
  "$A/19-WLTCsiz-bagimsiz-deneme/veri/sinama_olcum.csv" "$R/checks/reanalysis" ) > "$M/reanalysis.log" 2>&1                            # Tables S14-S17
echo "done: $O"
