"""An original piece for the sunny mood, in the manner of an English drawing room around 1810, played on sampled piano.

    npm pack @audio-samples/piano-velocity8   (Salamander Grand Piano by Alexander Holm, CC BY 3.0), unpack, then
    python piano.py PACKAGE/audio ../../public/sounds/piano.ogg
"""
import os
import random
import subprocess
import sys

import numpy as np

src, out = sys.argv[1:3]
SR = 44100
rnd = random.Random(5)
NAMES = {'C': 0, 'C#': 1, 'D': 2, 'Eb': 3, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'Bb': 10, 'B': 11}


def midi(n):
    return 12 * (int(n[-1]) + 1) + NAMES[n[:-1]]


samples = {}
for f in os.listdir(src):
    if f.endswith('v8.ogg'):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{src}/{f}', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, 'f4').reshape(-1, 2)
        first = np.argmax(np.abs(a).max(1) > .003)
        samples[midi(f[:-6])] = a[max(0, first - 60):]

# Left hand: one harmony per half bar where two are given. Each is six rising and falling eighths.
LH = {
    'G': 'G2 D3 B3 D4 B3 D3', 'D/F#': 'F#2 D3 A3 D4 A3 D3', 'Em': 'E2 B2 G3 B3 G3 B2', 'C': 'C3 G3 E4 G3 C4 G3', 'G/B': 'B2 G3 D4 G3 B3 G3',
    'Am': 'A2 E3 C4 E4 C4 E3', 'Am7': 'A2 E3 G3 C4 G3 E3', 'D7': 'D3 A3 C4 F#4 C4 A3', 'Dsus': 'D3 A3 D4 G4 D4 A3', 'Bm': 'B2 F#3 D4 F#3 B3 F#3',
    'E7/G#': 'G#2 E3 B3 D4 B3 E3', 'Cm': 'C3 G3 Eb4 G3 C4 G3', 'D7/C': 'C3 A3 D4 F#4 D4 A3',
}
A1 = [('G', 'D5:3 B4 D5 G5'), ('D/F#', 'F#5:3 E5 D5:2'), ('Em', 'E5:2 G5 B5:3'), ('C', 'A5:2 G5 E5:3'),
      ('G/B', 'D5:3 G5 A5 B5'), ('Am7', 'C6:2 B5 A5:3'), ('D7', 'F#5:2 E5 F#5 A5:2'), ('G', 'G5:6')]
A2 = A1[:3] + [('Bm', 'F#5:3 D5:3'), ('C', 'E5 G5 C6 B5:2 G5'), ('G/B', 'D6:3 B5:2 G5'), ('Am7 D7', 'A5:2 C6 B5 A5 F#5'), ('G', 'G5:6')]
B = [('Em', 'B5:2 G5 E5:3'), ('Bm', 'F#5:2 D5 B4:3'), ('C', 'E5 F#5 G5 C6:3'), ('G/B', 'B5:4 A5 G5'),
     ('Am', 'A5:2 C6 E6:3'), ('E7/G#', 'D6:2 B5 G#5:3'), ('Am7', 'A5:2 B5 C6:2 A5'), ('Dsus D7', 'G5:3 F#5:3')]
A3 = [('G', 'D5:2 E5 D5 B4 G5'), ('D/F#', 'F#5:2 G5 F#5 E5 D5'), ('Em', 'E5 F#5 G5 B5:3'), ('C', 'A5:2 B5 A5 G5 E5')] + A2[4:]
CODA = [('C', 'E5:2 G5 E5:3'), ('Cm', 'Eb5:2 G5 Eb5:3'), ('G/B', 'D5:3 G5:3'), ('Am7 D7', 'A5:2 C6 B5 A5 F#5'), ('C', 'E5:2 G5 C6:3'), ('Cm', 'Eb5:2 G5 C6:3'), ('G', 'B5:6'), ('G', 'G5:6')]
FORM = [(A1, 0), (A2, 0), (B, 0), (A3, 1), (A1, 2), (A2, 1), (B, 1), (A3, 2), (CODA, 1)]

