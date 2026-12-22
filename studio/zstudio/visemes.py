"""Text + audio -> per-frame viseme weights (Oculus 15-viseme set, present on Rocketbox facial avatars).
Timing: exact sentence spans from TTS, letters spread across the speaking part of each sentence, scaled by the real audio energy."""
import re,numpy as np
V={'sil':'AA_VI_00_Sil','PP':'AA_VI_01_PP','FF':'AA_VI_02_FF','TH':'AA_VI_03_TH','DD':'AA_VI_04_DD','kk':'AA_VI_05_KK','CH':'AA_VI_06_CH','SS':'AA_VI_07_SS','nn':'AA_VI_08_nn','RR':'AA_VI_09_RR','aa':'AA_VI_10_aa','E':'AA_VI_11_E','I':'AA_VI_12_I','O':'AA_VI_13_O','U':'AA_VI_14_U'}
DIG=[('th','TH'),('ch','CH'),('sh','CH'),('ph','FF'),('wh','U'),('ee','I'),('oo','U'),('ou','O'),('ea','E'),('ai','E'),('ay','E')]
SING={'a':'aa','e':'E','i':'I','o':'O','u':'U','y':'I','b':'PP','p':'PP','m':'PP','f':'FF','v':'FF','d':'DD','t':'DD','l':'DD','n':'nn','k':'kk','g':'kk','c':'kk','q':'kk','j':'CH','s':'SS','z':'SS','r':'RR','w':'U','x':'kk'}
def word_visemes(w):
    w=re.sub(r'[^a-z]','',w.lower());out=[];i=0
    while i<len(w):
        for d,v in DIG:
            if w.startswith(d,i):out.append(v);i+=2;break
        else:
            v=SING.get(w[i]);
            if v and not(out and out[-1]==v and v not in('aa','E','I','O','U')):out.append(v)
            i+=1
    return out or ['sil']
def envelope(a,sr,fps):
    hop=int(sr/fps);n=len(a)//hop+1;e=np.array([np.sqrt(np.mean(a[i*hop:(i+1)*hop]**2)+1e-12) if len(a[i*hop:(i+1)*hop]) else 0 for i in range(n)])
    return e/(np.percentile(e,95)+1e-9)
def track(a,sr,spans,fps,smooth=0.55):
    """Returns array [frames, 15] of viseme weights and the energy envelope."""
    env=np.clip(envelope(a,sr,fps),0,1.2);nf=len(env);M=np.zeros((nf,15),np.float32);keys=list(V)
    for text,s0,s1 in spans:
        seq=[];
        for w in text.split():seq+=word_visemes(w)+['sil']
        f0=int(s0*fps);f1=max(f0+1,int(s1*fps));n=len(seq)
        for j,v in enumerate(seq):
            c=f0+(j+0.5)*(f1-f0)/n;lo=int(np.floor(c-0.6));hi=int(np.ceil(c+0.6))
            for f in range(max(0,lo),min(nf,hi+1)):
                w=max(0.0,1-abs(f-c)/1.0)
                if v=='sil':w*=0.0
                M[f,keys.index(v)]=max(M[f,keys.index(v)],w)
    gate=np.clip((env-0.06)/0.25,0,1)[:,None];M*=gate
    for f in range(1,nf):M[f]=smooth*M[f-1]*0.0+M[f]*(1-0.0)  # no extra lag; shapes already overlap
    M=np.clip(M*np.clip(0.55+env[:,None]*0.6,0.5,1.0),0,1);return M,env
