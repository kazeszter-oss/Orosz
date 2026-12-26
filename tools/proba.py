"""Próbahangok: ugyanaz a rövid szöveg minden orosz hanggal."""
import json, os, subprocess, sys, traceback
import torch
from scipy.io import wavfile
sys.path.insert(0, 'tools')
from szoveg import silero
torch.set_num_threads(2); os.makedirs('ki', exist_ok=True)
P = ["приве'т", "спаси'бо", "Меня' зову'т А'нна. Я о'чень ра'да!", "В магази'не не' было хле'ба.", "Ещё что'-нибудь?"]
napl = {'szoveg': [silero(p) for p in P]}
for mid in ('v5_cis_base', 'v5_ru'):
    try:
        m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker=mid, trust_repo=True, skip_validation=True)
        hangok = [s for s in m.speakers if s != 'random' and (mid == 'v5_ru' or s.startswith('ru_'))]
        napl[mid] = {'mind': list(m.speakers), 'hossz': {}}
        for h in hangok:
            try:
                r = []
                for p in P:
                    r += [m.apply_tts(text=silero(p), speaker=h, sample_rate=48000).cpu(), torch.zeros(28800)]
                a = torch.cat(r); wavfile.write('x.wav', 48000, a.numpy())
                subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'x.wav', '-ac', '1', '-b:a', '64k', f'ki/{mid}-{h}.mp3'], check=True)
                napl[mid]['hossz'][h] = round(len(a) / 48000, 2)
            except Exception as e: napl[mid]['hossz'][h] = repr(e)[:300]
    except Exception: napl[mid] = traceback.format_exc()[-1500:]
json.dump(napl, open('ki/naplo.json', 'w'), ensure_ascii=False, indent=1)
