"""A teljes hangcsomag: hangok.ohp + hangok.json (változat, méret)."""
import hashlib, json, os, re, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, torch
from scipy.io import wavfile
sys.path.insert(0, 'tools')
from szoveg import silero, szovegek
MODELL, HANG, SR = 'v5_cis_base', 'ru_oksana', 48000
torch.set_num_threads(4); os.makedirs('ki', exist_ok=True); os.makedirs('t', exist_ok=True)
m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker=MODELL, trust_repo=True, skip_validation=True)
T, kimarad = szovegek(); hibak, hossz, idx, adat, hely = {}, {}, {}, [], 0
def mp3(n):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f't/{n}.wav', '-ac', '1', '-ar', '24000', '-b:a', '48k', '-map_metadata', '-1', f't/{n}.mp3'], check=True)
kesz = []
# Egy felolvasandó szöveg egyszer készül el; több kulcs is mutathat rá.
S = {}
for k, s in T.items(): S.setdefault(silero(s).lower().rstrip('.'), (k, s, []))[2].append(k)
for n, (k, s, kk) in enumerate(S.values()):
    try:
        a = m.apply_tts(text=silero(s), speaker=HANG, sample_rate=SR).cpu().numpy()
        e = np.flatnonzero(np.abs(a) > .008)
        if not len(e): raise ValueError('néma')
        a = a[max(0, e[0] - SR // 16): e[-1] + SR // 8]
        zaj = a[np.abs(a) > .01]
        a = a * min(.1 / np.sqrt((zaj ** 2).mean()), .95 / np.abs(a).max())
        wavfile.write(f't/{n}.wav', SR, a.astype(np.float32)); kesz.append((n, kk)); hossz[k] = len(a) / SR
    except Exception as e: hibak[k] = [silero(s), repr(e)[:200]]
with ThreadPoolExecutor(4) as p: list(p.map(mp3, [n for n, _ in kesz]))
for n, k in kesz:
    b = open(f't/{n}.mp3', 'rb').read()
    for x in k: idx[x] = [hely, len(b)]
    adat.append(b); hely += len(b)
fej = json.dumps(idx, ensure_ascii=False, separators=(',', ':')).encode()
cs = b'OHP1' + struct.pack('<I', len(fej)) + fej + b''.join(adat)
open('ki/hangok.ohp', 'wb').write(cs)
json.dump({'v': hashlib.sha256(cs).hexdigest()[:10], 'n': len(idx), 'm': len(cs)}, open('ki/hangok.json', 'w'))
# Ellenőrzés: gyanús tempó. A visszahallgatást az ellenor.py végzi.
betu = lambda k: max(1, len(re.findall('[А-Яа-яЁё]', k)))
t = sorted((round(h / betu(k), 3), k) for k, h in hossz.items() if betu(k) > 4)
napl = {'db': len(idx), 'felvetel': len(kesz), 'kimarad': kimarad, 'hibak': hibak, 'gyors': t[:12], 'lassu': t[-12:], 'masodperc': round(sum(hossz.values()))}
json.dump(napl, open('ki/naplo.json', 'w'), ensure_ascii=False, indent=1)
