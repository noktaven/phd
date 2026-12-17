"""Hücre npz'lerini tek dosyada birleştirir. Kullanım: python birlestir.py <hucre_npz_klasoru> <cikti.npz>"""
import os
import sys

import numpy as np

d, out = sys.argv[1], sys.argv[2]
files = sorted(f for f in os.listdir(d) if f.endswith(".npz"))
SEG = ["seg_end_chunk", "seg_cap", "seg_t", "seg_efc"]
A = ["a_iv", "a_it", "a_dt", "a_idt"]
B = ["b_iv", "b_it", "b_ic", "b_dt"]
acc = {k: [] for k in SEG + A + B + ["seg_a0", "seg_a1", "seg_b0", "seg_b1"]}
cell_pid, cell_pnr, cell_seg0, cell_seg1, cell_a_off, cell_b_off, cell_res, cell_n = [], [], [], [], [0], [0], [], []
gs = 0
for f in files:
    z = np.load(os.path.join(d, f))
    ns = z["seg_end_chunk"].shape[0]
    cell_pid.append(int(z["pid"]))
    cell_pnr.append(int(z["pnr"]))
    cell_res.append(int(z["res"]))
    cell_n.append(int(z["n"]))
    cell_seg0.append(gs)
    cell_seg1.append(gs + ns)
    gs += ns
    ao, bo = cell_a_off[-1], cell_b_off[-1]
    for k in SEG + A + B:
        acc[k].append(z[k])
    acc["seg_a0"].append(z["seg_a0"] + ao)
    acc["seg_a1"].append(z["seg_a1"] + ao)
    acc["seg_b0"].append(z["seg_b0"] + bo)
    acc["seg_b1"].append(z["seg_b1"] + bo)
    cell_a_off.append(ao + z["a_dt"].shape[0])
    cell_b_off.append(bo + z["b_dt"].shape[0])
res = {k: np.concatenate(v) for k, v in acc.items()}
res.update(cell_pid=np.array(cell_pid), cell_pnr=np.array(cell_pnr), cell_seg0=np.array(cell_seg0, dtype=np.int64),
           cell_seg1=np.array(cell_seg1, dtype=np.int64), cell_a_off=np.array(cell_a_off, dtype=np.int64),
           cell_b_off=np.array(cell_b_off, dtype=np.int64), cell_res=np.array(cell_res), cell_n=np.array(cell_n))
for k in ["seg_a0", "seg_a1", "seg_b0", "seg_b1"]:
    res[k] = res[k].astype(np.int64)
np.savez(out, **res)
print(len(files), "hücre;", gs, "alt parça;", cell_a_off[-1], "A satırı;", cell_b_off[-1], "B satırı")
