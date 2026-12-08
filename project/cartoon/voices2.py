"""Озвучка реплик по сценарию scenario.md — для липсинка в Kling. Пишет voices/NN_кто.mp3"""
import os, subprocess
D = "/tmp/claude-0/s/581473754555/scratchpad/tts/"
V = {"aigerim": ("irina", 1.0), "arman": ("dmitri", 1.02), "drug": ("ruslan", 1.0), "aigul": ("irina", 0.95)}
LINES = [
    ("1", "aigerim", "Арман, ну что, летим на Новый год на море?"),
    ("2", "arman", "Айгерим... я не успел. Все туры раскупили..."),
    ("3", "aigerim", "Эх... Опять Новый год дома."),
    ("4", "arman", "Хотел жену на море увезти... а мест нигде нет."),
    ("5", "drug", "Ты в Элтур писал? Там Айгуль на любые даты подберёт!"),
    ("6", "arman", "Айгуль, здравствуйте! Нам на море, вдвоём, прямо на Новый год!"),
    ("7", "aigul", "Нашла! Вылет тридцать первого."),
    ("8", "arman", "Собирай чемодан, летим на море!"),
    ("9a", "aigerim", "Вот это Новый год!"),
    ("9b", "arman", "Спасибо, Элтур!"),
]
os.makedirs("voices", exist_ok=True)
for n, who, text in LINES:
    v, ls = V[who]; wav = f"/tmp/claude-0/s/581473754555/scratchpad/v_{n}.wav"
    subprocess.run(["python3", "-m", "piper", "-m", f"{D}vits-piper-ru_RU-{v}-medium/ru_RU-{v}-medium.onnx", "-f", wav,
                    "--length-scale", str(ls)], input=text.encode(), check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", "apad=pad_dur=0.3,loudnorm=I=-16:TP=-1.5",
                    "-ar", "44100", "-b:a", "192k", f"voices/scena{n}_{who}.mp3"], check=True)
    print(n, who, text)
