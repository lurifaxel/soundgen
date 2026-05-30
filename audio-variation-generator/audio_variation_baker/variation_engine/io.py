import soundfile as sf
import numpy as np

def load_wav(path):
    data, samplerate = sf.read(path)
    # Ensure it's float32 and mono for simplicity in this POC
    if len(data.shape) > 1:
        data = np.mean(data, axis=1)
    return data.astype(np.float32), samplerate

def save_wav(path, data, samplerate):
    sf.write(path, data, samplerate)
