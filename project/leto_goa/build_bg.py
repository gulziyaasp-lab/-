#!/usr/bin/env python3
"""Склейка 4 клипов (голос без обработки) + толчок-наезд на склейках + стоп-кадр в конце.
python3 build_bg.py UPLOADS_DIR WORK_DIR -> WORK_DIR/bg.mp4, WORK_DIR/voice.wav"""
import sys, os, glob, subprocess, tempfile, shutil
UP, WD = sys.argv[1:3]; FPS = 30; TAIL = 1.8
CLIPS = [("848101dd", 0.0, 9.10), ("bb103b86", 0.95, 14.10), ("caba5271", 0.0, 21.23), ("04cd54c6", 0.0, 8.87)]
T = tempfile.mkdtemp(dir=WD)
run = lambda *a: subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)
vs, ws, t0 = [], [], 0.0
for i, (cid, a, b) in enumerate(CLIPS):
    src = glob.glob(os.path.join(UP, cid + "*"))[0]
    n = round((t0 + b - a) * FPS) - round(t0 * FPS); d = n / FPS
    last = i == len(CLIPS) - 1
    z = "(1.0+0.05*exp(-t*6)+0.04*t/%.3f)" % d
    vf = (f"fps=30,scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame,crop=1080:1920,setsar=1"
          + (f",tpad=stop_mode=clone:stop_duration={TAIL}" if last else ""))
    v, w = f"{T}/v{i}.mp4", f"{T}/a{i}.wav"
    run("-ss", str(a), "-i", src, "-frames:v", str(n + (round(TAIL * FPS) if last else 0)), "-an", "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", v)
    dd = d + (TAIL if last else 0)
    run("-ss", str(a), "-t", str(d), "-i", src, "-vn", "-af", f"aresample=48000,apad,atrim=0:{dd},afade=t=in:d=0.01,afade=t=out:st={d-0.02}:d=0.02", "-ac", "1", w)
    vs.append(v); ws.append(w); t0 += d
    print(cid, "начало в ролике", round(t0 - d, 3))
open(f"{T}/v.txt", "w").write("".join(f"file '{x}'\n" for x in vs))
open(f"{T}/a.txt", "w").write("".join(f"file '{x}'\n" for x in ws))
run("-f", "concat", "-safe", "0", "-i", f"{T}/v.txt", "-c", "copy", os.path.join(WD, "bg.mp4"))
run("-f", "concat", "-safe", "0", "-i", f"{T}/a.txt", "-c", "pcm_s16le", os.path.join(WD, "voice.wav"))
shutil.rmtree(T); print("длительность", round(t0 + TAIL, 3))