EIGHTH = .40
notes = []  # start, length, midi, loudness
t = .6
bars = sum(len(s) for s, _ in FORM)
k = 0
for section, dress in FORM:
    for i, (harmony, tune) in enumerate(section):
        k += 1
        slow = 1 + (.10 if i % 8 == 7 else .04 if i % 4 == 3 else 0) + (.10 * (k - bars + 3) if k > bars - 3 else 0)
        e = EIGHTH * slow * (1 + .02 * np.sin(k * .9))
        swell = .82 + .18 * np.sin(np.pi * ((i % 4) + .5) / 4)
        hs = harmony.split()
        for h, name in enumerate(hs):
            pat = LH[name].split()
            n = 6 // len(hs)
            for j in range(n):
                if k == bars and j > 0:
                    pat = 'G2 D3 G3 B3 D4 G4'.split()
                at = t + (h * n + j) * e + rnd.gauss(0, .008)
                pedal = t + (h + 1) * n * e + .12
                notes.append((at, max(.5, pedal - at) + (3.5 if k == bars else 0), midi(pat[j]), (.30 if j else .42) * swell * rnd.uniform(.9, 1.08)))
        at = 0
        for tok in tune.split():
            p, _, d = tok.partition(':')
            d = int(d or 1)
            s = t + at * e + rnd.gauss(0, .007) + .012
            loud = (.62 + (.08 if at == 0 else 0) + .04 * d / 3) * swell * rnd.uniform(.93, 1.06)
            m = midi(p)
            ln = d * e + .18 + (3 if k == bars else 0)
            notes.append((s, ln, m, loud))
            if dress == 2 and d >= 2:  # the return: an octave above, half-voiced
                notes.append((s + .01, ln, m + 12, loud * .42))
            if dress >= 1 and d >= 3:  # and an inner voice, from the harmony under it
                tones = {midi(q) % 12 for q in LH[hs[min(len(hs) - 1, at // (6 // len(hs)))]].split()}
                under = next(m - q for q in range(3, 12) if (m - q) % 12 in tones)
                notes.append((s + .02, ln, under, loud * .48))
            at += d
        t += 6 * e
total = t + 6
mix = np.zeros((int(total * SR), 2), 'f4')
cache = {}
for s, ln, m, loud in notes:
    base = min(samples, key=lambda b: abs(b - m))
    if m not in cache:
        a = samples[base]
        r = 2 ** ((m - base) / 12)
        x = np.arange(0, min(len(a) - 2, SR * 9 * r), r)
        i = x.astype(int)
        cache[m] = a[i] + (a[i + 1] - a[i]) * (x - i)[:, None].astype('f4')
    a = cache[m]
    n = min(len(a), int((ln + .5) * SR))
    env = np.ones(n, 'f4')
    off = int(ln * SR)
    if off < n:
        env[off:] = np.exp(-np.arange(n - off) / (.12 * SR))
    # A softer touch is a darker one: blend towards a smoothed copy.
    v = a[:n]
    soft = (v + np.roll(v, 1, 0) + np.roll(v, 2, 0) + np.roll(v, 3, 0)) / 4
    b = max(0, min(1, loud * 1.25))
    i = int(s * SR)
    n = min(n, len(mix) - i)
    mix[i:i + n] += ((v * b + soft * (1 - b)) * env[:, None] * loud)[:n]
# The room: a couple of seconds of soft, darkening reverberation.
g = np.random.default_rng(2)
rl = int(2.2 * SR)
ir = g.standard_normal((rl, 2)).astype('f4') * np.exp(-np.arange(rl) / (.42 * SR))[:, None]
for _ in range(3):
    ir = (ir + np.roll(ir, 1, 0) + np.roll(ir, 2, 0)) / 3
ir[: int(.012 * SR)] = 0
size = 1 << int(np.ceil(np.log2(len(mix) + rl)))
wet = np.stack([np.fft.irfft(np.fft.rfft(mix[:, c], size) * np.fft.rfft(ir[:, c], size), size)[: len(mix)] for c in (0, 1)], 1)
wet *= np.sqrt((mix ** 2).mean() / (wet ** 2).mean())
y = mix + .33 * wet
y *= .8 / np.abs(y).max()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-c:a', 'libvorbis', '-q:a', '3', out], input=y.astype('f4').tobytes(), check=True)
print(f'{len(notes)} notes, {total:.0f} s, {os.path.getsize(out) // 1024} KB, rms {np.sqrt((y ** 2).mean()):.3f}')
