"""Renders every seat of every place on the graphics card, then makes the web files. Stop and rerun it freely: finished
pictures are kept.   python farm.py WORKDIR [--samples 96] [--places great_hall,...]"""
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('work')
ap.add_argument('--samples', default='96')
ap.add_argument('--places', default='storm_window,castle_library,great_hall,dark_manor,witch_cottage,ski_chalet,redwoods,cotswolds,enchanted')
OUTSIDE = ('redwoods', 'cotswolds', 'enchanted')
a = ap.parse_args()
os.makedirs(a.work, exist_ok=True)
env = {**os.environ, 'PLACE_TMP': a.work}
failed = []
for place in a.places.split(','):
    t = time.time()
    out, web = f'{a.work}/out/{place}', f'{a.work}/web/{place}'
    base = [sys.executable, f'{HERE}/render.py', place, out, '--gpu', '--seats', 'all']
    with open(f'{a.work}/{place}.log', 'a') as log:
        ok = True
        if place in OUTSIDE:
            samples = str(max(64, int(a.samples)))
            for light in ('sky', 'sun'):
                ok &= subprocess.run([sys.executable, f'{HERE}/outside.py', place, out, '--gpu', '--light', light, '--samples', samples], env=env, stdout=log, stderr=subprocess.STDOUT).returncode == 0
            ok &= subprocess.run([sys.executable, f'{HERE}/outside.py', place, out, '--pack', web], env=env, stdout=log, stderr=subprocess.STDOUT).returncode == 0
        # Each kind of picture in its own process, so a crash costs one of them.
        for layers, width, samples in () if place in OUTSIDE else (('warm', '6144', a.samples), ('sky,sun', '4096', a.samples), ('mask', '6144', '16')):
            ok &= subprocess.run([*base, '--layers', layers, '--width', width, '--samples', samples], env=env, stdout=log, stderr=subprocess.STDOUT).returncode == 0
        if place not in OUTSIDE:
            ok &= subprocess.run([sys.executable, f'{HERE}/encode.py', place, out, web], env=env, stdout=log, stderr=subprocess.STDOUT).returncode == 0
    if not ok:
        failed.append(place)
    print(place, 'done' if ok else 'FAILED, see its log', round((time.time() - t) / 60, 1), 'minutes', flush=True)
sys.exit(bool(failed))
