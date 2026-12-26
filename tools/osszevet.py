"""Kísérlet: hangsúlytalan о eredeti és átírt alakja, beszédfelismerővel és formánsokkal."""
import json, os, random, re, sys, difflib
import numpy as np, torch
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
sys.path.insert(0, 'tools')
from szoveg import silero, szovegek
os.makedirs('ki', exist_ok=True); torch.set_num_threads(4)
m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
wh = WhisperModel('small', device='cpu', compute_type='int8')
norm = lambda x: re.sub('[^а-я ]', '', x.lower().replace('ё', 'е')).strip()
def form(x):
    x = np.append(x[0], x[1:] - .95 * x[:-1]) * np.hamming(len(x)); p = 12
    r = np.correlate(x, x, 'full')[len(x)-1:len(x)+p]; R = np.array([[r[abs(i-j)] for j in range(p)] for i in range(p)])
    z = np.roots(np.r_[1, -np.linalg.solve(R + np.eye(p) * r[0] * 1e-6, r[1:])]); z = z[z.imag > .01]
    f = np.angle(z) * 5000 / np.pi; b = -np.log(abs(z)) * 10000 / np.pi; f = sorted(f[(b < 500) & (f > 250)])
    return [int(v) for v in f[:2]] if len(f) > 1 else None
def elso(a):
    a = resample_poly(a, 5, 24); N = 250; e = np.array([np.sqrt((a[i:i+N]**2).mean()) for i in range(0, len(a)-N, 50)])
    for i in range(2, len(e)-2):
        if e[i] > .35 * e.max() and e[i] == e[max(0, i-5):i+6].max(): return form(a[i*50:i*50+N])
T, _ = szovegek(); W = json.load(open('words.json'))
szavak = [w[0] for w in W if ' ' not in w[0] and silero(T[w[0]]) != silero(T[w[0]], True)]
random.seed(2); szavak = ["дома'", "окно'"] + random.sample(szavak, 230); ki = []
for s in szavak:
    sor = {'szo': s, 'atirva': silero(T[s], True)}
    for hang, h in (('ru_oksana', 'o'),):
        for v in (0, 1):
            a = m.apply_tts(text=silero(T[s], bool(v)), speaker=hang, sample_rate=48000).cpu().numpy()
            t = ''.join(x.text for x in wh.transcribe(resample_poly(a, 1, 3).astype(np.float32), language='ru', beam_size=1)[0]).strip()
            sor[f'{h}{v}'] = [t, round(difflib.SequenceMatcher(None, norm(s), norm(t)).ratio(), 2), elso(a)]
    ki.append(sor)
json.dump(ki, open('ki/osszevet.json', 'w'), ensure_ascii=False)
