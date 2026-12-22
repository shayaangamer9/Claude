import subprocess,os,glob,soundfile as sf,numpy as np
def run(c):subprocess.run(c,check=True)
def scene_video(frames_dir,fps,wav,out):
    run(['ffmpeg','-loglevel','error','-y','-framerate',str(fps),'-i',os.path.join(frames_dir,'f_%05d.png'),'-i',wav,'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest',out])
def concat(parts,out,w=1920,h=1080,music=None,music_vol=0.08,srt=None):
    lst=out+'.txt';open(lst,'w').write(''.join("file '%s'\n"%os.path.abspath(p) for p in parts))
    tmp=out+'.tmp.mp4';run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',lst,'-c','copy',tmp])
    vf=f'scale={w}:{h}:flags=lanczos,format=yuv420p'
    if srt:vf+=f",subtitles={srt}:force_style='FontName=Arial,FontSize=20,Bold=1,Outline=2,MarginV=40'"
    cmd=['ffmpeg','-loglevel','error','-y','-i',tmp]
    if music:cmd+=['-stream_loop','-1','-i',music,'-filter_complex',f'[1:a]volume={music_vol}[m];[0:a][m]amix=inputs=2:duration=first[a]','-map','0:v','-map','[a]']
    run(cmd+['-vf',vf,'-c:v','libx264','-preset','medium','-crf','18','-r','24','-c:a','aac','-b:a','192k','-movflags','+faststart',out]);os.remove(tmp);os.remove(lst)
def srt_from_lines(items,path):
    def ts(s):h=int(s//3600);m=int(s%3600//60);x=s%60;return '%02d:%02d:%06.3f'%(h,m,x)
    with open(path,'w') as f:
        for i,(a,b,t) in enumerate(items,1):f.write(f'{i}\n{ts(a).replace(".",",")} --> {ts(b).replace(".",",")}\n{t}\n\n')
