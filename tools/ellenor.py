"""Mintán visszahallgatja a kész csomagot beszédfelismerővel."""
import difflib, io, json, random, re, struct
from faster_whisper import WhisperModel
b = open('ki/hangok.ohp', 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; idx = json.loads(b[8:8+n])
w = WhisperModel('small', device='cpu', compute_type='int8')
norm = lambda x: re.sub('[^а-я ]', '', x.lower().replace('ё', 'е').replace('-', ' ')).strip()
random.seed(1); napl = json.load(open('ki/naplo.json')); napl['felismeres'] = {}
for nev, felt, db in (('mondat', lambda k: len(k.split()) >= 3, 250), ('szo', lambda k: ' ' not in k and len(k) > 4, 150)):
    r = []
    for k in random.sample([k for k in idx if felt(k)], db):
        o, l = idx[k]; h = ''.join(x.text for x in w.transcribe(io.BytesIO(b[8+n+o:8+n+o+l]), language='ru', beam_size=1)[0])
        r.append((round(difflib.SequenceMatcher(None, norm(k), norm(h)).ratio(), 2), k, h.strip()))
    r.sort(); napl['felismeres'][nev] = {'atlag': round(sum(x[0] for x in r) / db, 3), 'pontos': sum(x[0] == 1 for x in r), 'minta': db, 'legrosszabb': r[:15]}
json.dump(napl, open('ki/naplo.json', 'w'), ensure_ascii=False, indent=1)
