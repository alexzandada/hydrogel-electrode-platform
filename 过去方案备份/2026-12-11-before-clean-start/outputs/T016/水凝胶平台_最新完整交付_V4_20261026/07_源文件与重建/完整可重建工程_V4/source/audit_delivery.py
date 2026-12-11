"""Verify saved assembly dimensions against T014 and read every delivered STL independently."""
import bpy,bmesh,struct,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
checks=[]
def check(name,passed,evidence):checks.append({'name':name,'passed':bool(passed),'evidence':evidence})
def near(a,b,t=.0002):return abs(a-b)<t
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'完整机械总装_PCB焊点避空.blend'))
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
def bounds(o,world=True):
    ps=[(o.matrix_world@v.co if world else v.co)*1000 for v in o.data.vertices]
    return [[min(v[i] for v in ps),max(v[i] for v in ps)] for i in range(3)]
def obj(prefix):return next(o for o in sc.objects if o.name.startswith(prefix))
arch=json.loads((ROOT/'inputs/architecture_parameters.json').read_text())
expected=arch['derived_default_gap6']
for prefix,zexpected in [('P02',[24,33.0]),('P03',[39.1,48.1]),('P04',[48.1,62.25]),('P05',[82,98])]:
    zs=bounds(obj(prefix))[2]
    check(prefix+' assembly Z',all(near(a,b) for a,b in zip(zs,zexpected)),zs)
for prefix,n,contact,back in [('BUY T',14,39.05,44.05),('BUY B',5,33.05,28.05)]:
    electrodes=[o for o in sc.objects if o.name.startswith(prefix) and 'electrode5x5x5' in o.name]
    check(prefix+' electrode count',len(electrodes)==n,len(electrodes))
    for o in electrodes:
        b=bounds(o);dims=[v[1]-v[0] for v in b]
        check(o.name+' dimensions',all(near(v,5) for v in dims),dims)
        zs=b[2];check(o.name+' faces',all(near(a,b) for a,b in zip(zs,sorted([contact,back]))),zs)
for o in [o for o in sc.objects if 'precision guide shaft' in o.name]:
    check(o.name+' length/position',all(near(a,b) for a,b in zip(bounds(o)[2],[1,121])),bounds(o)[2])
for o in [o for o in sc.objects if o.name.startswith('P08')]:
    check(o.name+' height',near(bounds(o)[2][1]-bounds(o)[2][0],15.1),bounds(o)[2])

# Actual binary STL triangle data in mm, independent of Blender export metadata.
report=json.loads((ROOT/'validation_report.json').read_text())['parts']
check('20 unique STL files',len(list(ROOT.glob('STL_mm/**/*.stl')))==20,len(list(ROOT.glob('STL_mm/**/*.stl'))))
for r in report:
    data=(ROOT/r['file']).read_bytes();n=struct.unpack_from('<I',data,80)[0]
    check(r['file']+' binary length',len(data)==84+50*n,[len(data),n])
    bm=bmesh.new();verts={}
    for t in range(n):
        values=struct.unpack_from('<12fH',data,84+t*50)
        vs=[]
        for i in (3,6,9):
            p=tuple(values[i:i+3]);key=tuple(round(v,5) for v in p)
            if key not in verts:verts[key]=bm.verts.new(p)
            vs.append(verts[key])
        bm.faces.new(vs)
    bm.normal_update();nonmanifold=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
    bb=[[min(v.co[i] for v in bm.verts),max(v.co[i] for v in bm.verts)] for i in range(3)]
    check(r['file']+' closed positive mesh',nonmanifold==0 and vol>0,{'nonmanifold_edges':nonmanifold,'volume_mm3':vol})
    check(r['file']+' mm scale',all(near(b[1]-b[0],ex) for b,ex in zip(bb,r['bbox_mm'])),bb)
    check(r['file']+' grounded',near(bb[2][0],0),bb[2][0]);bm.free()

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'仅打印件.blend'))
only=list(bpy.context.scene.objects)
check('Standalone print file has 13 meshes',len(only)==13 and all(o.type=='MESH' and o.get('PRINTABLE') for o in only),[o.name for o in only])
result={'status':'PASS' if all(c['passed'] for c in checks) else 'FAIL','check_count':len(checks),'checks':checks,'scope':'Saved meshes and binary STL units/mesh structure. No physical manufacture or performance validation.'}
(ROOT/'QA_recheck/delivery_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(result['status'],len(checks),[c for c in checks if not c['passed']],flush=True)
assert result['status']=='PASS'
