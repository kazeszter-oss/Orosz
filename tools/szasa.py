import os, subprocess, sys
import numpy as np, torch
from scipy.io import wavfile
sys.path.insert(0, 'tools')
from szoveg import silero
SR = 48000; os.makedirs('ki', exist_ok=True)
m, *_ = torch.hub.load('snakers4/silero-models:master', 'silero_tts', language='ru', speaker='v5_cis_base', trust_repo=True, skip_validation=True)
s = silero("Приве'т! Меня' зову'т Са'ша!")
a = m.apply_tts(text=s, speaker='ru_oksana', sample_rate=SR).cpu().numpy()
e = np.flatnonzero(np.abs(a) > .008); a = a[max(0, e[0] - SR // 16): e[-1] + SR // 8]
z = a[np.abs(a) > .01]; a = a * min(.1 / np.sqrt((z ** 2).mean()), .95 / np.abs(a).max())
wavfile.write('x.wav', SR, a.astype(np.float32))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'x.wav', '-ac', '1', '-ar', '24000', '-b:a', '48k', '-map_metadata', '-1', 'ki/szasa.mp3'], check=True)
from faster_whisper import WhisperModel
r = ' '.join(x.text for x in WhisperModel('small', device='cpu', compute_type='int8').transcribe('ki/szasa.mp3', language='ru')[0])
open('ki/szasa.txt', 'w').write(f'{s}\n{r}\n{len(a)/SR:.2f}')
