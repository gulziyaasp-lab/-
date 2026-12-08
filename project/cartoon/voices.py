"""Озвучка реплик (piper, офлайн). Пишет vo/NN.wav и vo/lines.json с длительностями."""
import json, os, subprocess, wave
D = "/tmp/claude-0/s/581473754555/scratchpad/tts/"
VOICE = {"wife": ("irina", 1.0), "man": ("dmitri", 1.02), "ad": ("denis", 0.92)}
LINES = [  # (кто, что озвучить, субтитр)
    ("wife", "Милый, ну что, летим на море на Новый год?", "Милый, ну что, летим на море на Новый год?"),
    ("man", "Сейчас посмотрю!", "Сейчас посмотрю!"),
    ("man", "Так... мест нет.", "Так… мест нет."),
    ("man", "И тут нет.", "И тут нет…"),
    ("man", "Всё раскупили...", "Всё раскупили…"),
    ("man", "Прости, родная. Не получится никуда слетать.", "Прости, родная. Не получится никуда слетать…"),
    ("wife", "Эх... Опять Новый год дома.", "Эх… Опять Новый год дома"),
    ("ad", "Элтур! Туры на море, есть места на ваши даты!", "Eltour: туры на море — есть места на ваши даты!"),
    ("man", "Дорогая, собирай чемодан! Летим на море!", "Дорогая, собирай чемодан! Летим на море!"),
    ("wife", "Ура!", "Ура-а!"),
    ("wife", "Вот это Новый год!", "Вот это Новый год!"),
    ("man", "Спасибо, Элтур!", "Спасибо, Eltour!"),
    ("ad", "Не успели с туром? Пишите в Элтур, подберём тур на ваши даты!", "Не успели с туром? Пишите в Eltour — подберём тур на ваши даты!"),
]
os.makedirs("vo", exist_ok=True); out = []
for i, (who, say, sub) in enumerate(LINES):
    v, ls = VOICE[who]; p = f"vo/{i:02d}.wav"
    subprocess.run(["python3", "-m", "piper", "-m", f"{D}vits-piper-ru_RU-{v}-medium/ru_RU-{v}-medium.onnx",
                    "-f", p, "--length-scale", str(ls)], input=say.encode(), check=True, capture_output=True)
    w = wave.open(p); dur = w.getnframes() / w.getframerate()
    out.append({"who": who, "sub": sub, "wav": p, "dur": round(dur, 3)}); print(i, who, round(dur, 2), sub)
json.dump(out, open("vo/lines.json", "w"), ensure_ascii=False, indent=1)
