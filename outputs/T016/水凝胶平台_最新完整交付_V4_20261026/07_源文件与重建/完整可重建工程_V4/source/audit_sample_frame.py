"""Read-only fit/extraction audit of the actual saved P02/P10 meshes in mm."""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'完整机械总装_PCB焊点避空.blend'))
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
original=list(bpy.context.scene.objects)
find=lambda prefix:next(o for o in original if o.name.startswith(prefix))
audit=bpy.data.collections.new('AUDIT temporary');bpy.context.scene.collection.children.link(audit)
checks=[]
def check(name,passed,value):checks.append({'name':name,'passed':bool(passed),'evidence':value})
def copy(src,shift=0,flip=False):
    mesh=src.data.copy()
    for v in mesh.vertices:
        v.co=(src.matrix_world@v.co)*1000
        if flip:v.co.x=-v.co.x;v.co.y=-v.co.y
        v.co.z+=shift
    o=bpy.data.objects.new('audit '+src.name,mesh);audit.objects.link(o);return o
def bounds(o):return [[min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)] for i in range(3)]
def intersect(a,b):
    ba,bb=bounds(a),bounds(b)
    if min(min(ba[i][1],bb[i][1])-max(ba[i][0],bb[i][0]) for i in range(3))<.00015:return 0.
    c=a.copy();c.data=a.data.copy();audit.objects.link(c)
    mod=c.modifiers.new('fit audit','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
    bpy.context.view_layer.objects.active=c;bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new();bm.from_mesh(c.data);vol=abs(bm.calc_volume(signed=True));bm.free();bpy.data.objects.remove(c,do_unlink=True);return vol
def tree(o):
    bm=bmesh.new();bm.from_mesh(o.data);t=BVHTree.FromBMesh(bm);bm.free();return t
def near(a,b):return abs(a-b)<.0002
def inside(t,p):
    co,n,face,d=t.find_nearest(Vector(p));return (Vector(p)-co).dot(n)<-.00015
frame=copy(find('P10'));lower=copy(find('P02'));upper=find('P03')
fb=bounds(frame)
check('Frame nominal 80x30x1.8 mm',all(near(b[1]-b[0],e) for b,e in zip(fb,[80,30,1.8])),fb)
check('Frame seated at Z31.8..33.6',near(fb[2][0],31.8) and near(fb[2][1],33.6),fb[2])
v=intersect(frame,lower);check('P10 fits P02 at assembled position',v<.003,v)
for gap in range(1,11):
    up=copy(upper,gap-6);v=intersect(frame,up)
    clearance=bounds(up)[2][0]-fb[2][1]
    check(f'g{gap}: no frame/upper-carrier collision',v<.003,{'overlap_mm3':v,'vertical_clearance_mm':clearance})
    if gap==1:check('Minimum gap has 0.50mm frame clearance',near(clearance,.5),clearance)
    bpy.data.objects.remove(up,do_unlink=True)
for lift in (.1,.3,.6,1.2,2,5,10):
    moving=copy(find('P10'),lift);v=intersect(moving,lower)
    check(f'Vertical extraction at {lift}mm lift',v<.003,v);bpy.data.objects.remove(moving,do_unlink=True)
wrong=copy(find('P10'),flip=True);v=intersect(wrong,lower)
check('Reversed 180deg insertion blocked by keyed corner',v>.05,v)
tf,tl=tree(frame),tree(lower)
point,_,_,_=tl.ray_cast(Vector((0,14,35)),Vector((0,0,-1)),10)
check('Recessed groove actual floor Z31.8',point is not None and near(point.z,31.8),list(point) if point else None)
for x in (-36.4,36.4):
    for y in (-11.4,11.4):
        point,_,_,_=tf.ray_cast(Vector((x,y,35)),Vector((0,0,-1)),10)
        check(f'Corner ledge {x},{y} below electrode by0.05',point is not None and near(point.z,33),list(point) if point else None)
for x in (-1.5,0,1.5):
    for y in range(-49,-12,2):
        p=(x,y,32.1)
        check(f'Front drain clear at x{x} y{y}',not inside(tl,p) and not inside(tf,p),p)
for src in [o for o in original if 'electrode5x5x5' in o.name]:
    b=bounds(copy(src));x=(b[0][0]+b[0][1])/2;y=(b[1][0]+b[1][1])/2
    # Probe the entire projected 5x5 electrode face through all heights of P10.
    vs=[(x+dx,y+dy,z) for z in (31.5,34) for dx,dy in [(-2.5,-2.5),(2.5,-2.5),(2.5,2.5),(-2.5,2.5)]]
    m=bpy.data.meshes.new('electrode projection');m.from_pydata(vs,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);m.update()
    ob=bpy.data.objects.new('projection '+src.name,m);audit.objects.link(ob)
    v=intersect(frame,ob);check(src.name+' entire contact projection unobstructed',v<.003,v)
    bpy.data.objects.remove(ob,do_unlink=True)
sample=copy(find('REFERENCE hydrogel'))
check('Sample does not overlap installed frame',intersect(frame,sample)<.003,intersect(frame,sample))
# Verify the delivered default showcase and its animation from disk.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'完整机械总装_PCB焊点避空.blend'))
show=bpy.data.scenes['03_样品框_装入与取出'];bpy.context.window.scene=show
for f,expected_frame,expected_sample in [(1,31.8,33.05),(35,31.8,58.05),(70,51.8,75.05)]:
    show.frame_set(f);bpy.context.view_layer.update()
    for prefix,expected,label in [('DEMO P10',expected_frame,'frame'),('DEMO REFERENCE hydrogel',expected_sample,'sample')]:
        o=next(o for o in show.objects if o.name.startswith(prefix))
        low=min((o.matrix_world@v.co).z*1000 for v in o.data.vertices)
        check(f'Showcase f{f} {label} lower Z',near(low,expected),low)
result={'status':'PASS' if all(c['passed'] for c in checks) else 'FAIL','check_count':len(checks),'checks':checks,'scope':'Saved nominal meshes. Extraction sampled, not continuous collision solving. No physical tolerance/force/material testing.'}
(ROOT/'QA_recheck').mkdir(exist_ok=True)
(ROOT/'QA_recheck/sample_frame_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(result['status'],len(checks),[c for c in checks if not c['passed']],flush=True)
assert result['status']=='PASS'
