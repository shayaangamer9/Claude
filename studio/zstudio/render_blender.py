"""Runs INSIDE Blender (python): blender -b -P render_blender.py -- scene.json outdir samples W H device
Imports Rocketbox facial avatars, drives shape keys (lip-sync + emotions), cinematic cameras, HDRI world, renders PNG frames."""
import bpy,sys,os,json,math,glob,mathutils
A=sys.argv[sys.argv.index('--')+1:];SJ,OUT,SAMPLES,W,H,DEV=A[0],A[1],int(A[2]),int(A[3]),int(A[4]),A[5]
S=json.load(open(SJ));os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=SAMPLES;sc.cycles.use_denoising=True
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.fps=S['fps'];sc.view_settings.view_transform='Standard'
try:
    cp=bpy.context.preferences.addons['cycles'].preferences
    if DEV=='gpu':
        for t in('OPTIX','CUDA'):
            try:
                cp.compute_device_type=t;cp.get_devices();ok=False
                for d in cp.devices:
                    if d.type!='CPU':d.use=True;ok=True
                if ok:sc.cycles.device='GPU';print('DEVICE',t);break
            except Exception as e:print('dev fail',t,e)
except Exception as e:print('no cycles prefs',e)
# world (real HDRI photo)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background']
env=nt.nodes.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(S['hdri'])
mp=nt.nodes.new('ShaderNodeMapping');tc=nt.nodes.new('ShaderNodeTexCoord');mp.inputs['Rotation'].default_value[2]=math.radians(S.get('hdri_rot',0))
nt.links.new(tc.outputs['Generated'],mp.inputs[0]);nt.links.new(mp.outputs[0],env.inputs[0]);nt.links.new(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=S.get('hdri_strength',1.0)
bpy.ops.mesh.primitive_plane_add(size=80);g=bpy.context.object;g.is_shadow_catcher=True
# characters
def load(ch):
    base=ch['dir'];fb=[f for f in glob.glob(base+'/Export/*facial*.fbx')];nf=[f for f in glob.glob(base+'/Export/*.fbx') if 'facial' not in f]
    fbx=(fb or nf)[0];before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=fbx)
    new=[o for o in bpy.data.objects if o not in before]
    for m in {s.material for o in new if o.type=='MESH' for s in o.material_slots if s.material}:
        m.use_nodes=True;n2=m.node_tree;n2.nodes.clear();out=n2.nodes.new('ShaderNodeOutputMaterial');bs=n2.nodes.new('ShaderNodeBsdfPrincipled');bs.inputs['Roughness'].default_value=0.55
        key=(m.name.split('_',1)[1] if '_' in m.name else m.name).split('.')[0];f=None
        for t in sorted(os.listdir(base+'/Textures')):
            if t.endswith('color.tga') and key.split('_')[-1] in t:f=t;break
        if f:
            tx=n2.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(base+'/Textures/'+f);n2.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
            if 'opacity' in m.name:n2.links.new(tx.outputs['Alpha'],bs.inputs['Alpha'])
        n2.links.new(bs.outputs[0],out.inputs[0])
    arm=[o for o in new if o.type=='ARMATURE'][0];meshes=[o for o in new if o.type=='MESH']
    for o in new:
        if o.animation_data:o.animation_data_clear()
        if o.data is not None and getattr(o.data,'animation_data',None):o.data.animation_data_clear()
    bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='POSE')
    for b in arm.pose.bones:b.rotation_mode='XYZ'
    arm.pose.bones['Bip01 L UpperArm'].rotation_euler=(1.1,0,0);arm.pose.bones['Bip01 R UpperArm'].rotation_euler=(-1.1,0,0)
    bpy.ops.object.mode_set(mode='OBJECT')
    x,y,rz=ch['pos'];ox=arm.rotation_euler.x;arm.rotation_euler=(ox,arm.rotation_euler.y,math.radians(rz));arm.location=(x,y,0);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();zs=[];xs=[];ys=[]
    for o in meshes:
        e=o.evaluated_get(dg);me=e.to_mesh();mw=o.matrix_world
        for v in me.vertices:
            p=mw@v.co;zs.append(p.z);xs.append(p.x);ys.append(p.y)
        e.to_mesh_clear()
    arm.location=(x-(sum(xs)/len(xs)-x),y-(sum(ys)/len(ys)-y),-min(zs));bpy.context.view_layer.update()
    sk=[o for o in meshes if o.data.shape_keys];ch['arm']=arm;ch['sk']=sk[0].data.shape_keys.key_blocks if sk else None
    ch['head']=arm.pose.bones.get('Bip01 Head');ch['neck']=arm.pose.bones.get('Bip01 Neck');ch['spine']=arm.pose.bones.get('Bip01 Spine1')
    ch['jaw']=arm.pose.bones.get('Bip01 MJaw')
    dg=bpy.context.evaluated_depsgraph_get();hz=[]
    for o in meshes:
        e=o.evaluated_get(dg);me=e.to_mesh()
        hz+= [(o.matrix_world@v.co).z for v in me.vertices];e.to_mesh_clear()
    ch['top']=max(hz)
    print('LOADED',ch['name'],'shapekeys',len(ch['sk']) if ch['sk'] else 0,'height',round(ch['top'],2))
