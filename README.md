# Code and derived data for "When is capacity fade a sufficient proxy for resistance growth? Replicate-scatter evidence from two open aging datasets"

Analysis code, per-cell resistance and capacity tables, frozen model files with checksums, and the scripts that produce the figures and tables of the article and of its Online Resource 1. Section, table and figure numbers with the prefix S are those of Online Resource 1.

## Quick start

```
bash reproduce.sh                                                          # figures, tables, the two tests with frozen files
uv run --no-project --python 3.12 python -I -X utf8 tools/verify_checksums.py .   # frozen files against their recorded checksums
```

Both need only [uv](https://docs.astral.sh/uv/) (Python 3.12) and no raw data. `reproduce.sh` writes all figures and Tables 2–4, S3–S7, S10–S12 and S14–S18 to a new folder `reproduced/`; its comments give the figure and table numbers of the article, because some file names keep earlier numbers. The other tables are in these outputs:

| Table | Output |
|---|---|
| S1 | `04-Direnc-modeli/cikti/dondurma_hash.csv` |
| S2 | `04-Direnc-modeli/cikti/model_karsilastirma_R_1s_soc50.csv` |
| S8 | `03-Kapasite-modeli/cikti/ozet_toplam.csv`, `wltc_fark_onyukleme.csv` |
| S9 | `04-Direnc-modeli/cikti/ana_tablo_wltc_dilim.csv` |
| S13 | `WLTCsiz-bagimsiz-deneme/dondurma/LISTE.sha256` |
| S19–S21 | `32-Kirkaldy-cozumleme/cikti/sapma1/sonuc/sonuc.txt`, `sonuc_ek_kosulsuz/sonuc.txt` |
| S22 | `38-Ikinci-veri-seti-saglamlik/cikti/saglamlik.txt`, `36-Sicaklik-ici-oran/cikti/sicaklik_ici.txt` |
| S23 | `38-Ikinci-veri-seti-saglamlik/cikti/teshis_ani.txt`, `cikti/denetim/d2_hesap.txt` |

## Contents

| Folder | What it is | Article |
|---|---|---|
| `02-Plan-denetimi/` | Descriptive analysis of the training cells | Figs. 3, 4, S1–S3 |
| `03-Kapasite-modeli/` | Capacity model of the dataset authors, re-implemented and refitted | Section S5, Table S8 |
| `04-Direnc-modeli/` | Resistance model: per-cell tables (`veri/`), selection, frozen files, WLTC test, post hoc analyses | Main results, Tables 3, S1, S2, S5–S7, S9, S10 |
| `05-Veri-kalitesi/` | Extraction of the per-cell tables from the raw files, data-quality checks | Table 2, Section S1 |
| `08-Uctan-uca-sinama/` | Heat and power, end-of-life timing, WLTC operating conditions | Tables S3, S4, Figs. S5, S8 |
| `09-Sekiller-ve-tablolar/`, `53-JTAC-donusumu/` | Table scripts and tables; figure scripts and figures | see `reproduce.sh` |
| `10-Makale-metni/` | Descriptive statistics quoted in the text | Fig. 3 |
| `WLTCsiz-bagimsiz-deneme/` | Pre-specified reanalysis: task description, training data, the frozen files (`dondurma/`) | Section S7, Table S13 |
| `19-WLTCsiz-bagimsiz-deneme/` | Pre-specified reanalysis: test data and its preparation, audit before the test, deposited checksum lists, the single test and its unchanged output | Section S7, Tables S14–S17, Fig. S10 |
| `28-Kirkaldy-cozumleme-plani/`, `31-Kirkaldy-ek-plan/` | Second dataset: the two analysis plans with their reviews, frozen before the runs | Section S8 |
| `32-Kirkaldy-cozumleme/` | Second dataset: code and unchanged output of the first run; deviation file (`cikti/sapma1/dondurma/16-sapma-1.md`), corrected code, and outputs with and without the validity check (`cikti/sapma1/sonuc/`, `sonuc_ek_kosulsuz/`) | Section S8, Tables 4, S19–S21, Fig. 7 |
| `34-Tek-makale-kurgusu/` | Second-dataset numbers for the article | Tables 4, S18 |
| `36-Sicaklik-ici-oran/`, `37-Gecmis-degiskenli-taban/`, `38-Ikinci-veri-seti-saglamlik/` | Post hoc analyses; the rule files (`kural.md`) were fixed before the computation | Tables S11, S12, S22, S23 |

Table 1 is a literature table and has no script. Names, comments and reports are in Turkish: `betik` script, `cikti` output, `veri` data, `dondurma` frozen files, `kural` rule, `sinama` test, `sapma` deviation, `denetim` audit or review, `dis_kayit` deposit record, `kosul` aging condition, `hucre` cell, `ikiz` twin, `kopya` replicate, `direnc` resistance, `kapasite` capacity.

## Raw data

Not included; all records are CC BY 4.0. They are needed only to recreate the per-cell tables, for the capacity model and for rerunning the second dataset.

| Data | Place it in |
|---|---|
| KIT result data, version 2, https://doi.org/10.35097/1969 | `05-Veri-kalitesi/veri/cfg/`, `eoc/`, `pls/` |
| KIT corrected impedance archive, https://doi.org/10.35097/krk531nmj4bsshha | `05-Veri-kalitesi/veri/eis/` |
| KIT log data, version 1, https://doi.org/10.35097/1947 | `03-Kapasite-modeli/veri/ham/v1/csv/` |
| WLTP power profile (`WLTP_Class_3b_cycle_power_profile.xlsx`, part of the KIT records) | `08-Uctan-uca-sinama/veri/wltp/` |
| Kirkaldy et al., version 1, https://doi.org/10.5281/zenodo.10637534 (five `Expt *.zip` files) | `26-Kirkaldy-veri-on-denetimi/veri/kirkaldy2024/` |

The resistance model is rerun from the per-cell tables with the scripts of `04-Direnc-modeli/betik/` in this order: `secim.py`, `dondur.py`, `ek_taban.py`, `wltc_sina.py`, `ek_sinama.py`, `ikiz.py`, `ikiz_sicaklik.py`, `hakem.py`, `egitim_ek.py`, `duyarlilik.sh`, `veri_varyant.py` (the last one also needs the resistance table written by step 05 from the raw data). Run them in a copy, so that the frozen files are not overwritten. The run scripts of the second dataset refuse to run while their outputs exist. `wltc_sina.py` was extended after the first WLTC test; its output now has additional rows and columns and contains every number of the unchanged first log (`cikti/wltc_sina_ILK_SINAMA_degismez.log`).

## Frozen files

`tools/verify_checksums.py` checks the recorded checksum lists. The lists of the pre-specified reanalysis and of the second dataset were deposited in a public repository before the test and before each run. The checksums of the main resistance model were computed after its time stamps (Table S1). After freezing, only lines that set the output encoding were added to `04-Direnc-modeli/betik/ortak.py`, so its checksum differs from the one stored in the frozen model files.

Working notes, trial runs and intermediate files are not included; some reports mention them, and the tool reports the four listed notes as EXCLUDED. One sentence about an internal decision was taken out of the audit report `19-WLTCsiz-bagimsiz-deneme/cikti/sinama_oncesi_denetim.md`.

The use of AI tools is stated in Section 2 of the article.

## Licenses

Code: MIT (`LICENSE`). Derived tables, figures and other data files: CC BY 4.0 (`LICENSE-DATA.md`). Third-party material: `THIRD_PARTY_NOTICES.md`. Please cite the article and the original datasets of Luh and Blank (KIT) and of Kirkaldy et al.
