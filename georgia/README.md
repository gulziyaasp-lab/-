# Рилс «Новый год в Гудаури» (озвучка + стоковые кадры)

Итог: `reel_georgia_new_year.mp4` — 1080×1920, 58,6 с, 30 fps, без субтитров (`SUBS=0`; без этой переменной субтитры есть).

1. Текст и субтитры — `script.json` (`say` — для озвучки, `sub` — субтитр, `accent` — красные слова).
2. Озвучка: Piper TTS, голос `ru-irinia-medium` (GPLv2, github.com/rhasspy/piper, релиз v0.0.2),
   каждая фраза отдельно с `--length-scale 0.92` → `python3 build_audio.py <папка с p00.wav…>` → `voice.wav`, `timings.json`.
3. Кадры: стоки Mixkit (бесплатная лицензия), список и тайминги — `shots.txt`;
   клипы качаются как `https://assets.mixkit.co/videos/<id>/<id>-1080.mp4` в STOCKDIR → `./build_bg.sh STOCKDIR bg.mp4`.
4. Музыка: `DUR=58.6 BOOMS=6.35,15,19,26.2,37,47,52.85 WHOOSH=… python3 music_beat.py music_beat.wav`, затем `./mix_audio.sh` → `mix.wav`.
5. Титры, карта перелёта, субтитры — `overlay.html`; сборка `SUBS=0 node render_video.js bg.mp4 NPM_DIR out.mp4`
   (NPM_DIR — распакованные `@fontsource/unbounded@5.1.0`, `@fontsource/rubik@5.1.0`, `world-atlas@2.0.2`, `topojson-client@3.1.0`).
   Превью кадров: `... out --preview 1,20,40`.
