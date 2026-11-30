"""Synthesised 120 bpm track for the Gudauri reel. Usage: python3 gudauri_music.py out.wav"""
import sys, numpy as np, wave
import os
SR = 44100; BPM = 120; B = 60 / BPM; DUR = float(os.environ.get('DUR', 26.0))
n = int(SR * DUR); L = np.zeros(n); R = np.zeros(n)
rng = np.random.default_rng(1)
def add(sig, t, pan=0.0, gain=1.0):
    i = int(t * SR); j = min(n, i + len(sig))
    if j <= i: return
    s = sig[:j - i] * gain
    L[i:j] += s * (1 - max(0, pan)); R[i:j] += s * (1 + min(0, pan))
def env(N, a, d):
    e = np.ones(N); ai = int(a * SR); e[:ai] = np.linspace(0, 1, ai) if ai else 1
    e[ai:] = np.exp(-np.arange(N - ai) / (d * SR)); return e
def note(m): return 440 * 2 ** ((m - 69) / 12)
def kick():
    t = np.arange(int(0.4 * SR)) / SR
    f = 50 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
def clap():
    N = int(0.25 * SR); x = rng.standard_normal(N) * env(N, 0.001, 0.06)
    return np.convolve(x, np.ones(6) / 6, 'same') * 0.6
def hat():
    N = int(0.06 * SR); x = rng.standard_normal(N); x = np.diff(np.concatenate([[0], x])) * env(N, 0.0005, 0.015)
    return x * 0.25
def saw(f, N):
    t = np.arange(N) / SR; s = np.zeros(N)
    for k in range(1, 14): s += np.sin(2 * np.pi * f * k * t) / k * (0.85 ** k)
    return s
def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for i in range(0, len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y
def pad(ms, dur):
    N = int(dur * SR); s = np.zeros(N)
    for m in ms:
        for det in (-0.12, 0.12): s += saw(note(m) * 2 ** (det / 12), N)
    e = np.minimum(1, np.minimum(np.arange(N) / (0.3 * SR), (N - np.arange(N)) / (0.3 * SR)))
    return s * e * 0.05
def pluck(m, dur=0.4):
    N = int(dur * SR); t = np.arange(N) / SR
    s = (np.sin(2 * np.pi * note(m) * t) + 0.4 * np.sin(2 * np.pi * note(m) * 2 * t) + 0.15 * np.sin(2 * np.pi * note(m) * 3 * t))
    return s * env(N, 0.002, 0.12) * 0.22
def bell(m, dur=1.2):
    N = int(dur * SR); t = np.arange(N) / SR
    s = np.sin(2 * np.pi * note(m) * t + 2 * np.sin(2 * np.pi * note(m) * 3.5 * t) * np.exp(-t * 4))
    return s * env(N, 0.002, 0.45) * 0.12
def bass(m, dur):
    N = int(dur * SR); t = np.arange(N) / SR
    s = np.sin(2 * np.pi * note(m) * t) + 0.3 * np.sin(2 * np.pi * note(m) * 2 * t)
    return s * env(N, 0.005, dur * 0.8) * 0.35
def riser(dur):
    N = int(dur * SR); x = rng.standard_normal(N); t = np.arange(N) / N
    out = np.zeros(N); acc = 0.0; a = 0.02 + 0.5 * t ** 2
    for i in range(N): acc += a[i] * (x[i] - acc); out[i] = acc
    return out * t ** 2 * 0.5
def boom():
    N = int(1.2 * SR); t = np.arange(N) / SR
    s = np.sin(2 * np.pi * np.cumsum(35 + 60 * np.exp(-t * 8)) / SR) * np.exp(-t * 3)
    nz = rng.standard_normal(N) * np.exp(-t * 10) * 0.3
    return (s + lowpass(nz, 0.1)) * 0.8
def whoosh(dur=0.35):
    N = int(dur * SR); x = rng.standard_normal(N); t = np.arange(N) / N
    out = np.zeros(N); acc = 0.0
    for i in range(N): acc += (0.03 + 0.3 * t[i]) * (x[i] - acc); out[i] = acc
    return out * np.sin(np.pi * t) * 0.6

# chords Am F C G (one per bar = 2 s)
CH = [[57, 60, 64], [53, 57, 60], [48, 55, 64], [55, 59, 62]]
BASS = [45, 41, 36, 43]
MEL = [76, 72, 69, 72, 74, 72, 69, 67]
NB = int(DUR / (4 * B))
for bar in range(NB):
    t0 = bar * 4 * B; c = bar % 4
    add(pad(CH[c], 4 * B), t0, gain=1.0 if 2 <= bar < NB - 2 else 1.3)
    if bar < 2 or bar >= NB - 2:            # intro / outro: bells
        for k in range(4): add(bell(CH[c][k % 3] + 24), t0 + k * B, pan=0.3 * (-1) ** k)
        continue
    for k in range(4):                   # drums
        add(kick(), t0 + k * B, gain=0.9)
        add(hat(), t0 + k * B + B / 2, pan=0.3)
        add(hat(), t0 + k * B + B / 4, pan=-0.3, gain=0.5)
        add(hat(), t0 + k * B + 3 * B / 4, pan=-0.3, gain=0.5)
    add(clap(), t0 + B); add(clap(), t0 + 3 * B)
    for k in range(8):                   # bass on eighths
        add(bass(BASS[c] + (12 if k % 2 else 0), B / 2), t0 + k * B / 2)
    for k in range(8):                   # pluck melody
        m = MEL[(k + bar * 3) % 8] if k % 3 != 2 else CH[c][2] + 12
        add(pluck(m), t0 + k * B / 2, pan=0.25 * (-1) ** k)
add(riser(2.0), 2.0)
for k in range(8): add(clap() * 0.5, 3.0 + k * B / 8)
BOOMS = [float(x) for x in os.environ.get('BOOMS', '4,8,14,18,22').split(',')]
WHOOSH = [float(x) for x in os.environ.get('WHOOSH', '8,11.6,14,18,19.2,20.2,21.2,22').split(',')]
for h in BOOMS: add(boom(), h)
for h in WHOOSH: add(whoosh(), h - 0.3, gain=0.8)
# fade out
fade = np.ones(n); fs = int((DUR - 1.5) * SR); fade[fs:] = np.linspace(1, 0, n - fs)
L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max())
L = np.tanh(L / mx * 1.3) * 0.9; R = np.tanh(R / mx * 1.3) * 0.9
out = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
