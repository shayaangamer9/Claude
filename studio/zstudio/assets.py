"""Downloads free assets: Microsoft Rocketbox avatars (MIT), Poly Haven HDRIs (CC0), Kokoro voices (Apache-2.0)."""
import os,subprocess,urllib.request
ROOT=os.environ.get('ZS_ASSETS','/content/zs_assets')
def sh(c):subprocess.run(c,shell=True,check=True)
def rocketbox(avatars):
    d=ROOT+'/Rocketbox'
    if not os.path.isdir(d):sh(f'git clone -q --depth 1 --filter=blob:none --sparse https://github.com/microsoft/Microsoft-Rocketbox {d}')
    paths=' '.join(f'Assets/Avatars/{k}/{a}' for k,a in avatars)
    sh(f'cd {d} && git sparse-checkout add {paths}');return d+'/Assets/Avatars'
def hdri(names):
    d=ROOT+'/HDRI'
    if not os.path.isdir(d):sh(f'GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 --filter=blob:none --sparse https://github.com/zuujis-cc0/polyhaven-hdris-streets-and-town-2 {d}')
    sh(f'cd {d} && git sparse-checkout add '+' '.join(names));return d
def kokoro():
    d=ROOT+'/kokoro';os.makedirs(d,exist_ok=True)
    for f,u in (('kokoro.onnx','https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx'),('voices.bin','https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin')):
        if not os.path.exists(d+'/'+f):urllib.request.urlretrieve(u,d+'/'+f)
    return d
def blender(version='4.2.3'):
    d=ROOT+'/blender';exe=d+'/blender'
    if not os.path.exists(exe):
        os.makedirs(d,exist_ok=True);sh(f'cd {ROOT} && wget -q https://download.blender.org/release/Blender{version[:3]}/blender-{version}-linux-x64.tar.xz -O b.tar.xz && tar xf b.tar.xz -C {d} --strip-components=1')
    return exe
