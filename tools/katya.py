# Néhány külön felvétel készítése: a SZ lista szövegeiből ki/proba.json lesz ({szöveg: base64 mp3}), a ki/proba.txt pedig a beszédfelismerős ellenőrzés.
import os, subprocess, sys, json, base64
import numpy as np, torch
from scipy.io import wavfile
from scipy.signal import resample_poly
sys.path.insert(0, 'tools')
from szoveg import silero
SZ = "а'том мак кака'о ка'рма мото'р арома'т анана'с карава'н капита'н пира'т па'ника до'ктор лимона'д бамбу'к леге'нда ту'ндра шеф зе'бра жарго'н пи'цца капучи'но балала'йка я'хта эспре'ссо маникю'р шампу'нь".split()
SR = 48000; os.makedirs('ki', exist_ok=True)
m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
from faster_whisper import WhisperModel
W = WhisperModel('small', device='cpu', compute_type='int8')
o, L = {}, []
for t in SZ:
    s = silero(t)
    a = m.apply_tts(text=s, speaker='ru_oksana', sample_rate=SR).cpu().numpy()
    e = np.flatnonzero(np.abs(a) > .008); a = a[max(0, e[0] - SR // 16): e[-1] + SR // 8]
    z = a[np.abs(a) > .01]; a = a * min(.1 / np.sqrt((z ** 2).mean()), .95 / np.abs(a).max())
    wavfile.write('x.wav', SR, a.astype(np.float32))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'x.wav', '-ac', '1', '-ar', '24000', '-b:a', '48k', '-map_metadata', '-1', 'x.mp3'], check=True)
    o[t] = base64.b64encode(open('x.mp3', 'rb').read()).decode()
    w = np.pad(resample_poly(a, 1, 3).astype(np.float32), 8000)
    L.append(f"{t} | {s} | {' '.join(x.text for x in W.transcribe(w, language='ru')[0]).strip()} | {len(a)/SR:.2f}")
json.dump(o, open('ki/proba.json', 'w'), ensure_ascii=False)
open('ki/proba.txt', 'w').write('\n'.join(L))
