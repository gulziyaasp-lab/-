# Gudauri reel v2 — how it is built

1. Stock clips (Mixkit free license): ids in `gudauri2_bg.sh`, downloaded as
   `https://assets.mixkit.co/videos/<id>/<id>-1080.mp4` (or `-720.mp4`) into STOCKDIR (and STOCKDIR/hd).
2. `gudauri2_bg.sh STOCKDIR BGDIR` — vertical 720x1280 background frames.
3. `ASSETS=<dir with npm/> python3 gudauri2_make.py BGDIR FRAMES` — titles, map, transitions.
4. Voice: Vosk TTS model `vosk-model-tts-ru-0.9-multi` (alphacephei.com), speaker 4 (male_1):
   `python3 gudauri2_vosk_vo.py MODEL gudauri2_voiceover.txt 4 v4_` (line 4 at speech rate 1.1),
   placed at 0.3 / 4.75 / 8.35 / 14.0 / 19.4 / 24.3 s, then EQ + light compression.
5. Music: `DUR=30 BOOMS=4,8,14,19,24 WHOOSH=4.5,8,11.6,14,19,24,26.5 python3 gudauri_music.py music.wav`,
   ducked under the voice with ffmpeg `sidechaincompress`.
