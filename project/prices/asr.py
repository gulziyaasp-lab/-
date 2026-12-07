import sys, json, wave, numpy as np, sherpa_onnx as so
S="/tmp/claude-0/s/581473754555/scratchpad/"
def load(p):
    w=wave.open(p); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768; return a
Z=S+"sherpa-onnx-zipformer-ru-2024-09-18/"
zr=so.OfflineRecognizer.from_transducer(encoder=Z+"encoder.int8.onnx",decoder=Z+"decoder.int8.onnx",joiner=Z+"joiner.int8.onnx",tokens=Z+"tokens.txt",num_threads=4,decoding_method="greedy_search")
W=S+"sherpa-onnx-whisper-small/"
wr=so.OfflineRecognizer.from_whisper(encoder=W+"small-encoder.int8.onnx",decoder=W+"small-decoder.int8.onnx",tokens=W+"small-tokens.txt",language="ru",task="transcribe",num_threads=4)
for p in sys.argv[1:]:
    a=load(p)
    s=wr.create_stream(); s.accept_waveform(16000,a); wr.decode_stream(s); print("WHISPER:",s.result.text)
    words=[]; st=0; N=len(a)
    while st<N:
        en=min(N,st+16000*6)
        if en<N:
            e=np.array([np.sqrt(np.mean(a[i:i+800]**2)) for i in range(en-16000,en,400)]); en=en-16000+int(np.argmin(e))*400+400
        s=zr.create_stream(); s.accept_waveform(16000,a[st:en]); zr.decode_stream(s); r=s.result; off=st/16000
        first=True
        for t,ts in zip(r.tokens,r.timestamps):
            ts+=off
            if t.startswith(("▁"," ")) or not words or first: words.append([t.replace("▁","").strip(),ts,ts])
            else: words[-1][0]+=t; words[-1][2]=ts
            first=False
        st=en
    out=[{"w":w,"start":round(a_,2),"end":round(b+0.12,2)} for w,a_,b in words]
    json.dump(out,open(p.replace(".wav","_words.json"),"w"),ensure_ascii=False)
    print(" ".join(f"{d['w']}@{d['start']}" for d in out)); print()
