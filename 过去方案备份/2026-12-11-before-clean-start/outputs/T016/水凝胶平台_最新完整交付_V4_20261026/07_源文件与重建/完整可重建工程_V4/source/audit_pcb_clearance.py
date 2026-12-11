"""Read saved V4: check whole-board rear reserve, real support land contact,
19 assumed solder envelopes, and unchanged critical assembly geometry.
No strength, electrical or physical tolerance certification.
"""
import bpy,bmesh,json,math,hashlib,struct
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'完整机械总装_PCB焊点避空.blend'))
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
find=lambda prefix:next(o for o in sc.objects if o.name.startswith(prefix))
checks=[]
def check(name,ok,evidence=None):checks.append({'name':name,'passed':bool(ok),'evidence':evidence})
def near(a,b):return abs(a-b)<.0002
def signature(o):
    h=hashlib.sha256()
    for v in o.data.vertices:h.update(struct.pack('<3f',*v.co))
    for p in o.data.polygons:h.update(struct.pack('<'+'I'*len(p.vertices),*p.vertices))
    for row in o.matrix_world:h.update(struct.pack('<4f',*row))
    return h.hexdigest()
for name,digest in json.loads((ROOT/'QA_recheck/build_changes.json').read_text())['unchanged_assembly_meshes_sha256'].items():
    check(name+' unchanged geometry/position',signature(sc.objects[name])==digest)
check('5 scenes saved',len(bpy.data.scenes)==5,[s.name for s in bpy.data.scenes])
temp=bpy.data.collections.new('AUDIT only');sc.collection.children.link(temp)
def worldcopy(src):
    me=src.data.copy()
    for v in me.vertices:v.co=src.matrix_world@v.co*1000
    ob=bpy.data.objects.new('audit '+src.name,me);temp.objects.link(ob);return ob
def difference(ob,cut):
    mod=ob.modifiers.new('AUDIT ONLY','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cut;bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cut,do_unlink=True)
def inter(a,b):
    ob=a.copy();ob.data=a.data.copy();temp.objects.link(ob)
    mod=ob.modifiers.new('AUDIT intersection','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b;bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new();bm.from_mesh(ob.data);vol=abs(bm.calc_volume(signed=True));bm.free();bpy.data.objects.remove(ob,do_unlink=True);return vol
def prism(poly,z0,z1):
    n=len(poly);verts=[(x,y,z) for z in (z0,z1) for x,y in poly];faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    me=bpy.data.meshes.new('rear envelope');me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new('rear3mm allowance',me);temp.objects.link(ob);return ob
def inpoly(x,y,poly):
    hit=False
    for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
        if (y0>y)!=(y1>y) and x<(x1-x0)*(y-y0)/(y1-y0)+x0:hit=not hit
    return hit
results={};total_samples=0
for spec in json.loads((ROOT/'PCB_mechanical_only/interfaces.json').read_text()):
    top=spec['side']=='TOP';normal=1 if top else -1
    pcb=find('REFERENCE '+('TOP' if top else 'BOTTOM')+' custom PCB');housing=worldcopy(find('P04' if top else 'P01'))
    vs=[pcb.matrix_world@v.co*1000 for v in pcb.data.vertices];back=(max(v.z for v in vs) if top else min(v.z for v in vs))
    check(spec['side']+' PCB unchanged back datum',near(back,50.25 if top else 21.85),back)
    bm=bmesh.new();bm.from_mesh(housing.data);tree=BVHTree.FromBMesh(bm);bm.free()
    z0,z1=sorted((back,back+normal*3))
    envelope=prism(spec['outline_mm'],z0,z1)
    # Entire board back except explicitly solder-free mounting regions Ø12.
    for x,y in spec['mount_holes_mm']:
        bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=6,depth=5,location=(x,y,(z0+z1)/2));cut=bpy.context.object;difference(envelope,cut)
    volume=inter(envelope,housing);check(spec['side']+' complete3mm rear reservation clear',volume<.003,volume)
    samples=[];open_points=0
    for x in range(-44,45,2):
        for y in range(-21,42,2):
            if not inpoly(x,y,spec['outline_mm']) or any(math.hypot(x-a,y-b)<=6.01 for a,b in spec['mount_holes_mm']):continue
            co,_,_,dist=tree.ray_cast(Vector((x,y,back+normal*.001)),Vector((0,0,normal)),40)
            if co is None:open_points+=1
            else:samples.append({'xy_mm':[x,y],'clearance_mm':abs(co.z-back)})
    minimum=min(s['clearance_mm'] for s in samples);total_samples+=len(samples)+open_points
    check(spec['side']+' grid min3mm bare-board rear gap',minimum>=2.9998,minimum)
    check(spec['side']+' min1mm residual after2mm allowance',minimum-2>=.9998,minimum-2)
    contacts=[]
    for x,y in spec['mount_holes_mm']:
        for dx,dy in [(4,0),(-4,0),(0,4),(0,-4)]:
            co,_,_,_=tree.ray_cast(Vector((x+dx,y+dy,back-normal*.01)),Vector((0,0,normal)),1)
            contact=co is not None and abs(co.z-back)<.0002
            contacts.append(contact);check(spec['side']+f' mount contact at{x+dx},{y+dy}',contact,list(co) if co else None)
    joints=[o for o in sc.objects if o.name.startswith('REFERENCE '+('T' if top else 'B')) and 'rear solder envelope ASSUMED' in o.name]
    check(spec['side']+' solder envelope count',len(joints)==(14 if top else 5),len(joints))
    for ob in joints:
        joint=worldcopy(ob);v=inter(joint,housing);check(ob.name+' clear of housing',v<.003,v)
        zz=[v.co.z for v in joint.data.vertices];check(ob.name+' actual2mm envelope',near(max(zz)-min(zz),2),[min(zz),max(zz)])
    results[spec['side']]={'back_z_mm':back,'minimum_actual_grid_clearance_mm':minimum,'nominal_solder_spare_mm':minimum-2,'full_rear3mm_envelope_intersection_mm3':volume,'ray_samples':len(samples)+open_points,'open_rays':open_points,'support_contacts':sum(contacts),'sample_details':samples}
# Check closed volume and true post-save STL equality only for the changed two meshes.
for prefix in ('P01','P04'):
    ob=find(prefix);bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
    check(prefix+' post-save manifold',all(e.is_manifold for e in bm.edges));check(prefix+' post-save positive volume',bm.calc_volume(signed=True)>0);bm.free()
    raw=(ROOT/'STL_mm/01_basic'/ob['PRINT_FILE']).read_bytes();n=struct.unpack_from('<I',raw,80)[0]
    check(prefix+' STL count matches actual Blender triangles',n==len(ob.data.polygons),[n,len(ob.data.polygons)])
check('critical pogo installed height remains4.60',json.loads((ROOT/'design_parameters.json').read_text())['pogo_installed_height_nominal_mm']==4.6)
fail=[c for c in checks if not c['passed']]
report={'status':'PASS' if not fail else 'FAIL','check_count':len(checks),'grid_sample_count':total_samples,'boards':results,'failures':fail,'checks':checks,'assumptions':{'max_rear_protrusion_mm':2,'nominal_spare_gap_mm':1,'mount_solder_component_copper_keepout_diameter_mm':12},'scope':'Actual saved meshes; whole-board3mm rear volume excludes4 explicit mounting keepouts; finite ray sampling and19 assumed solder envelopes. No PCB flexure/force/physical certification.'}
(ROOT/'QA_recheck/pcb_rear_clearance_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(report['status'],len(checks),'checks',total_samples,'grid points',fail,flush=True)
assert not fail
