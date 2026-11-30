"""Generate voice-over lines with Vosk TTS (vosk-model-tts-ru-0.9-multi).
Usage: python3 gudauri2_vosk_vo.py MODEL_DIR LINES_TXT SPEAKER OUT_PREFIX [rate1,rate2,...]
Speakers: 3 = male_0, 4 = male_1. Stress: put + after the stressed vowel (Гуда+ури)."""
import sys
from vosk_tts import Model, Synth
model_dir, lines, spk, prefix = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
rates = [float(r) for r in sys.argv[5].split(',')] if len(sys.argv) > 5 else None
synth = Synth(Model(model_path=model_dir))
for i, line in enumerate(l.strip() for l in open(lines, encoding='utf-8') if l.strip()):
    rate = rates[i] if rates else 1.0
    synth.synth(line, f'{prefix}{i + 1}.wav', speaker_id=spk, speech_rate=rate)
    print('ok', i + 1, flush=True)
