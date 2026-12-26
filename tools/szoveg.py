"""A tananyag minden meghallgatható szövege, és átalakításuk a Silero jelölésére.
Kulcs: a szöveg pontosan úgy, ahogy az app kéri, hangsúlyjellel (до'ма ≠ дома')."""
import json, os, re
V = 'аеёиоуыэюяАЕЁИОУЫЭЮЯ'
# Egy szótagú, a beszédben hangsúlytalan szavak: ezekre nem teszünk jelet.
GYENGE = set('и а но да не ни на по за до из от од об во со ко под над при про для без же бы ли то'.split())
SZO = r"[А-Яа-яЁё']+"
puszta = lambda s: re.sub(r"([а-яёА-ЯЁ])'", r'\1', s)

def szovegek(mappa='.'):
    W, K, B = (json.load(open(f'{mappa}/{f}.json', encoding='utf-8')) for f in ('words', 'lessons', 'basics'))
    ki, extra = {}, {}
    def add(s): ki.setdefault(re.sub(r'^[АБ]: ', '', s), 1)
    for i, k in enumerate(K):
        for w in W[i*35:i*35+35]: add(w[0])
        for d in k['d']:
            for s in d['s']: add(s[0])
        if 'n' in k: add(k['n'][0])
        for s in k['r']: add(s[0])
        for e in k['e']:  # a nyelvtani feladat megoldása, ahogy az app felolvassa
            t = re.sub(r'\[(.+?)\]', lambda m: m.group(1).split('|')[0], e[0])
            if re.search('[а-я]', t, re.I) and not re.search('[a-záéíóöőúüű]', re.sub(r'\{.*?\}', '', t), re.I): add(t)
    for r in B['r']: add(r[0])
    # A magyarázatok és táblázatok megérinthető szavai (az index.html fmt és tab2 szabályai szerint).
    def jar(x):
        if isinstance(x, str):
            for a in re.findall(r'\{(.+?)\}', x):
                if not re.search(r'^[-–]|[-–]$|→|;', a) and len(a) >= 3: extra.setdefault(a, 1)
        elif isinstance(x, list):
            for v in x: jar(v)
        elif isinstance(x, dict):
            for k, v in x.items():
                if k == 'T' and v:
                    for r in v[1:]:
                        for c in r:
                            if re.match(r"^[а-яё' ,]{3,}$", c, re.I) and not re.match(r'^(.) \1$', c, re.I): extra.setdefault(c, 1)
                jar(v)
    jar(K); jar(B)
    # Jelöletlen szavak hangsúlya a tananyag többi részéből, ha egyértelmű.
    szotar = {}
    for s in [*ki, *extra]:
        for w in re.findall(SZO, s):
            if "'" in w: szotar.setdefault(puszta(w).lower(), set()).add(w.lower())
    def potol(m):
        w = m.group(0)
        if "'" in w or 'ё' in w.lower() or sum(c in V for c in w) < 2: return w
        j = szotar.get(w.lower(), ())
        if len(j) != 1: return w
        i = next(iter(j)).index("'"); return w[:i] + "'" + w[i:]
    out, kimarad = {}, []
    for s in [*ki, *(x for x in extra if x not in ki)]:
        t = re.sub('[{}]', '', s); t = re.sub(r' */ *', ', ', re.sub(r'\.\.\.', '', re.sub(SZO, potol, t))).strip(' ,')
        rossz = re.search('[A-Za-zÀ-ÿőűŐŰ0-9_\\[\\]|+=/<>*]', t) or not re.search(f'[{V}]', t) or \
            any(not any(c in V for c in w) and w.lower() not in ('в', 'к', 'с', 'ж', 'б') for w in re.findall(SZO, t)) or \
            re.fullmatch(r"[а-яё]([ ,–-]+[а-яё])+", t)
        if rossz and s not in ki: kimarad.append(s)
        else: out[s] = t
    return out, kimarad

# Kiejtés szerinti átírás ott, ahol a modell mérve nem hasonítja a hangokat (vokszál helyett vogzál).
KIEJT = [('экза', 'эгза'), ('вокза', 'вогза'), ('рюкза', 'рюгза'), ('футбо', 'фудбо'), ('баскетбо', 'баскедбо'), ('спортза', 'спордза'),
         ('анекдо', 'анегдо'), ("та'кже", "та'гже"), ("про'сьб", "про'зьб"), ("сде'л", "зде'л"), ("ску'чно", "ску'шно"), ("лёгк", "лёхк"), ("легко'", "лехко'")]
# Szavanként mért javítások: ahol a modell nem gyengítette a hangsúlytalan о/е/я hangot (вода' → вада', язы'к → езы'к).
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kiejtes.json'), encoding='utf-8') as f: GYENGUL = json.load(f)
def gyengit(m):
    w = m.group(0); b = GYENGUL.get(w.lower())
    return w if not b else b if w[0].islower() else b[0].upper() + b[1:]

def kiejtes(s):
    for a, b in KIEJT:
        s = re.sub(r"(?<![а-яёА-ЯЁ'])" + a, lambda m: b if m.group(0)[0].islower() else b[0].upper() + b[1:], s, flags=re.I)
    # Elöljárók a következő szó első hangja szerint: з бра'том, од до'ма, ф саду'.
    for a, b, k in (('с', 'з', 'бдгзж'), ('от', 'од', 'бдгзж'), ('в', 'ф', 'пткфсшчцщх')):
        s = re.sub(rf"(?<![а-яёА-ЯЁ']){a} (?=[{k}])", lambda m: (b if m.group(0)[0].islower() else b[0].upper() + b[1:]) + ' ', s, flags=re.I)
    return s

def silero(s):
    s = re.sub(SZO, gyengit, kiejtes(s))
    egyedul = len(re.findall(r'[А-Яа-яЁё]+', s.replace("'", ''))) == 1
    def szo(m):
        w = m.group(0)
        if "'" in w: w = re.sub(rf"([{V}])'", r'+\1', w).replace("'", '')
        else:
            mgh = [i for i, c in enumerate(w) if c in V]
            jo = [i for i in mgh if w[i] in 'ёЁ']
            if not jo and len(mgh) == 1 and (egyedul or w.lower() not in GYENGE): jo = mgh
            if jo: w = w[:jo[0]] + '+' + w[jo[0]:]
        return w
    t = re.sub(SZO, szo, s).strip()
    return t if t[-1] in '.!?…' else t + '.'
