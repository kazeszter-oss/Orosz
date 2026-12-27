# Kiejtés szerinti javítások (kemény т/н, сч = щ): új felvétel a main régi felvételei mellé, hangonkénti összevetéssel.
# Eredmény: ki/javit.json ({szöveg: base64 mp3}) és ki/javit.txt (szöveg | bemenet | régi hangok | új hangok).
import base64, json, os, re, struct, subprocess, sys
import numpy as np, torch
from scipy.io import wavfile
sys.path.insert(0, 'tools')
from szoveg import silero
CS = [("те'ннис", "тэ'ннис"), ("сви'тер", "сви'тэр"), ("пью'тер", "пью'тэр"), ("интерне'т", "интэрнэ'т"), ("ме'неджер", "ме'нэджэр"), ("при'нтер", "при'нтэр"),
      ("прое'кт", "праэ'кт"), ("ро'утер", "ро'утэр"), ("бутербро'д", "бутэрбро'д"), ("счита'", "щита'"), ("исчеза'", "ищеза'"), ("сшить", "шшить")]
def at(t):
    for a, b in CS:
        t = re.sub(a, lambda m: b if m[0][0].islower() else b[0].upper() + b[1:], t, flags=re.I)
    return t
def tiszta(t):
    t = re.sub('[«»„“”"]', '', t).replace('…', '...')
    t = re.sub(r'([,.!?:]) – ', r'\1 ', t)
    return re.sub(r' – ', ', ', t).strip()
A = 'main/'; b = open(A + 'hangok.ohp', 'rb').read(); n = struct.unpack('<I', b[4:8])[0]
R = {k: b[8+n+o:8+n+o+l] for k, (o, l) in json.loads(b[8:8+n]).items()}
R |= {k: base64.b64decode(v) for k, v in json.load(open(A + 'proba.json')).items()}
for h in range(10, 53): R |= {k: base64.b64decode(v) for k, v in json.load(open(A + f'heti/{h}.json')).items()}
SZ = [k for k in R if at(k) != k] + json.load(open('tools/javit-lista.json'))
SR = 48000; torch.manual_seed(7)
m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
from huggingface_hub import hf_hub_download
from transformers import Wav2Vec2ForCTC
N = 'facebook/wav2vec2-lv-60-espeak-cv-ft'
w = Wav2Vec2ForCTC.from_pretrained(N).eval(); voc = {v: k for k, v in json.load(open(hf_hub_download(N, 'vocab.json'))).items()}
def fon(x):
    if not x: return '-'
    a = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', '-', '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], input=x, capture_output=True, check=True).stdout, np.float32)
    a = np.pad(a, 3200); a = (a - a.mean()) / (a.std() + 1e-7)
    with torch.no_grad(): t = w(torch.tensor(a[None])).logits[0].argmax(-1).tolist()
    s, e = [], None
    for y in t:
        if y != e and not voc[y].startswith('<'): s.append(voc[y])
        e = y
    return ' '.join(s)
o, L = {}, []
for t in SZ:
    s = silero(at(tiszta(t)))
    a = m.apply_tts(text=s, speaker='ru_oksana', sample_rate=SR).cpu().numpy()
    e = np.flatnonzero(np.abs(a) > .008); a = a[max(0, e[0] - SR // 16): e[-1] + SR // 8]
    z = a[np.abs(a) > .01]; a = a * min(.1 / np.sqrt((z ** 2).mean()), .95 / np.abs(a).max())
    wavfile.write('j.wav', SR, a.astype(np.float32))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'j.wav', '-ac', '1', '-ar', '24000', '-b:a', '48k', '-map_metadata', '-1', 'j.mp3'], check=True)
    x = open('j.mp3', 'rb').read(); o[t] = base64.b64encode(x).decode()
    L.append(f'{t} | {s} | {fon(R.get(t))} | {fon(x)} | {len(a)/SR:.2f}')
os.makedirs('ki', exist_ok=True)
json.dump(o, open('ki/javit.json', 'w'), ensure_ascii=False); open('ki/javit.txt', 'w').write('\n'.join(L))
