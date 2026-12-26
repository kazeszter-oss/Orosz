"""A tananyag felolvasandó szövegei és átalakításuk a Silero hangsúlyjelölésére."""
import json, re
V = 'аеёиоуыэюяАЕЁИОУЫЭЮЯ'
# Egy szótagú, a beszédben hangsúlytalan szavak: ezekre nem teszünk jelet.
GYENGE = set('и а но да не ни на по за до из от об во со ко под над при про для без же бы ли то'.split())

def szovegek(mappa='.'):
    W, K, B = (json.load(open(f'{mappa}/{f}.json', encoding='utf-8')) for f in ('words', 'lessons', 'basics'))
    ki = {}
    def add(s):
        s = re.sub(r'^[АБ]: ', '', s).strip()
        k = re.sub(r"([а-яёА-ЯЁ])'", r'\1', s).strip()
        if k: ki.setdefault(k, s)
    for i, k in enumerate(K):
        for w in W[i*35:i*35+35]: add(w[0])
        for d in k['d']:
            for s in d['s']: add(s[0])
        if 'n' in k: add(k['n'][0])
        for s in k['r']: add(s[0])
    for r in B['r']: add(r[0])
    return ki  # {az app kulcsa (jel nélkül): hangsúlyjeles szöveg}

def silero(s):
    egyedul = len(re.findall(r'[А-Яа-яЁё]+', s.replace("'", ''))) == 1
    def szo(m):
        w = m.group(0)
        if "'" in w: return re.sub(rf"([{V}])'", r'+\1', w).replace("'", '')
        mgh = [i for i, c in enumerate(w) if c in V]
        jo = [i for i in mgh if w[i] in 'ёЁ']
        if not jo and len(mgh) == 1 and (egyedul or w.lower() not in GYENGE): jo = mgh
        return w[:jo[0]] + '+' + w[jo[0]:] if jo else w
    t = re.sub(r"[А-Яа-яЁё']+", szo, s).strip()
    return t if t[-1] in '.!?…' else t + '.'
