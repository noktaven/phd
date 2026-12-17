"""Bir-koşul-dışarıda (eğitim içi): her koşul p için 63 koşulla sıcak başlangıçlı yeniden uydurma.
Kullanım: python kos_loo.py <tum_npy> <cikti_klasoru> <baslangic_json> <maxfev> <paralel> <pid1> [<pid2> ...]
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

npz, outd, bj, maxfev, par = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
pids = sys.argv[6:]
os.makedirs(outd, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
env = dict(os.environ, NUMBA_NUM_THREADS="1")


def run(p):
    o = os.path.join(outd, f"loo{p}.json")
    if os.path.exists(o):
        return p, "var"
    lg = open(os.path.join(outd, f"loo{p}.log"), "w", encoding="utf8")
    r = subprocess.run([sys.executable, "-E", os.path.join(here, "uydur.py"), npz, o, f"loo:{p}", "json=" + bj, maxfev],
                       stdout=lg, stderr=subprocess.STDOUT, env=env)
    return p, r.returncode


with ThreadPoolExecutor(par) as ex:
    for p, rc in ex.map(run, pids):
        print("loo", p, rc, flush=True)
