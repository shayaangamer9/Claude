"""Text to speech with Kokoro (open source, Apache-2.0). Runs on CPU, no GPU needed."""
import os,re,numpy as np,soundfile as sf
_K=None
def _kokoro(model_dir):
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K=Kokoro(os.path.join(model_dir,'kokoro.onnx'),os.path.join(model_dir,'voices.bin'))
    return _K
def split_sentences(t):
    p=re.split(r'(?<=[.!?])\s+',t.strip());return [x for x in p if x]
def speak(text,voice,model_dir,speed=1.0,gap=0.18):
    """Returns (audio float32 mono, sr, spans) where spans=[(sentence,start_s,end_s)] with exact timings."""
    k=_kokoro(model_dir);parts=[];spans=[];t=0.0;sr=24000
    for s in split_sentences(text):
        a,sr=k.create(s,voice=voice,speed=speed,lang='en-us')
        nz=np.where(np.abs(a)>0.01)[0]
        if len(nz):a=a[max(0,nz[0]-int(sr*0.02)):nz[-1]+int(sr*0.04)]
        d=len(a)/sr;spans.append((s,t,t+d));parts.append(a.astype(np.float32));parts.append(np.zeros(int(sr*gap),np.float32));t+=d+gap
    return np.concatenate(parts),sr,spans
