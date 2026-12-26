import bpy,sys,numpy as np,pickle
sys.path.insert(0,'/home/claude/work')
import rigface as rf
bpy.ops.wm.open_mainfile(filepath=sys.argv[1],use_scripts=False,load_ui=False)
mc=bpy.context.view_layer.layer_collection.children['Mandy (Link This)'].children['Model'].children['Mandy Gym Outfit']; mc.exclude=False; mc.hide_viewport=False
bpy.data.collections['Mandy Gym Outfit'].hide_viewport=False
rf.setup(); R=rf.R
NAMES=['body','hair','internals','eyeball','lashes','eyeblow','leotard','black_bands','gem','cape','boot','white','gloves','mask','dorito_neck','Top','Shorts','Glasses']
FACE=['body','internals','lashes','eyeblow','mask','eyeball']
DEC={'hair':.5,'internals':.35,'black_bands':.4,'lashes':.6}
for n in NAMES:
    o=bpy.data.objects[n]
    for m in list(o.modifiers):
        if m.type=='SOLIDIFY' and not(n=='eyeblow' and m.name=='Solidify'): o.modifiers.remove(m)
        elif m.type=='SHRINKWRAP': o.modifiers.remove(m)
        elif m.type=='SUBSURF' and n!='mask': o.modifiers.remove(m)
        elif m.type=='MASK' and m.name in('head','Mask','nipples'): o.modifiers.remove(m)
    if n in DEC:
        d=o.modifiers.new('dec','DECIMATE'); d.ratio=DEC[n]
        with bpy.context.temp_override(object=o,active_object=o): bpy.ops.object.modifier_move_to_index(modifier='dec',index=0)
def ev(o):
    return bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()),preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
def pos(o):
    m=ev(o); a=np.empty(len(m.vertices)*3,'f4'); m.vertices.foreach_get('co',a); a=a.reshape(-1,3)
    M=np.array(o.matrix_world); a=a@M[:3,:3].T+M[:3,3]; bpy.data.meshes.remove(m); return a
UV={'gem':'Base Female'}
out={}
rf.pose()
for n in NAMES:
    o=bpy.data.objects[n]; arm=[m for m in o.modifiers if m.type=='ARMATURE'][0]
    posed=pos(o)
    arm.show_viewport=False; bpy.context.view_layer.update()
    m=ev(o); nv=len(m.vertices); a=np.empty(nv*3,'f4'); m.vertices.foreach_get('co',a); a=a.reshape(-1,3)
    M=np.array(o.matrix_world); rest=a@M[:3,:3].T+M[:3,3]
    d=np.abs(posed-rest).max(1)
    m.calc_loop_triangles(); nt=len(m.loop_triangles)
    tl=np.empty(nt*3,'i4'); m.loop_triangles.foreach_get('loops',tl); tm=np.empty(nt,'i4'); m.loop_triangles.foreach_get('material_index',tm)
    lv=np.empty(len(m.loops),'i4'); m.loops.foreach_get('vertex_index',lv)
    cn=np.empty(len(m.loops)*3,'f4'); m.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)@np.linalg.inv(M[:3,:3])
    uvn=UV.get(n) or m.uv_layers[0].name
    if o.data.materials and n=='gem': uvn=[u.name for u in m.uv_layers]
    uvs={}
    for l in m.uv_layers:
        u=np.empty(len(m.loops)*2,'f4'); l.data.foreach_get('uv',u); uvs[l.name]=u.reshape(-1,2)
    vg={g.index:g.name for g in o.vertex_groups}; W=[]
    for v in m.vertices: W.append([(vg[g.group],g.weight) for g in v.groups if g.weight>1e-4 and g.group in vg])
    out[n]=dict(rest=rest,posed=posed,tris=tl.reshape(-1,3),mat=tm,lv=lv,nor=cn,uvs=uvs,W=W,mats=[x and x.name for x in m.materials],morph={})
    arm.show_viewport=True; bpy.context.view_layer.update()
    print('EX',n,nv,nt,'rest/pose diff max',round(float(d.max()),4),'n>1mm',int((d>1e-3).sum()),uvn,np.unique(tm))
b=rf.both
S={}
for s in 'LR':
    N={'L':'Left','R':'Right'}[s]
    S['eyeBlink'+N]=({'eye_close.T.'+s:1,'eye_close.B.'+s:.25},0)
    S['eyeWide'+N]=({'eye_open.T.'+s:1,'eye_open.B.'+s:.5},0)
    S['eyeSquint'+N]=({'eye_close.B.'+s:.5,'eye_close.T.'+s:.12},0)
    S['browOuterUp'+N]=({'eyebrow_outer_up.'+s:.6,'eyebrow_master_up.'+s:.3},0)
    S['browDown'+N]=({'eyebrow_master_down.'+s:1,'eyebrow_inner_down.'+s:.7},0)
    S['mouthSmile'+N]=({'mouth_corner_up.'+s:1,'mouth_corner_wide.'+s:.35},0)
    S['mouthFrown'+N]=({'mouth_corner_down.'+s:1},0)
    S['mouthStretch'+N]=({'mouth_corner_wide.'+s:1},0)
S['browInnerUp']=(b(eyebrow_inner_up=.7),0)
S['mouthPucker']=({'mouth_funnel':1},0)
S['mouthFunnel']=({'lip_funnel.T':1,'lip_funnel.B':1,'mouth_funnel':.5},0)
S['jawOpen']=({},15)
S['mouthTeeth']=({'mouth_open':1},0)
S['cheekPuff']=(b(cheek_puff=1),0)
for k,v in S.items():
    rf.pose(*v)
    for n in FACE:
        if n=='eyeball': continue
        dl=pos(bpy.data.objects[n])-out[n]['posed']; mx=np.abs(dl).max()
        if mx>2e-4: out[n]['morph'][k]=dl
    print('MO',k,[(n,round(float(np.abs(out[n]['morph'][k]).max()),4)) for n in FACE if k in out[n]['morph']])
J={x.name:(tuple(x.head_local),tuple(x.tail_local),x.parent.name if x.parent else None,x.use_deform) for x in R.data.bones if x.name.startswith('DEF-')}
pickle.dump((out,J),open('/home/claude/work/ex2.pkl','wb'))
