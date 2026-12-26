"""Hangsúlytalan magánhangzók: szavanként összeveti az eredeti és a kiejtés szerinti alakot.
Futtatás: gyengul.py <rész> <részek száma>"""
import json, os, re, sys
import numpy as np
sys.path.insert(0, 'tools')
from szoveg import SZO, V, kiejtes, silero, szovegek
KI = {'радио', 'видео', 'интернет', 'интернете'}
def atir(w):
    """вода' → вада', язы'к → йизы'к, сестра' → систра', жена' → жына'."""
    p = w.replace("'", '')
    if "'" not in w or p in KI or sum(c in V for c in p) < 2: return w
    h = w.index("'") - 1; veg = re.search(r"[ое]'?го'?(ся)?$", w) if len(p) > 3 else None
    n = veg.start() if veg else len(w); o = []
    for i, c in enumerate(w):
        e = w[i-1] if i else ''
        if i == h or i >= n: o.append(c)
        elif c == 'о': o.append('а')
        elif i < h and c in 'ея':
            if not e or e in V.lower() + "'ьъ": o.append('йи')
            elif e in 'жшц': o.append('ы')
            else: o.append('и')
        elif i < h and c == 'а' and e in 'чщ': o.append('и')
        else: o.append(c)
    r = ''.join(o)
    return re.sub(r"^йиго'", "йиво'", r)
def lista():
    r = {}
    for a, bb in {"язы'к": ["изы'к", "езы'к", "йезы'к", "ейзы'к", "йизы'к.", "и'зы'к"], "языка'": ["изыка'", "езыка'", "йизыка'"], "языки'": ["изыки'", "езыки'"],
                  "Э'то мой язы'к.": ["Э'то мой изы'к.", "Э'то мой езы'к.", "Э'то мой йизы'к."], "Я люблю' э'тот язы'к.": ["Я люблю' э'тот изы'к.", "Я люблю' э'тот езы'к."],
                  "ру'сский язы'к": ["ру'сский изы'к", "ру'сский езы'к"], "январе'": ["инваре'", "енваре'"], "янва'рь": ["инва'рь", "енва'рь"], "яйцо'": ["ийцо'", "ейцо'"], "еда'": ["ида'", "йида'"],
                  "Чай горя'чий, а вода' холо'дная.": ["Чай гаря'чий, а вада' хало'дная."], "вода', во'ду": ["вада', во'ду"], "Вода'": ["Вада'"]}.items():
        for n, b in enumerate(bb): r[a + ' ' * n] = b
    return r
if __name__ == '__main__':
    L = lista()
    if '--lista' in sys.argv: print(len(L), list(L.items())[::25], [L.get(x) for x in ("вода'", "язы'к", "его'", "часы'")]); sys.exit()
    r, db = int(sys.argv[1]), int(sys.argv[2])
    import torch
    from scipy.signal import resample_poly
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2ForCTC
    os.makedirs('ki', exist_ok=True); torch.set_num_threads(4)
    t, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
    N = 'facebook/wav2vec2-lv-60-espeak-cv-ft'
    m = Wav2Vec2ForCTC.from_pretrained(N).eval(); voc = {v: k for k, v in json.load(open(hf_hub_download(N, 'vocab.json'))).items()}
    def ipa(a):
        a = np.pad(a, 3200); a = (a - a.mean()) / (a.std() + 1e-7); s, e = [], None
        with torch.no_grad(): r = m(torch.tensor(a[None].astype(np.float32))).logits[0].argmax(-1).tolist()
        for x in r:
            if x != e and not voc[x].startswith('<'): s.append(voc[x])
            e = x
        return s
    ki = {}
    for w, b in list(L.items())[r::db]:
        ki[w] = [b] + [ipa(resample_poly(t.apply_tts(text=silero(x), speaker='ru_oksana', sample_rate=48000).cpu().numpy(), 1, 3)) for x in (w, b)]
    json.dump(ki, open(f'ki/gyengul{r}.json', 'w'), ensure_ascii=False)
