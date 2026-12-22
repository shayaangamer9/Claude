"""Build per-frame animation curves: visemes + emotion blendshapes + blinks + head/body motion."""
import numpy as np
from .visemes import V
EMO={ # ARKit / FACS-style shape keys on the Rocketbox facial rig
 'neutral':{},
 'happy':{'AK_44_MouthSmileLeft':.6,'AK_45_MouthSmileRight':.6,'AK_07_CheekSquintLeft':.35,'AK_08_CheekSquintRight':.35,'AK_04_BrowOuterUpLeft':.15,'AK_05_BrowOuterUpRight':.15},
 'excited':{'AK_44_MouthSmileLeft':.8,'AK_45_MouthSmileRight':.8,'AK_03_BrowInnerUp':.5,'AK_21_EyeWideLeft':.4,'AK_22_EyeWideRight':.4,'AK_07_CheekSquintLeft':.3,'AK_08_CheekSquintRight':.3},
 'surprised':{'AK_03_BrowInnerUp':.9,'AK_04_BrowOuterUpLeft':.8,'AK_05_BrowOuterUpRight':.8,'AK_21_EyeWideLeft':.8,'AK_22_EyeWideRight':.8},
 'sad':{'AK_03_BrowInnerUp':.7,'AK_30_MouthFrownLeft':.6,'AK_31_MouthFrownRight':.6,'AK_11_EyeLookDownLeft':.3,'AK_12_EyeLookDownRight':.3},
 'angry':{'AK_01_BrowDownLeft':.9,'AK_02_BrowDownRight':.9,'AK_50_NoseSneerLeft':.4,'AK_51_NoseSneerRight':.4,'AK_36_MouthPressLeft':.4,'AK_37_MouthPressRight':.4,'AK_19_EyeSquintLeft':.4,'AK_20_EyeSquintRight':.4},
 'thinking':{'AK_01_BrowDownLeft':.3,'AK_05_BrowOuterUpRight':.5,'AK_17_EyeLookUpLeft':.4,'AK_18_EyeLookUpRight':.4,'AK_33_MouthLeft':.3},
 'serious':{'AK_01_BrowDownLeft':.35,'AK_02_BrowDownRight':.35,'AK_36_MouthPressLeft':.2,'AK_37_MouthPressRight':.2},
}
def blinks(n,fps,seed):
    r=np.random.default_rng(seed);b=np.zeros(n,np.float32);t=r.uniform(0.8,2.5)
    while t*fps<n:
        f=int(t*fps)
        for k,w in enumerate((0.5,1.0,0.5)):
            if f+k<n:b[f+k]=max(b[f+k],w)
        t+=r.uniform(2.0,5.0)
    return b
def smoothstep(x):return x*x*(3-2*x)
def build(n,fps,seed,timeline,visemeM=None,env=None,jaw_gain=0.9):
    """timeline: list of (frame_start, emotion) sorted. Returns dict: shapes{name:array[n]}, head[n,3] radians, spine[n,3]."""
    sh={}
    def add(k,arr):sh[k]=np.clip(sh.get(k,0)+arr,0,1)
    cur=np.zeros(n)
    emo_names=set()
    for _,e in timeline:emo_names|=set(EMO.get(e,{}))
    for k in emo_names:
        w=np.zeros(n);tl=timeline+[(n,timeline[-1][1])]
        for (f0,e),(f1,e2) in zip(tl[:-1],tl[1:]):
            w[f0:f1]=EMO.get(e,{}).get(k,0)
        # ease transitions (~0.25 s)
        K=max(1,int(fps*0.25));ker=np.ones(K)/K;w=np.convolve(np.pad(w,(K,K),mode='edge'),ker,mode='same')[K:-K];add(k,w)
    if visemeM is not None:
        keys=list(V);M=visemeM[:n]
        if len(M)<n:M=np.vstack([M,np.zeros((n-len(M),15),np.float32)])
        for i,kname in enumerate(keys):
            if kname!='sil':add(V[kname],M[:,i])
        if env is not None:
            e=np.clip(np.pad(env,(0,max(0,n-len(env))))[:n],0,1);add('AK_25_JawOpen',e*0.18*jaw_gain)
    b=blinks(n,fps,seed);add('AK_09_EyeBlinkLeft',b);add('AK_10_EyeBlinkRight',b)
    t=np.arange(n)/fps;r=np.random.default_rng(seed+1);ph=r.uniform(0,6.28,4)
    e=np.zeros(n) if env is None else np.clip(np.pad(env,(0,max(0,n-len(env))))[:n],0,1)
    head=np.stack([np.sin(t*0.9+ph[0])*0.02+e*np.sin(t*5.5)*0.03, np.sin(t*0.6+ph[1])*0.03, np.sin(t*0.5+ph[2])*0.04+e*np.sin(t*3.1)*0.03],1)
    spine=np.stack([np.sin(t*1.1+ph[3])*0.01,np.zeros(n),np.sin(t*0.4)*0.01],1)
    return {'shapes':{k:v.astype(float).round(3).tolist() for k,v in sh.items()},'head':head.round(4).tolist(),'spine':spine.round(4).tolist()}
