#!/usr/bin/env python3
"""Видеоряд: модель (склейка исходников) + стоковые вставки, плавные наезды. Звук — голос без обработки.
python3 build_bg.py UPLOADS_DIR STOCK_DIR OUT_DIR  ->  OUT_DIR/bg.mp4, OUT_DIR/voice.wav"""
import sys, os, glob, subprocess, tempfile
UP, ST, OUT = sys.argv[1:4]; FPS = 30
T = tempfile.mkdtemp(prefix="sh_")
run = lambda *a: subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)
src = lambda p: glob.glob(os.path.join(UP, p + "*.mov"))[0]

# 1) модель: клипы по порядку, обрезка тишины по краям
CLIPS = [("bff1bac6", 0.0, 5.06), ("271c2255", 0.0, 19.85), ("cf367865", 0.0, 5.70), ("d7f015e5", 0.20, 18.18), ("890df8b2", 0.0, 12.12)]
parts, t0 = [], 0.0
for i, (cid, a, b) in enumerate(CLIPS):
    n = round((t0 + b - a) * FPS) - round(t0 * FPS)
    v, w = f"{T}/th{i}.mp4", f"{T}/th{i}.wav"
    run("-ss", str(a), "-i", src(cid), "-frames:v", str(n), "-vf", "fps=30,scale=1080:1920,setsar=1", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", v)
    d = n / FPS
    run("-ss", str(a), "-t", str(d), "-i", src(cid), "-vn", "-af", f"aresample=48000,apad,atrim=0:{d},afade=t=in:d=0.01,afade=t=out:st={d-0.01}:d=0.01", "-ac", "1", w)
    parts.append((v, w)); t0 += d
open(f"{T}/v.txt", "w").write("".join(f"file '{v}'\n" for v, _ in parts))
open(f"{T}/a.txt", "w").write("".join(f"file '{w}'\n" for _, w in parts))
run("-f", "concat", "-safe", "0", "-i", f"{T}/v.txt", "-c", "copy", f"{T}/th.mp4")
run("-f", "concat", "-safe", "0", "-i", f"{T}/a.txt", "-c", "pcm_s16le", os.path.join(OUT, "voice.wav"))
TOTAL = t0; print("длительность", round(TOTAL, 2))

# 2) монтажный лист: (начало, конец, источник, старт в источнике); "TH" — модель
SEG = [(0.00, 3.10, "TH"), (3.10, 5.06, "20107", 1), (5.06, 7.10, "TH"), (7.10, 9.30, "31066", 1), (9.30, 11.80, "31089", 2),
       (11.80, 13.90, "36315", 1), (13.90, 15.80, "9060", 1), (15.80, 17.70, "2012", 2), (17.70, 20.00, "11123", 1),
       (20.00, 22.40, "2012", 7), (22.40, 24.91, "TH"), (24.91, 27.40, "20106", 1), (27.40, 30.61, "31068", 1),
       (30.61, 32.70, "TH"), (32.70, 35.20, "40746", 2), (35.20, 37.90, "6302", 3), (37.90, 40.40, "4196", 3),
       (40.40, 42.60, "34613", 0.5), (42.60, 45.00, "41672", 2), (45.00, 46.90, "4198", 2), (46.90, 48.59, "31043", 2),
       (48.59, 50.90, "TH"), (50.90, 53.40, "36736", 2), (53.40, 55.90, "30996", 1), (55.90, TOTAL, "TH")]
lst = []
for k, s in enumerate(SEG):
    a, b, sid = s[:3]; n = round(b * FPS) - round(a * FPS); d = n / FPS; f = f"{T}/s{k:02d}.mp4"
    # наезд: короткий «толчок» 1.07→1 на входе + медленный дрейф; у модели только мягкий дрейф
    if sid == "TH":
        inp = ["-ss", str(a), "-i", f"{T}/th.mp4"]
        z = f"(1.0+0.05*t/{d})" if k == 0 else f"(1.0+0.035*exp(-t*7)+0.03*t/{d})"
        vf = f"scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame,crop=1080:1920:(iw-1080)/2:(ih-1920)*0.35"
    else:
        inp = ["-ss", str(s[3]), "-i", os.path.join(ST, sid + ".mp4")]
        z = f"(1.0+0.06*exp(-t*6)+0.06*t/{d})"; dirx = 1 if k % 2 else -1
        vf = (f"fps=30,scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame:force_original_aspect_ratio=increase,"
              f"crop=1080:1920:x='(iw-1080)/2+{dirx}*(iw-1080)*0.25*(t/{d}-0.5)':y=(ih-1920)/2,eq=contrast=1.05:saturation=1.08")
    run(*inp, "-an", "-frames:v", str(n), "-vf", vf + ",setsar=1,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", f)
    lst.append(f"file '{f}'\n")
open(f"{T}/l.txt", "w").writelines(lst)
run("-f", "concat", "-safe", "0", "-i", f"{T}/l.txt", "-c", "copy", os.path.join(OUT, "bg.mp4"))
subprocess.run(["rm", "-rf", T])
