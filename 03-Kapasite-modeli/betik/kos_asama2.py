"""2. aşama: 1. aşamanın eğitim hatasına göre en iyi K nötr koşusunu, bulduğu noktadan yeniden başlatır
(Nelder-Mead + Powell yeniden başlatma). Seçim yalnız eğitim hatasıyla.
Kullanım: python kos_asama2.py <tum_npy> <uydurma_klasoru> <egitim: 64|76> <K> <maxfev> <paralel>
Çıktı: <egitim>_a2_<kaynak>.json
"""
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

npz, d, eg, K, maxfev, par = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6])
here = os.path.dirname(os.path.abspath(__file__))
env = dict(os.environ, NUMBA_NUM_THREADS="1")
runs = []
for f in glob.glob(os.path.join(d, f"{eg}_r*.json")):
    j = json.load(open(f, encoding="utf8"))
    runs.append((j["rmse_egitim_tum"], f))
runs.sort()
sec = runs[:K]
print("2. aşamaya seçilen:", [(os.path.basename(f), round(100 * e, 4)) for e, f in sec], flush=True)


def run(item):
    e, f = item
    src = os.path.basename(f)[len(eg) + 1:-5]
    o = os.path.join(d, f"{eg}_a2_{src}.json")
    if os.path.exists(o):
        return src, "var"
    lg = open(os.path.join(d, f"{eg}_a2_{src}.log"), "w", encoding="utf8")
    r = subprocess.run([sys.executable, "-E", os.path.join(here, "uydur.py"), npz, o, eg, "json=" + f, maxfev],
                       stdout=lg, stderr=subprocess.STDOUT, env=env)
    return src, r.returncode


with ThreadPoolExecutor(par) as ex:
    for s, rc in ex.map(run, sec):
        print(eg, "a2", s, rc, flush=True)
