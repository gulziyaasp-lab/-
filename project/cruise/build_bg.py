#!/usr/bin/env python3
"""Круиз: озвучка из 3 клипов (без обработки) + видеоряд: свои кадры и стоки Mixkit по смыслу фраз.
python3 build_bg.py UPLOADS_DIR STOCK_DIR WORK_DIR -> WORK_DIR/bg.mp4, WORK_DIR/voice.wav"""
import sys, os, glob, subprocess, tempfile, shutil
UP, ST, WD = sys.argv[1:4]; FPS = 30; TAIL = 1.6
run = lambda *a: subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)
src = lambda s: os.path.join(ST, s + ".mp4") if os.path.exists(os.path.join(ST, s + ".mp4")) else glob.glob(os.path.join(UP, s + "*"))[0]
T = tempfile.mkdtemp(dir=WD)
# голос: клипы целиком подряд
VO = ["1e4e94d3", "6274a16d", "3357546c"]; ws = []
for i, c in enumerate(VO):
    w = f"{T}/a{i}.wav"; run("-i", src(c), "-vn", "-ac", "1", "-af", "aresample=48000,afade=t=in:d=0.01", w); ws.append(w)
ws.append(f"{T}/tail.wav"); run("-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono", "-t", str(TAIL), ws[-1])
open(f"{T}/a.txt", "w").write("".join(f"file '{x}'\n" for x in ws))
run("-f", "concat", "-safe", "0", "-i", f"{T}/a.txt", "-c", "pcm_s16le", os.path.join(WD, "voice.wav"))
DUR = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(WD, "voice.wav")]))
# видеоряд: [начало, конец, источник, старт в источнике]
SEG = [(0.00, 14.23, "1e4e94d3", 0.0),
       (14.23, 15.15, "30380", 3.0), (15.15, 18.81, "cad79a28", 0.0),
       (18.81, 20.90, "4161", 1.0), (20.90, 23.30, "4470", 3.0), (23.30, 26.70, "5d83637e", 0.3),
       (26.70, 28.40, "27631", 1.0), (28.40, 29.90, "2676", 2.0), (29.90, 31.90, "51643", 1.0),
       (31.90, 33.50, "474", 1.0), (33.50, 34.55, "50337", 2.0), (34.55, 35.50, "51528", 1.0),
       (35.50, 36.60, "4148", 2.0), (36.60, 37.90, "14781", 2.0), (37.90, 41.21, "2407", 1.0),
       (41.21, 44.00, "154d3a7b", 9.6), (44.00, 47.80, "44370", 2.0),
       (47.80, 50.30, "1e4e94d3", 10.6), (50.30, 52.70, "154d3a7b", 0.5),
       (52.70, 55.50, "4b43114f", 0.0), (55.50, DUR, "20563", 2.0)]
lst = []
for k, (a, b, s, ss) in enumerate(SEG):
    n = round(b * FPS) - round(a * FPS); d = n / FPS; f = f"{T}/s{k:02d}.mp4"
    own = not os.path.exists(os.path.join(ST, s + ".mp4")); pan = 0 if own else (1 if k % 2 else -1)
    z = f"(1.0+0.05*exp(-t*6)+0.06*t/{d:.3f})" if not (own and k == 0) else f"(1.0+0.04*t/{d:.3f})"
    vf = (f"fps=30,scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame:force_original_aspect_ratio=increase,"
          f"crop=1080:1920:x='(iw-1080)/2+{pan}*(iw-1080)*0.25*(t/{d:.3f}-0.5)':y=(ih-1920)/2"
          + ("" if own else ",eq=contrast=1.05:saturation=1.12") + ",setsar=1,tpad=stop=-1:stop_mode=clone")
    run("-ss", str(ss), "-i", src(s), "-an", "-frames:v", str(n), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", f)
    lst.append(f"file '{f}'\n")
open(f"{T}/l.txt", "w").writelines(lst)
run("-f", "concat", "-safe", "0", "-i", f"{T}/l.txt", "-c", "copy", os.path.join(WD, "bg.mp4"))
shutil.rmtree(T); print("длительность", round(DUR, 3))
