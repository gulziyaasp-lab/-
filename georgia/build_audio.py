#!/usr/bin/env python3
"""Склейка озвучки по фразам + тихая новогодняя подложка. -> voice.wav, music.wav, timings.json
python3 build_audio.py <папка_с_p00.wav>"""
import sys, json, wave, numpy as np
src = sys.argv[1]; SR = 44100
lines = json.load(open("script.json"))
def load(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)/32768
    return np.interp(np.arange(0, len(a), w.getframerate()/SR), np.arange(len(a)), a)
LEAD, GAP, TAIL = 0.35, 0.28, 1.6
parts, t, tim = [np.zeros(int(LEAD*SR))], LEAD, []
for i, l in enumerate(lines):
    a = load(f"{src}/p{i:02d}.wav")
    nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0]-400): nz[-1]+800]   # обрезка тишины
    tim.append({"start": round(t, 3), "end": round(t+len(a)/SR, 3)})
    parts.append(a); t += len(a)/SR
    g = GAP + (0.25 if i+1 < len(lines) and lines[i+1]["scene"] != l["scene"] else 0)
    parts.append(np.zeros(int(g*SR))); t += g
parts.append(np.zeros(int(TAIL*SR))); v = np.concatenate(parts); D = len(v)/SR
v = v/np.max(np.abs(v))*0.89
json.dump({"duration": round(D, 3), "lines": tim}, open("timings.json", "w"), indent=1)

# подложка: мягкий пэд по аккордам + «колокольчики»
tt = np.arange(len(v))/SR; m = np.zeros_like(tt)
chords = [[261.6,329.6,392.0],[220.0,261.6,329.6],[174.6,220.0,261.6],[196.0,246.9,293.7]]
bar = 3.2
for k in range(int(D/bar)+1):
    s = int(k*bar*SR); e = min(len(m), int((k+1)*bar*SR)+int(0.8*SR)); seg = tt[s:e]-k*bar
    env = np.minimum(1, seg/0.8)*np.minimum(1, np.maximum(0, (bar+0.8-seg)/0.8))
    for f in chords[k % 4]:
        m[s:e] += env*(np.sin(2*np.pi*f*seg)+0.3*np.sin(2*np.pi*2*f*seg))*0.06
rng = np.random.default_rng(7)
bells = [1046.5,1318.5,1568.0,2093.0]
for k in range(int(D/0.8)):
    if rng.random() < 0.55:
        s = int(k*0.8*SR); n = int(1.5*SR); seg = np.arange(n)/SR; f = bells[rng.integers(4)]
        b = (np.sin(2*np.pi*f*seg)+0.4*np.sin(2*np.pi*2.76*f*seg))*np.exp(-seg*3.5)*0.05
        m[s:s+n] += b[:max(0, min(n, len(m)-s))]
fade = np.minimum(1, np.minimum(tt/1.0, (D-tt)/1.5)); m *= fade
m = m/np.max(np.abs(m))*0.9
for name, a in (("voice.wav", v), ("music.wav", m)):
    w = wave.open(name, "w"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(a, -1, 1)*32767).astype(np.int16).tobytes()); w.close()
print("duration", round(D, 2))
