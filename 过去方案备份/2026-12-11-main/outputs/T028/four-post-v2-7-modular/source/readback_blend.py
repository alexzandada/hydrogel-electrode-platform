import bpy,json,struct,hashlib
from pathlib import Path
O=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(O/'水凝胶平台_V2.7_75x50_可换托片.blend'))
P=json.loads((O/'design_parameters.json').read_text())
result={'scenes':list(bpy.data.scenes.keys()),'profiles':{},'print_geometry_matches_blend':{}}
def export(o,path,dg):
    obj=o.evaluated_get(dg);me=obj.to_mesh();me.calc_loop_triangles()
    verts=[]
    with path.open('wb') as f:
        f.write(b'V2.7 readback world mm; NOT PRINT COORDINATES'.ljust(80,b' '));f.write(struct.pack('<I',len(me.loop_triangles)))
        for t in me.loop_triangles:
            ps=[obj.matrix_world@me.vertices[v].co for v in t.vertices];verts.extend([list(p) for p in ps]);n=(ps[1]-ps[0]).cross(ps[2]-ps[0]).normalized()
            f.write(struct.pack('<12fH',*n,*ps[0],*ps[1],*ps[2],0))
    obj.to_mesh_clear()
    return [[min(v[k] for v in verts) for k in range(3)],[max(v[k] for v in verts) for k in range(3)]]
for key,sname in [('wide','01_ASSEMBLY_75x50_gap1'),('compact','05_ASSEMBLY_75x25_gap1'),('eda','06_EDA_1p6_SHIM_0p4')]:
    scene=bpy.data.scenes[sname];bpy.context.window.scene=scene;dg=bpy.context.evaluated_depsgraph_get()
    out=O/'checks/assembly_meshes'/key;out.mkdir(parents=True,exist_ok=True);rows=[]
    for o in scene.objects:
        if o.type not in ('MESH','CURVE') or o.hide_render:continue
        name=o.get('canonical_name',o.name)
        if name.startswith('Studio'):continue
        if name.startswith('P04_'):name='P04_ACTIVE'
        if name.startswith('GEL_'):name='GEL_ACTIVE'
        if name.startswith('P07_SHIM_'):name=o.name.split('.')[0]
        bounds=export(o,out/(name+'.stl'),dg)
        rows.append({'name':name,'bounds':bounds,'file':str((out/(name+'.stl')).relative_to(O))})
    names=[r['name'] for r in rows];assert len(names)==len(set(names)),key
    counts={'electrodes':sum(n.startswith(('E_UP','E_LOW')) for n in names),'seats':sum(n.startswith('P06') for n in names),'feet':sum(n.startswith('H01_M6_FOOT_SHAFT') for n in names),'pcbs':sum(n.startswith('PCB_') for n in names),'shims':sum(n.startswith('P07_SHIM') for n in names)}
    assert counts['electrodes']==19 and counts['seats']==8 and counts['feet']==4 and counts['pcbs']==2
    assert counts['shims']==(8 if key=='eda' else 0)
    result['profiles'][key]={'scene':sname,'scale_length':scene.unit_settings.scale_length,'objects':rows,'counts':counts}
assert len(result['scenes']) in (6,7)
(O/'checks/blend_readback.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('READBACK_PASS',list(result['profiles']))
