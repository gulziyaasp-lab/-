import sys, os, sherpa_onnx, numpy as np, soundfile as sf
D = "/tmp/claude-0/s/581473754555/scratchpad/tts/"
def engine(v, speed=1.0):
    p = D + f"vits-piper-ru_RU-{v}-medium/"
    onnx = [f for f in os.listdir(p) if f.endswith(".onnx")][0]
    cfg = sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=p + onnx, tokens=p + "tokens.txt", data_dir=p + "espeak-ng-data"),
        num_threads=4))
    return sherpa_onnx.OfflineTts(cfg)
_E = {}
def say(v, text, out, speed=1.0):
    if v not in _E: _E[v] = engine(v)
    a = _E[v].generate(text, sid=0, speed=speed)
    sf.write(out, np.array(a.samples), a.sample_rate); return len(a.samples) / a.sample_rate
if __name__ == "__main__":
    os.makedirs("test", exist_ok=True)
    for v in ["irina", "dmitri", "denis", "ruslan"]:
        print(v, say(v, "Милый, ну что, летим на море на Новый год?", f"test/{v}.wav"))
