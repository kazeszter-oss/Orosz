# A heti olvasmányok hangja: tools/heti-lista.json ([hét, szöveg]) → ki/heti/NN.json ({szöveg: base64 mp3}); ki/heti.txt: beszédfelismerős ellenőrzés.
import os, re, subprocess, sys, json, base64
import numpy as np, torch
from scipy.io import wavfile
from scipy.signal import resample_poly
sys.path.insert(0, 'tools')
from szoveg import silero
SZ = json.load(open('tools/heti-lista.json', encoding='utf-8'))
SR = 48000; os.makedirs('ki/heti', exist_ok=True)
torch.manual_seed(7)
m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
from faster_whisper import WhisperModel
W = WhisperModel('small', device='cpu', compute_type='int8')
LAT = {'limonádé': "ли'монадэ", 'torta': "то'рта", 'szalámi': "са'лами"}
def tiszta(t):
    for a, b in LAT.items(): t = t.replace(a, b)
    t = re.sub('[«»„“”"]', '', t).replace('…', '...')
    t = re.sub(r'([,.!?:]) – ', r'\1 ', t)
    return re.sub(r' – ', ', ', t).strip()
o, L, kesz = {}, [], {}
for h, t in SZ:
    if t not in kesz:
        s = silero(tiszta(t))
        a = m.apply_tts(text=s, speaker='ru_oksana', sample_rate=SR).cpu().numpy()
        e = np.flatnonzero(np.abs(a) > .008); a = a[max(0, e[0] - SR // 16): e[-1] + SR // 8]
        z = a[np.abs(a) > .01]; a = a * min(.1 / np.sqrt((z ** 2).mean()), .95 / np.abs(a).max())
        wavfile.write('h.wav', SR, a.astype(np.float32))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'h.wav', '-ac', '1', '-ar', '24000', '-b:a', '40k', '-map_metadata', '-1', 'h.mp3'], check=True)
        kesz[t] = base64.b64encode(open('h.mp3', 'rb').read()).decode()
        w = np.pad(resample_poly(a, 1, 3).astype(np.float32), 8000)
        L.append(f"{h} | {t} | {s} | {' '.join(x.text for x in W.transcribe(w, language='ru')[0]).strip()} | {len(a)/SR:.2f}")
    o.setdefault(h, {})[t] = kesz[t]
for h, d in o.items(): json.dump(d, open(f'ki/heti/{h}.json', 'w'), ensure_ascii=False)
open('ki/heti.txt', 'w').write('\n'.join(L))
