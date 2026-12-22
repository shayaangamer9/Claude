"""Orchestrator: project.json -> MP4.  python -m zstudio.run project.json --out out [--draft] [--cpu]"""
import argparse,json,os,sys,glob,shutil,subprocess,numpy as np,soundfile as sf
from . import tts,visemes,anim,assemble
def find_avatar(av_dir,name):
    for k in('Adults','Professions','Children'):
        p=f'{av_dir}/{k}/{name}'
        if os.path.isdir(p):return p
    raise SystemExit('avatar not found: '+name)
# third value = facing yaw in degrees (0 = toward +X/right, 180 = toward -X/left, -90 = toward the camera)
DEFAULT_POS={1:[(0,0,-90)],2:[(-0.9,0,-30),(0.9,0,-150)],3:[(-1.5,0,-40),(0,0.4,-90),(1.5,0,-140)],4:[(-2.1,0,-45),(-0.7,0.3,-75),(0.7,0.3,-105),(2.1,0,-135)]}
def auto_cut(i,line,n):
    if n==1:return 'medium' if i%2 else 'close'
    return 'two' if i%3==0 else ('close' if i%3==1 else 'medium')
def build_scene(P,si,sc,cfg,work):
    fps=P.get('fps',24);cast=P['cast'];names=list(cast)
    who=sc.get('chars') or sorted({l['who'] for l in sc['lines']},key=names.index)
    pos=sc.get('placement') or {n:list(DEFAULT_POS[min(len(who),4)][i]) for i,n in enumerate(who)}
    lines=sc['lines'];t=float(sc.get('lead',0.5));tracks={n:[] for n in who};cuts=[];srt=[];all_audio=[];offs=[]
    sr0=24000;dlg=[]
    for i,l in enumerate(lines):
        a,sr,spans=tts.speak(l['text'],cast[l['who']]['voice'],cfg['kokoro'],speed=cast[l['who']].get('speed',1.0))
        offs.append((t,a,sr,spans,l));cuts.append({'f0':int(t*fps),'kind':l.get('shot') or auto_cut(i,l,len(who)),'who':l['who']})
        srt.append((t,t+len(a)/sr,f"{l['who']}: {l['text']}"));t+=len(a)/sr+sc.get('pause',0.35)
    total_s=t+sc.get('tail',0.6);nf=int(total_s*fps)+1
    cuts[0]['f0']=0
    wav=np.zeros(int(total_s*sr0)+sr0,np.float32)
    seeds={n:abs(hash(n))%1000 for n in who}
    arrs={n:{'M':np.zeros((nf,15),np.float32),'env':np.zeros(nf,np.float32),'emo':[(0,'neutral')]} for n in who}
    for (t0,a,sr,spans,l) in offs:
        f0=int(t0*fps);M,env=visemes.track(a,sr,spans,fps);k=min(len(M),nf-f0)
        arrs[l['who']]['M'][f0:f0+k]=M[:k];arrs[l['who']]['env'][f0:f0+k]=env[:k]
        arrs[l['who']]['emo'].append((f0,l.get('emotion','neutral')))
        for n,e in (l.get('react') or {}).items():
            if n in arrs:arrs[n]['emo'].append((f0,e))
        end=f0+int((len(a)/sr)*fps)
        for n in who:
            if n!=l['who'] and n not in (l.get('react') or {}):arrs[n]['emo'].append((f0,'neutral'))
        wav[int(t0*sr0):int(t0*sr0)+len(a)]+=a if sr==sr0 else a[:len(a)]
    chars=[]
    for n in who:
        em=sorted(arrs[n]['emo'],key=lambda x:x[0]);ded=[];
        for f,e in em:
            if ded and ded[-1][0]==f:ded[-1]=(f,e)
            else:ded.append((f,e))
        an=anim.build(nf,fps,seeds[n],ded,arrs[n]['M'],arrs[n]['env'])
        chars.append({'name':n,'dir':find_avatar(cfg['avatars'],cast[n]['avatar']),'pos':pos[n],'anim':an})
    sdir=f'{work}/scene{si:02d}';os.makedirs(sdir,exist_ok=True)
    hd=f"{cfg['hdri']}/{sc['hdri']}/{sc['hdri']}_{cfg.get('hdri_res','2k')}.hdr"
    sj={'fps':fps,'hdri':hd,'hdri_rot':sc.get('rot',0),'chars':chars,'cuts':cuts,'frames':nf,'key':sc.get('key',120),'rim':sc.get('rim',90),'fstop':sc.get('fstop',2.8)}
    json.dump(sj,open(f'{sdir}/scene.json','w'))
    sf.write(f'{sdir}/dialogue.wav',wav[:int(total_s*sr0)],sr0)
    return sdir,srt,nf
def main():
    ap=argparse.ArgumentParser();ap.add_argument('project');ap.add_argument('--out',default='out');ap.add_argument('--draft',action='store_true');ap.add_argument('--cpu',action='store_true')
    ap.add_argument('--blender',default='');ap.add_argument('--pyrender',default='');ap.add_argument('--assets',default='');ap.add_argument('--only-scene',type=int,default=-1)
    a=ap.parse_args();P=json.load(open(a.project));P['fps']=12 if a.draft else P.get('fps',24);fps=P['fps']
    cfg=json.load(open(a.assets)) if a.assets else {}
    res=(640,360) if a.draft else tuple(P.get('res',[1280,720]));samples=8 if a.draft else P.get('samples',32)
    work=a.out;os.makedirs(work,exist_ok=True);parts=[];srt_all=[];t_off=0.0
    runner=[a.blender,'-b','-P'] if a.blender else [a.pyrender or sys.executable]
    for si,sc in enumerate(P['scenes']):
        if a.only_scene>=0 and si!=a.only_scene:continue
        sdir,srt,nf=build_scene(P,si,sc,cfg,work)
        rs=os.path.join(os.path.dirname(__file__),'render_blender.py')
        cmd=runner+[rs,'--',sdir+'/scene.json',sdir+'/frames',str(samples),str(res[0]),str(res[1]),'cpu' if a.cpu else 'gpu']
        print('RENDER',si,nf,'frames',flush=True);subprocess.run(cmd,check=True)
        v=f'{sdir}/scene.mp4';assemble.scene_video(sdir+'/frames',fps,sdir+'/dialogue.wav',v);parts.append(v)
        srt_all+= [(x+t_off,y+t_off,z) for x,y,z in srt];t_off+=nf/fps
    srtp=f'{work}/subs.srt';assemble.srt_from_lines(srt_all,srtp)
    final=f'{work}/{P.get("title","video").replace(" ","_")}.mp4'
    assemble.concat(parts,final,w=res[0] if a.draft else 1920,h=res[1] if a.draft else 1080,music=P.get('music'),srt=srtp if P.get('captions',True) else None)
    print('FINAL',final)
if __name__=='__main__':main()