C={c['name']:c for c in S['chars']}
for c in C.values():load(c)
# light + camera
bpy.ops.object.light_add(type='AREA',location=(1.5,-3.5,2.8));kl=bpy.context.object;kl.data.energy=S.get('key',120);kl.data.size=3;kl.rotation_euler=(math.radians(60),0,math.radians(20))
bpy.ops.object.light_add(type='AREA',location=(-2.5,2.5,2.5));rl=bpy.context.object;rl.data.energy=S.get('rim',90);rl.data.size=2;rl.rotation_euler=(math.radians(120),0,math.radians(-30))
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=S.get('fstop',2.8)
foc=bpy.data.objects.new('focus',None);bpy.context.collection.objects.link(foc);cam.data.dof.focus_object=foc
def V(*a):return mathutils.Vector(a)
def shot(cut,t):
    """returns (cam loc, look target, lens). t in 0..1 within the cut for a slow push-in."""
    kind=cut['kind'];names=list(C);
    cs=[C[n] for n in names];mid=sum((V(*c['pos'][:2],0) for c in cs),V(0,0,0))/len(cs)
    push=1-0.08*t
    if kind=='close' or kind=='medium':
        c=C[cut['who']];p=V(*c['pos'][:2],0);other=[o for o in cs if o is not c]
        side=0.0
        if other:side=0.35 if other[0]['pos'][0]>c['pos'][0] else -0.35
        dist=(1.7 if kind=='close' else 2.9)*push;hz=c['top']-(0.12 if kind=='close' else 0.35)
        return V(p.x+side*0.8,p.y-dist,hz+0.02),V(p.x,p.y,hz-0.02),55 if kind=='close' else 42,V(p.x,p.y,c['top']-0.1)
    if kind=='wide':
        return V(mid.x,-8.5*push,1.5),V(mid.x,0,1.2),30,V(mid.x,0,1.5)
    return V(mid.x,-4.2*push,1.45),V(mid.x,0,1.25),32,V(mid.x,0,1.5)  # two-shot
def pose(f):
    for c in C.values():
        an=c['anim']
        if c['sk']:
            for kb in c['sk']:
                if kb.name!='Basis':kb.value=0.0
            for k,arr in an['shapes'].items():
                if k in c['sk']:c['sk'][k].value=arr[min(f,len(arr)-1)]
        elif c['jaw'] is not None:
            e=an['shapes'].get('AK_25_JawOpen',[0])[min(f,len(an['shapes'].get('AK_25_JawOpen',[0]))-1)];c['jaw'].rotation_euler=(0,0,e*0.5)
        h=an['head'][min(f,len(an['head'])-1)];s=an['spine'][min(f,len(an['spine'])-1)]
        if c['head'] is not None:c['head'].rotation_euler=(h[0],h[1],h[2])
        if c['spine'] is not None:c['spine'].rotation_euler=(s[0],s[1],s[2])
    bpy.context.view_layer.update()
cuts=S['cuts'];total=S['frames'];start=S.get('start_frame',0)
for f in range(start,total):
    cut=[c for c in cuts if c['f0']<=f][-1];nxt=[c['f0'] for c in cuts if c['f0']>f];end=nxt[0] if nxt else total
    t=(f-cut['f0'])/max(1,end-cut['f0']);loc,tg,lens,fo=shot(cut,t)
    cam.location=loc;cam.data.lens=lens;cam.rotation_euler=(tg-loc).to_track_quat('-Z','Y').to_euler();foc.location=fo
    pose(f);sc.render.filepath=os.path.join(OUT,'f_%05d.png'%f)
    if os.path.exists(sc.render.filepath):continue
    bpy.ops.render.render(write_still=True)
print('RENDER_DONE',total)
