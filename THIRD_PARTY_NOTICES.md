# Third-party notices

## Battery aging model code of the dataset authors (MIT License)

The capacity model of Section S5 of the article (folder `03-Kapasite-modeli/`) is based on the open code published
by the authors of the KIT dataset:

- bat-age-model, https://github.com/energystatusdata/bat-age-model
- bat-age-model-optimization, https://github.com/energystatusdata/bat-age-model-optimization
  (model `model_f056` in `optimize_models_manual.py`)
- bat-age-data-scripts (data preparation, `generate_log_age.py`), same copyright holder

These repositories are not included here. `03-Kapasite-modeli/betik/ref_f056.py` is a direct port of the original
kernel `model_f056_get_delta_age` (`optimize_models_manual.py`) to pandas and is used to check the fast version;
`f056_hizli.py` re-implements the same steps for speed (numba), with the same equations and parameter values;
`hazirla.py` follows the resampling of `generate_log_age.py`. These scripts are therefore derived from that code,
which is distributed under the following license:

```
MIT License

Copyright (c) 2024 Energy Status Data

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Datasets

The derived tables are based on the KIT battery aging dataset of Luh and Blank and on the dataset of Kirkaldy et
al.; both are distributed under CC BY 4.0. See `LICENSE-DATA.md` and `README.md` ("Data") for the records.

## Quotations

The reading notes and the quotation check of the second-dataset plan
(`28-Kirkaldy-cozumleme-plani/cikti/dondurma/04-okuma-notlari.md` and `06-alinti-denetimi.txt`) contain short
quotations from published articles, cited with their sources. They are part of the frozen plan and are kept
unchanged so that its deposited checksum list can be verified.
