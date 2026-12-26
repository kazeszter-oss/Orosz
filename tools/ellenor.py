"""Mintán visszahallgatja a kész csomagot beszédfelismerővel."""
import difflib, json, random, re, struct, subprocess
import numpy as np
from faster_whisper import WhisperModel
b = open('ki/hangok.ohp', 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; idx = json.loads(b[8:8+n])
pcm = lambda x: np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', '-', '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], input=x, capture_output=True, check=True).stdout, np.float32)
w = WhisperModel('small', device='cpu', compute_type='int8')
norm = lambda x: re.sub('[^а-я ]', '', x.lower().replace('ё', 'е').replace('-', ' ')).strip()
norm0 = norm; norm = lambda x: norm0(x.replace("'", ''))
random.seed(1); napl = json.load(open('ki/naplo.json')); napl['felismeres'] = {}
for nev, felt, db in (('mondat', lambda k: len(k.split()) >= 3, 250), ('szo', lambda k: ' ' not in k and len(k) > 4 and '/' not in k, 150)):
    r = []
    for k in random.sample([k for k in idx if felt(k)], db):
        o, l = idx[k]; h = ''.join(x.text for x in w.transcribe(pcm(b[8+n+o:8+n+o+l]), language='ru', beam_size=1)[0])
        r.append((round(difflib.SequenceMatcher(None, norm(k), norm(h)).ratio(), 2), k, h.strip()))
    r.sort(); napl['felismeres'][nev] = {'atlag': round(sum(x[0] for x in r) / db, 3), 'pontos': sum(x[0] == 1 for x in r), 'minta': db, 'legrosszabb': r[:15]}
json.dump(napl, open('ki/naplo.json', 'w'), ensure_ascii=False, indent=1)
