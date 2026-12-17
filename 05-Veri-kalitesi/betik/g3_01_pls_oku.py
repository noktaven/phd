"""Veri kalitesi denetimi - adim 1: ham darbe (PLSV2) dosyalarini oku, her olcumu (61 noktali dizi) tek satira cevir.

Kullanim: python g3_01_pls_oku.py <pls_klasoru> <cikti_klasoru>
Cikti: pls_genis.csv.gz  (hucre, olcum bilgileri, v00..v60, i00..i60), pls_okuma_log.txt

Bu betik onceki cikarimin kodundan bagimsiz yazildi. Olcum ayirma: dosyadaki satir sirasi;
seq_nr bir onceki satirdan kucuk ya da esitse ya da (uptime_ticks, soc_nom, is_rt, cyc_charged)
degisirse yeni olcum baslar.
"""
import sys, os, glob, re
import numpy as np
import pandas as pd

pls_dir, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
files = sorted(glob.glob(os.path.join(pls_dir, "cell_plsv2_P*.csv")))
rows = []
log = []
pat = re.compile(r"cell_plsv2_P(\d{3})_(\d)_S(\d{2})_C(\d{2})\.csv")
for f in files:
    m = pat.search(os.path.basename(f))
    pid, pnr, slave, chan = (int(x) for x in m.groups())
    hucre = f"P{pid:03d}-{pnr}"
    d = pd.read_csv(f, sep=";")
    key = d[["uptime_ticks", "soc_nom", "is_rt", "cyc_charged"]].astype(np.int64).values
    seq = d["seq_nr"].values.astype(int)
    new = np.ones(len(d), bool)
    new[1:] = (seq[1:] <= seq[:-1]) | np.any(key[1:] != key[:-1], axis=1)
    gid = np.cumsum(new) - 1
    d["gid"] = gid
    n_bad = 0
    for g, s in d.groupby("gid", sort=False):
        r = dict(hucre=hucre, parameter_id=pid, parameter_nr=pnr, slave=slave, kanal=chan,
                 ts0=float(s["timestamp_s"].iloc[0]),
                 ts_son=float(s["timestamp_s"].iloc[-1]),
                 ts_origin_max=int(s["timestamp_origin"].max()),
                 uptime=int(s["uptime_ticks"].iloc[0]),
                 cyc_charged=int(s["cyc_charged"].iloc[0]), is_rt=int(s["is_rt"].iloc[0]),
                 soc_nom=int(s["soc_nom"].iloc[0]), age_type=int(s["age_type"].iloc[0]),
                 t_avg=float(s["t_avg_degC"].iloc[0]),
                 r_ref_10ms=float(s["r_ref_10ms_mOhm"].iloc[0]),
                 r_ref_1s=float(s["r_ref_1s_mOhm"].iloc[0]),
                 n_nokta=len(s), seq_min=int(s["seq_nr"].min()), seq_max=int(s["seq_nr"].max()),
                 seq_tekrar=int(s["seq_nr"].duplicated().sum()))
        sq = s["seq_nr"].values.astype(int)
        v = np.full(61, np.nan); i = np.full(61, np.nan); t = np.full(61, np.nan)
        ok = (sq >= 0) & (sq <= 60)
        v[sq[ok]] = s["v_raw_V"].values[ok]
        i[sq[ok]] = s["i_raw_A"].values[ok]
        t[sq[ok]] = s["timestamp_s"].values[ok] - r["ts0"]
        for k in range(61):
            r[f"v{k:02d}"] = v[k]; r[f"i{k:02d}"] = i[k]; r[f"t{k:02d}"] = t[k]
        if len(s) != 61:
            n_bad += 1
        rows.append(r)
    log.append(f"{os.path.basename(f)}: satir={len(d)} olcum={gid.max()+1} eksik/fazla_noktali={n_bad}")
df = pd.DataFrame(rows)
df.to_csv(os.path.join(out_dir, "pls_genis.csv.gz"), index=False, compression="gzip")
with open(os.path.join(out_dir, "pls_okuma_log.txt"), "w", encoding="utf-8") as fh:
    fh.write(f"dosya={len(files)} olcum={len(df)}\n")
    fh.write(f"n_nokta dagilimi: {df['n_nokta'].value_counts().to_dict()}\n")
    fh.write(f"seq_tekrar>0: {(df['seq_tekrar']>0).sum()}\n")
    fh.write(f"(is_rt,cyc_charged) sayilari: {df.groupby(['is_rt','cyc_charged']).size().to_dict()}\n")
    fh.write(f"timestamp_origin max dagilimi: {df['ts_origin_max'].value_counts().to_dict()}\n")
    # gorece zaman damgalari sabit mi (nominal mi)?
    tcols = [f"t{k:02d}" for k in range(61)]
    tt = df[tcols].round(3)
    nominal = tt.mode().iloc[0]
    fark = (tt - nominal).abs().max(axis=1)
    fh.write(f"gorece zaman damgasi nominalden sapma >0.0005 s olan olcum: {(fark>0.0005).sum()} / {len(df)}\n")
    fh.write("nominal gorece zamanlar: " + ",".join(f"{x:g}" for x in nominal.values) + "\n")
    fh.write("\n".join(log) + "\n")
print(len(df))
