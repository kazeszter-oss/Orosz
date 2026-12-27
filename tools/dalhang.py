# A dalszótár (main: alak.json) szóalakjainak felvétele. Használat: dalhang.py keszit <i> <n>  |  dalhang.py ossze
# Kimenet: dalhang/<0..2047>.json {hangsúlyjeles szó: base64 ogg/opus}; a fájl száma a jel nélküli szó hash-e (az index.html dhSz-ével egyezzen).
import base64, glob, json, os, re, struct, subprocess, sys
D = 2048
norm = lambda s: s.lower().replace("'", '').replace('ё', 'е')
def hsz(s):
    h = 0
    for c in norm(s): h = (h * 31 + ord(c)) % 1000003
    return h % D
def lista():
    M = 'main/'; b = open(M + 'hangok.ohp', 'rb').read(); n = struct.unpack('<I', b[4:8])[0]
    van = set(json.loads(b[8:8+n])) | set(json.load(open(M + 'proba.json')))
    s = {}
    for e in json.load(open(M + 'alak.json')):
        for x in [e[0], *e[2].split()]:
            if x not in van: s[x] = 1
    for w in json.load(open(M + 'words.json')):
        if w[0] not in van: s[w[0]] = 1
    return sorted(s)
if sys.argv[1] == 'ossze':
    R, L = {}, []
    for f in sorted(glob.glob('reszek/**/r*.json', recursive=True)): R |= json.load(open(f))
    for f in sorted(glob.glob('reszek/**/r*.txt', recursive=True)): L += open(f).read().split('\n')
    os.makedirs('dalhang', exist_ok=True); S = [{} for _ in range(D)]
    for k in sorted(R): S[hsz(k)][k] = R[k]
    for i, x in enumerate(S): json.dump(x, open(f'dalhang/{i}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    open('dalhang.txt', 'w').write('\n'.join(x for x in L if x)); print(len(R)); sys.exit()
i, n = int(sys.argv[2]), int(sys.argv[3])
import numpy as np, torch
from scipy.io import wavfile
sys.path.insert(0, 'tools')
from szoveg import silero
CS = [("те'ннис", "тэ'ннис"), ("сви'тер", "сви'тэр"), ("пью'тер", "пью'тэр"), ("интерне'т", "интэрнэ'т"), ("при'нтер", "при'нтэр"), ("ро'утер", "ро'утэр")]
def alap(t):
    for a, b in CS: t = t.replace(a, b)
    return t
def gyenge(t):  # hangsúlytalan о → а; a hangsúly előtti я → е
    if "'" not in t: return t
    p = t.index("'") - 1; o = []
    for j, c in enumerate(t):
        if j != p and c in 'оО': c = 'а' if c == 'о' else 'А'
        elif j < p and c == 'я': c = 'е'
        o.append(c)
    return ''.join(o)
SR = 48000; torch.manual_seed(7)
m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
from huggingface_hub import hf_hub_download
from transformers import Wav2Vec2ForCTC
from scipy.signal import resample_poly
N = 'facebook/wav2vec2-lv-60-espeak-cv-ft'
w = Wav2Vec2ForCTC.from_pretrained(N).eval(); voc = {v: k for k, v in json.load(open(hf_hub_download(N, 'vocab.json'))).items()}
def fon(a):
    a = np.pad(resample_poly(a, 1, 3).astype(np.float32), 3200); a = (a - a.mean()) / (a.std() + 1e-7)
    with torch.no_grad(): t = w(torch.tensor(a[None])).logits[0].argmax(-1).tolist()
    s, e = [], None
    for y in t:
        if y != e and not voc[y].startswith('<'): s.append(voc[y])
        e = y
    return s
def mond(t):
    a = m.apply_tts(text=silero(t), speaker='ru_oksana', sample_rate=SR).cpu().numpy()
    e = np.flatnonzero(np.abs(a) > .008); a = a[max(0, e[0] - SR // 16): e[-1] + SR // 8]
    z = a[np.abs(a) > .01]; return a * min(.1 / np.sqrt((z ** 2).mean()), .95 / np.abs(a).max())
O = lambda f: sum(x[0] in 'oɔ' for x in f)
os.makedirs('ki', exist_ok=True); o, L = {}, []
for t in lista()[i::n]:
    try:
        a = mond(alap(t)); f = fon(a); v = 'r'; g = gyenge(alap(t))
        var = int("о'" in t.lower())
        if g != alap(t) and (O(f) > var or 'о' not in t.replace("о'", '')):
            a2 = mond(g); f2 = fon(a2)
            if O(f2) < O(f) or O(f) <= var: a, f, v = a2, f2, 'g'
        wavfile.write('x.wav', SR, a.astype(np.float32))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'x.wav', '-ac', '1', '-ar', '24000', '-c:a', 'libopus', '-b:a', '24k', '-map_metadata', '-1', '-f', 'ogg', 'x.ogg'], check=True)
        o[t] = base64.b64encode(open('x.ogg', 'rb').read()).decode()
        L.append(f"{t} | {v} | {' '.join(f)} | {O(f)-var} | {len(a)/SR:.2f}")
    except Exception as e: L.append(f'{t} | HIBA {e!r}'[:200])
json.dump(o, open(f'ki/r{i}.json', 'w'), ensure_ascii=False); open(f'ki/r{i}.txt', 'w').write('\n'.join(L))
