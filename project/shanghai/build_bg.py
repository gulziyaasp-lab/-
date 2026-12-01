#!/usr/bin/env python3
"""Видеоряд по edit.json: модель (склейка исходников, голос без обработки) + полноэкранные кадры + кадры для карточек.
python3 build_bg.py UPLOADS_DIR STOCK_DIR WORK_DIR
 -> WORK_DIR/bg.mp4, WORK_DIR/voice.wav, WORK_DIR/cards/<сцена>_<i>/0001.jpg…"""
import sys, os, glob, json, subprocess, tempfile, shutil
UP, ST, WD = sys.argv[1:4]; FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
E = json.load(open(os.path.join(HERE, "edit.json")))
T = tempfile.mkdtemp(prefix="sh_", dir=WD)
run = lambda *a: subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)

def src(sid):
    if os.path.exists(os.path.join(ST, sid + ".mp4")): return os.path.join(ST, sid + ".mp4")
    return glob.glob(os.path.join(UP, sid + "*"))[0]

# 1) модель: клипы по порядку, обрезка тишины по краям; звук без обработки (только кроссфейд 10 мс на стыках)
CLIPS = [("bff1bac6", 0.0, 5.06), ("271c2255", 0.0, 19.85), ("cf367865", 0.0, 5.70), ("d7f015e5", 0.20, 18.18), ("890df8b2", 0.0, 12.12)]
parts, t0 = [], 0.0
for i, (cid, a, b) in enumerate(CLIPS):
    n = round((t0 + b - a) * FPS) - round(t0 * FPS); d = n / FPS
    v, w = f"{T}/th{i}.mp4", f"{T}/th{i}.wav"
    run("-ss", str(a), "-i", src(cid), "-frames:v", str(n), "-vf", "fps=30,scale=1080:1920,setsar=1", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", v)
    run("-ss", str(a), "-t", str(d), "-i", src(cid), "-vn", "-af", f"aresample=48000,apad,atrim=0:{d},afade=t=in:d=0.01,afade=t=out:st={d-0.01}:d=0.01", "-ac", "1", w)
    parts.append((v, w)); t0 += d
open(f"{T}/v.txt", "w").write("".join(f"file '{v}'\n" for v, _ in parts))
open(f"{T}/a.txt", "w").write("".join(f"file '{w}'\n" for _, w in parts))
run("-f", "concat", "-safe", "0", "-i", f"{T}/v.txt", "-c", "copy", f"{T}/th.mp4")
run("-f", "concat", "-safe", "0", "-i", f"{T}/a.txt", "-c", "pcm_s16le", os.path.join(WD, "voice.wav"))
TOTAL = t0; print("длительность", round(TOTAL, 2))

def fill(z, d, pan=0):   # заполнить 1080x1920 + «толчок» на входе + медленный наезд/панорама
    zz = f"({z}+0.05*exp(-t*7)+0.05*t/{d})"
    return (f"fps=30,scale=w='trunc(1080*{zz}/2)*2':h='trunc(1920*{zz}/2)*2':eval=frame:force_original_aspect_ratio=increase,"
            f"crop=1080:1920:x='(iw-1080)/2+{pan}*(iw-1080)*0.25*(t/{d}-0.5)':y=(ih-1920)/2")

# 2) видеоряд; под белыми сценами — модель (её закрывает белый фон оверлея)
cards = os.path.join(WD, "cards"); shutil.rmtree(cards, ignore_errors=True); os.makedirs(cards)
lst = []
for k, s in enumerate(E["vis"]):
    a, b, kind = s[0], min(s[1], TOTAL), s[2]; n = round(b * FPS) - round(a * FPS); d = n / FPS; f = f"{T}/s{k:02d}.mp4"
    if kind in ("TH", "WHITE"):
        z = s[3] if kind == "TH" else 1.0
        zz = f"({z}+0.035*exp(-t*7)+0.03*t/{d})"
        vf = f"scale=w='trunc(1080*{zz}/2)*2':h='trunc(1920*{zz}/2)*2':eval=frame,crop=1080:1920:(iw-1080)/2:(ih-1920)*0.36"
        inp = ["-ss", str(a), "-i", f"{T}/th.mp4"]
    else:
        inp = ["-ss", str(s[4]), "-i", src(s[3])]; vf = fill(1.0, d, 1 if k % 2 else -1) + ",eq=contrast=1.04:saturation=1.06"
    run(*inp, "-an", "-frames:v", str(n), "-vf", vf + ",setsar=1,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", f)
    lst.append(f"file '{f}'\n")
    if kind == "WHITE":   # кадры для карточек 540x960
        for i, (cs, ss) in enumerate(s[3]):
            o = os.path.join(cards, f"{k:02d}_{i}"); os.makedirs(o)
            run("-ss", str(ss), "-i", src(cs), "-an", "-frames:v", str(n + 6), "-vf",
                "fps=30,scale=540:960:force_original_aspect_ratio=increase,crop=540:960,eq=contrast=1.04:saturation=1.08,tpad=stop=-1:stop_mode=clone", "-q:v", "3", os.path.join(o, "%04d.jpg"))
open(f"{T}/l.txt", "w").writelines(lst)
run("-f", "concat", "-safe", "0", "-i", f"{T}/l.txt", "-c", "copy", os.path.join(WD, "bg.mp4"))
shutil.rmtree(T)
