"""A teljes hangcsomag: hangok.ohp + hangok.json (változat, méret)."""
import hashlib, json, os, random, re, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, torch
from scipy.io import wavfile
sys.path.insert(0, 'tools')
from szoveg import silero, szovegek
MODELL, HANG, SR = 'v5_cis_base', 'ru_oksana', 48000
torch.set_num_threads(4); os.makedirs('ki', exist_ok=True); os.makedirs('t', exist_ok=True)
m, *_ = torch.hub.load('snakers4/silero-models', 'silero_tts', language='ru', speaker=MODELL, trust_repo=True)
S = szovegek(); hibak, hossz, idx, adat, hely = {}, {}, {}, [], 0
def mp3(n):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f't/{n}.wav', '-ac', '1', '-ar', '24000', '-b:a', '48k', '-map_metadata', '-1', f't/{n}.mp3'], check=True)
kesz = []
for n, (k, s) in enumerate(S.items()):
    try:
        a = m.apply_tts(text=silero(s), speaker=HANG, sample_rate=SR).cpu().numpy()
        e = np.flatnonzero(np.abs(a) > .008)
        if not len(e): raise ValueError('néma')
        a = a[max(0, e[0] - SR // 16): e[-1] + SR // 8]
        zaj = a[np.abs(a) > .01]
        a = a * min(.1 / np.sqrt((zaj ** 2).mean()), .95 / np.abs(a).max())
        wavfile.write(f't/{n}.wav', SR, a.astype(np.float32)); kesz.append((n, k)); hossz[k] = len(a) / SR
    except Exception as e: hibak[k] = [silero(s), repr(e)[:200]]
with ThreadPoolExecutor(4) as p: list(p.map(mp3, [n for n, _ in kesz]))
for n, k in kesz:
    b = open(f't/{n}.mp3', 'rb').read(); idx[k] = [hely, len(b)]; adat.append(b); hely += len(b)
fej = json.dumps(idx, ensure_ascii=False, separators=(',', ':')).encode()
cs = b'OHP1' + struct.pack('<I', len(fej)) + fej + b''.join(adat)
open('ki/hangok.ohp', 'wb').write(cs)
json.dump({'v': hashlib.sha256(cs).hexdigest()[:10], 'n': len(idx), 'm': len(cs)}, open('ki/hangok.json', 'w'))
# Ellenőrzés: gyanús tempó, és mintán visszahallgatás beszédfelismerővel.
betu = lambda k: max(1, len(re.findall('[А-Яа-яЁё]', k)))
t = sorted((round(h / betu(k), 3), k) for k, h in hossz.items() if betu(k) > 4)
napl = {'db': len(idx), 'hibak': hibak, 'gyors': t[:12], 'lassu': t[-12:], 'masodperc': round(sum(hossz.values()))}
try:
    from faster_whisper import WhisperModel
    import difflib
    w = WhisperModel('small', device='cpu', compute_type='int8')
    norm = lambda x: re.sub('[^а-я ]', '', x.lower().replace('ё', 'е')).strip()
    random.seed(1); minta = random.sample([x for x in kesz if len(x[1].split()) >= 3], 200); r = []
    for n, k in minta:
        h = ''.join(x.text for x in w.transcribe(f't/{n}.mp3', language='ru', beam_size=1)[0])
        r.append((round(difflib.SequenceMatcher(None, norm(k), norm(h)).ratio(), 2), k, h.strip()))
    r.sort(); napl['felismeres'] = {'atlag': round(sum(x[0] for x in r) / len(r), 3), 'pontos': sum(x[0] == 1 for x in r), 'minta': len(r), 'legrosszabb': r[:20]}
except Exception as e: napl['felismeres'] = repr(e)[:400]
json.dump(napl, open('ki/naplo.json', 'w'), ensure_ascii=False, indent=1)
