"""Kísérlet: eredeti és kiejtés szerint átírt alak hangtani összevetése."""
import json, os, re, sys
import numpy as np
sys.path.insert(0, 'tools')
from szoveg import SZO, V, silero, szovegek
ZP = dict(zip('пткс', 'бдгз'))
def lista():
    """Elöljárók a következő szó első hangja előtt."""
    T, _ = szovegek(); r, db = {}, {}
    for s in T.values():
        for e, w in re.findall(r"(?<![а-яё'])([сквСКВ]|[оО]т|[иИ]з|[бБ]ез|[пП]од|[нН]ад) ([а-яёА-ЯЁ']+)", s):
            e, w = e.lower(), w.lower(); u, k = e[-1], w[0]
            if u in 'скт' and k in 'бдгзж': c = {'с': 'з', 'к': 'г', 'т': 'д'}[u]
            elif u in 'вздб' and k in 'пткфсшчцщх': c = {'в': 'ф', 'з': 'с', 'д': 'т'}.get(u, u)
            else: continue
            if db.get(e, 0) < 7 and f'{e} {w}' not in r: r[f'{e} {w}'] = f'{e[:-1]}{c} {w}'; db[e] = db.get(e, 0) + 1
    return r
if __name__ == '__main__':
    L = lista()
    if '--lista' in sys.argv: print(len(L), L); sys.exit()
    import torch
    from scipy.signal import resample_poly
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2ForCTC
    os.makedirs('ki', exist_ok=True)
    t, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
    N = 'facebook/wav2vec2-lv-60-espeak-cv-ft'
    m = Wav2Vec2ForCTC.from_pretrained(N).eval(); voc = {v: k for k, v in json.load(open(hf_hub_download(N, 'vocab.json'))).items()}
    def ipa(a):
        a = np.pad(a, 3200); a = (a - a.mean()) / (a.std() + 1e-7); s, e = [], None
        with torch.no_grad(): r = m(torch.tensor(a[None].astype(np.float32))).logits[0].argmax(-1).tolist()
        for x in r:
            if x != e and not voc[x].startswith('<'): s.append(voc[x])
            e = x
        return ''.join(s)
    def zongetlen(a):
        """A szó belsejében a leghosszabb zöngétlen szakasz, ms."""
        z = []
        for i in range(0, len(a) - 640, 80):
            w = a[i:i+640]; w = w - w.mean(); e = np.sqrt((w**2).mean())
            c = np.correlate(w, w, 'full')[639:]; k = 45 + c[45:230].argmax()
            z.append(e > .004 and c[k] / (c[0] + 1e-9) > .45)
        j = np.flatnonzero(z)
        return int(np.diff(j).max() - 1) * 5 if len(j) > 1 else None
    ki = {}
    for w, b in L.items():
        ki[w] = []
        for x in (w, b):
            a = t.apply_tts(text=silero(x), speaker='ru_oksana', sample_rate=48000).cpu().numpy()
            a = resample_poly(a, 1, 3); ki[w].append([silero(x), ipa(a), zongetlen(a)])
    json.dump(ki, open('ki/ab.json', 'w'), ensure_ascii=False)
