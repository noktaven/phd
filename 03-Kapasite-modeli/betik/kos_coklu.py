"""Birden çok başlangıçla uydur.py'yi paralel çalıştırır.
Kullanım: python kos_coklu.py <tum.npz> <cikti_klasoru> <egitim> <maxfev> <paralel> <baslangic1> [<baslangic2> ...]
Her koşu: <cikti_klasoru>/<egitim>_<baslangic>.json
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

npz, outd, egitim, maxfev, par = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
starts = sys.argv[6:]
os.makedirs(outd, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
env = dict(os.environ, NUMBA_NUM_THREADS="1")


def run(b):
    tag = egitim.replace(":", "")
    bt = "sicak" if b.startswith("json=") else b
    o = os.path.join(outd, f"{tag}_{bt}.json")
    if os.path.exists(o):
        return b, "var"
    lg = open(os.path.join(outd, f"{tag}_{bt}.log"), "w", encoding="utf8")
    p = subprocess.run([sys.executable, "-E", os.path.join(here, "uydur.py"), npz, o, egitim, b, maxfev],
                       stdout=lg, stderr=subprocess.STDOUT, env=env)
    return b, p.returncode


with ThreadPoolExecutor(par) as ex:
    for b, rc in ex.map(run, starts):
        print(egitim, b, rc, flush=True)
