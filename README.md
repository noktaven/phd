# Code and derived data for "When is capacity fade a sufficient proxy for resistance growth? Replicate-scatter evidence from two open aging datasets"

Analysis code, per-cell resistance and capacity tables, frozen model files with checksums, and the scripts that produce the figures and tables of the article and of its Online Resource 1. Section, table and figure numbers with the prefix S are those of Online Resource 1.

## Quick start

```
bash reproduce.sh                                                          # figures, tables, the two tests with frozen files
uv run --no-project --python 3.12 python -I -X utf8 tools/verify_checksums.py .   # frozen files against their recorded checksums
```

Both need only [uv](https://docs.astral.sh/uv/) (Python 3.12) and no raw data. `reproduce.sh` writes to a new folder `reproduced/` and shows, line by line, which script and inputs belong to which figure or table.

## Contents

| Folder | What it is | Article |
|---|---|---|
| `02-Plan-denetimi/` | Descriptive analysis of the training cells | Figs. 3, 4, S1–S3 |
| `03-Kapasite-modeli/` | Capacity model of the dataset authors, re-implemented and refitted | Section S5, Table S8 |
| `04-Direnc-modeli/` | Resistance model: per-cell tables (`veri/`), selection, frozen files, WLTC test, post hoc analyses | Main results, Tables 3, S1, S2, S5–S7, S9, S10 |
| `05-Veri-kalitesi/` | Extraction of the per-cell tables from the raw files, data-quality checks | Table 2, Section S1 |
| `08-Uctan-uca-sinama/` | Heat and power, end-of-life timing, WLTC operating conditions | Tables S3, S4, Figs. S5, S8 |
| `09-Sekiller-ve-tablolar/`, `53-JTAC-donusumu/` | Table scripts and tables; figure scripts and figures | all |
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
| Kirkaldy et al., version 1, https://doi.org/10.5281/zenodo.10637534 (five `Expt *.zip` files) | `26-Kirkaldy-veri-on-denetimi/veri/kirkaldy2024/` |

The resistance model is rerun from the per-cell tables with the scripts of `04-Direnc-modeli/betik/` in this order: `secim.py`, `dondur.py`, `ek_taban.py`, `wltc_sina.py`, `ek_sinama.py`, `ikiz.py`, `ikiz_sicaklik.py`, `hakem.py`, `egitim_ek.py`, `duyarlilik.sh`, `veri_varyant.py`. Run them in a copy, so that the frozen files are not overwritten. The run scripts of the second dataset refuse to run while their outputs exist. `wltc_sina.py` was extended after the first WLTC test; its output now has additional rows and columns and contains every number of the unchanged first log (`cikti/wltc_sina_ILK_SINAMA_degismez.log`).

## Frozen files

The checksum lists (`LISTE.sha256` and others) were written when the files were frozen and were deposited in a public repository before each test or run. `tools/verify_checksums.py` checks every list and the SHA-256 of the lists themselves. The files are unchanged copies, with one exception: in the audit report `19-WLTCsiz-bagimsiz-deneme/cikti/sinama_oncesi_denetim.md`, which is in no checksum list, one sentence that recorded an internal decision of the authors was removed; the deviation it refers to is still described there in full.

This repository is limited to what is needed to check and reproduce the article. Internal working notes of the authors, step reports, trial runs, synthetic test data, the transcript of the reanalysis session and intermediate files are not included, so some reports mention files that are not here. Four entries of the lists point to such notes (`Kararlar.md`, `12-kararlar.md`, `04-kararlar.md`, `yonetici-istemleri.md`); the tool reports them as EXCLUDED.

## Use of AI

As stated in the article, large language models (Claude, Anthropic; Codex, OpenAI) were used under the authors' direction in developing the analysis plans and code, in literature, data-quality and consistency checks, and in drafting and editing parts of the text. The authors reviewed and tested the code and take full responsibility for the content.

## Licenses

Code: MIT (`LICENSE`). Derived tables, figures and other data files: CC BY 4.0 (`LICENSE-DATA.md`). Third-party material: `THIRD_PARTY_NOTICES.md`. Please cite the article and the original datasets of Luh and Blank (KIT) and of Kirkaldy et al.
