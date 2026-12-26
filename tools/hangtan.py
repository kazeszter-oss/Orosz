"""Kiejtési szabályok ellenőrzése a kész csomagon: hangonkénti (IPA) felismerés."""
import json, os, re, struct, subprocess, sys
import numpy as np
SZ = {  # szabály: (minta a jel nélküli szóra, ennyi szó)
 'szovegi zongetlenedes': (r'^\w+[бвдзжг]$', 60),
 'zongetlenedes msh elott': (r'[бвдзжг]ь?[пткфсшчцщх]', 60),
 'zongesedes': (r'[пткфсшч]ь?[бдгзж]', 40),
 'что/чн': (r'^что|чтобы|^конечно$|скучно|нарочно|яичниц', 12),
 'ого/его=v': (r'(ого|его)$|сегодня|итого', 40),
 'тся/ться=ca': (r'ть?ся$', 40),
 'nema msh': (r'солнц|сердц|здравств|чувств|праздн|поздн|звёздн|лестн|честн|грустн|известн|счастлив|местн|устн', 30),
 'сч/зч/жч=ш': (r'сч|зч|жч', 20),
 'гк=хк': (r'гк|гч', 10),
 'жи/ши/це': (r'[жшц][ие]', 40),
 'е/я hangsulytalan=i': (r'^[бвгдзклмнпрст][ея][бвгдзклмнпрст]', 40)}
def lista(idx):
    ki = {}
    for nev, (m, db) in SZ.items():
        r = [k for k in idx if ' ' not in k and re.fullmatch(r"[а-яёА-ЯЁ'-]+", k) and "'" in k or ' ' not in k and re.fullmatch('[а-яёА-ЯЁ]+', k)]
        r = [k for k in r if re.search(m, k.replace("'", '').lower())]
        if nev.startswith('е/я'): r = [k for k in r if len(k) > 1 and k[2] != "'"]
        ki[nev] = r[:: max(1, len(r) // db)][:db]
    return ki
if __name__ == '__main__':
    b = open('ki/hangok.ohp', 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; idx = json.loads(b[8:8+n])
    L = lista(idx)
    if '--lista' in sys.argv: print({k: (len(v), v[:9]) for k, v in L.items()}); sys.exit()
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2ForCTC
    N = 'facebook/wav2vec2-lv-60-espeak-cv-ft'
    m = Wav2Vec2ForCTC.from_pretrained(N).eval(); voc = {v: k for k, v in json.load(open(hf_hub_download(N, 'vocab.json'))).items()}
    ki, tar = {}, {}
    for nev, r in L.items():
        for k in r:
            if k not in tar:
                o, l = idx[k]
                a = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', '-', '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], input=b[8+n+o:8+n+o+l], capture_output=True, check=True).stdout, np.float32)
                a = np.pad(a, 3200); a = (a - a.mean()) / (a.std() + 1e-7)
                with torch.no_grad(): t = m(torch.tensor(a[None])).logits[0].argmax(-1).tolist()
                s, e = [], None
                for x in t:
                    if x != e and not voc[x].startswith('<'): s.append(voc[x])
                    e = x
                tar[k] = ' '.join(s)
            ki.setdefault(nev, {})[k] = tar[k]
    json.dump(ki, open('ki/hangtan.json', 'w'), ensure_ascii=False, indent=0)
