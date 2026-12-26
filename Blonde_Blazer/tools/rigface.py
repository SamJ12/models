import bpy, math
R=None
def setup():
    global R
    R=bpy.data.objects['mandy_rig']; ad=R.animation_data
    for f in list(ad.drivers):
        if '"AP-' in f.data_path and f.data_path.endswith('eval_time'): ad.drivers.remove(f)
    for pb in R.pose.bones:
        pb.location=(0,0,0); pb.scale=(1,1,1)
        pb.rotation_quaternion=(1,0,0,0); pb.rotation_euler=(0,0,0)
def pose(ap={},jaw=0,ctl={}):
    for pb in R.pose.bones:
        for c in pb.constraints:
            if c.type=='ACTION' and c.name.startswith('AP-'): c.eval_time=max(0,min(1,ap.get(c.name[3:],0)))
    j=R.pose.bones['jaw_master']; j.rotation_mode='XYZ'; j.rotation_euler=(math.radians(jaw),0,0)
    for k,v in ctl.items(): R.pose.bones[k].location=v
    R.update_tag(); bpy.context.view_layer.update()
def both(**k):
    o={}
    for n,v in k.items(): o[n+'.L']=v; o[n+'.R']=v
    return o
SH={
 'neutral':({},0),
 'eyeBlinkLeft':({'eye_close.T.L':1,'eye_close.B.L':.25},0),
 'eyeWideLeft':({'eye_open.T.L':1,'eye_open.B.L':.5},0),
 'eyeSquintLeft':({'eye_close.B.L':1,'eye_close.T.L':.12},0),
 'browInnerUp':(both(eyebrow_inner_up=1),0),
 'browOuterUpLeft':({'eyebrow_outer_up.L':1},0),
 'browDownLeft':({'eyebrow_master_down.L':1,'eyebrow_inner_down.L':.7},0),
 'mouthSmileLeft':({'mouth_corner_up.L':1},0),
 'mouthFrownLeft':({'mouth_corner_down.L':1},0),
 'mouthStretchLeft':({'mouth_corner_wide.L':1},0),
 'mouthPucker':({'mouth_funnel':1},0),
 'mouthFunnel':({'lip_funnel.T':1,'lip_funnel.B':1,'mouth_funnel':.5},0),
 'jawOpen':({},15),
 'mouthOpenAP':({'mouth_open':1},0),
 'jawNeg':({},-15),
 'cheekPuff':(both(cheek_puff=1),0),
}
