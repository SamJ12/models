import bpy,sys,math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1],use_scripts=False,load_ui=False)
s=bpy.context.scene
print('SCENE',s.render.engine,s.camera, s.view_settings.view_transform)
import os
os.makedirs('/home/claude/work/tex',exist_ok=True)
for i in bpy.data.images:
    if i.packed_file:
        p='/home/claude/work/tex/'+''.join(c if c.isalnum() else '_' for c in i.name)+'.'+('jpg' if 'jp' in i.file_format.lower() else 'png')
        open(p,'wb').write(i.packed_file.data)
dg=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type=='MESH' and not o.name.startswith('WGT') and not 'hair' in o.name and not 'haiL' in o.name:
        e=o.evaluated_get(dg); m=e.to_mesh(); 
        bb=[o.matrix_world@Vector(c) for c in e.bound_box]
        print('EV',o.name,len(m.vertices),len(m.loop_triangles) if m.loop_triangles else sum(len(p.vertices)-2 for p in m.polygons),[round(min(b[i] for b in bb),3) for i in range(3)],[round(max(b[i] for b in bb),3) for i in range(3)], 'vis',o.visible_get()); e.to_mesh_clear()
b=bpy.data.objects['body']
from collections import Counter
idx=[p for p in b.data.polygons if p.material_index==0]
c=sum((p.center for p in idx),Vector())/len(idx); print('slot0 center',c)
