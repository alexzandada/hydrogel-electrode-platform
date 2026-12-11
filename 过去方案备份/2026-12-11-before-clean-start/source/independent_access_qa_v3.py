"""Saved mesh finite sampling of nut insertion and guide/collar retention. Read only."""
import bpy,bmesh,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
DEST=ROOT/'QA_recheck';DEST.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'hydrogel_pogo_V3.blend'))
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
part={key:next(o for o in bpy.data.objects if o.name.startswith(key)) for key in ('P01','P02','P04','P05')}
trees={}
for key,ob in part.items():
 bm=bmesh.new();bm.from_mesh(ob.data)
 for v in bm.verts:v.co*=1000
 trees[key]=BVHTree.FromBMesh(bm);bm.free()
checks=[]
def sample(key,p,expected,label):
 pt=Vector(p);co,no,face,dist=trees[key].find_nearest(pt);inside=(pt-co).dot(no)<-1e-5
 checks.append({'part':key,'local_point_mm':p,'expected_inside':expected,'actual_inside':inside,'nearest_distance_mm':dist,'label':label})
def path(key,x,y,z0,z1,label,off=2.1):
 for j in range(21):sample(key,[x+off,y,z0+(z1-z0)*j/20],False,label)
for x in (-40,40):
 for y in (-17,20):
  path('P04',x,-y,-.05,7.95,'upper PCB nut accessible from dry outside')
  path('P01',x,y,-.05,19.50,'lower PCB nut accessible from base underside')
for x in (-64,64):
 for y in (-40,40):
  path('P04',x,-y,-.05,5.45,'upper carrier nut dry insertion')
  path('P01',x,y,-.05,15.95,'lower carrier nut underside insertion')
for x in (-70,70):
 for y in (-11,11):path('P04',x,y,3.7,14.5,'sleeve nut inserted before carrier closes cavity')
 # Guide rod contacts1mm floor; collar cannot fall through lower pocket floor or rise through lower carrier.
 sample('P01',[x,0,.5],True,'guide socket floor')
 sample('P01',[x,0,1.1],False,'guide socket opening')
 sample('P01',[x+6,0,15.8],True,'collar recess floor')
 sample('P01',[x+6,0,16.1],False,'collar radial recess')
 sample('P02',[x+6,0,.1],True,'collar captured by lower carrier underside')
path('P05',0,0,-.05,5.95,'M6 beam nut accessible underside',off=3.8)
for z in (.1,2,4,6,7.9):sample('P04',[0,0,z],True,'continuous central8mm thrust floor')
fail=[c for c in checks if c['actual_inside']!=c['expected_inside']]
r={'status':'PASS_FINITE_SAMPLING' if not fail else 'FAIL','sample_count':len(checks),'failures':fail,'checks':checks,'scope':'Finite normal-based solid samples at nut-entry paths, collar-retaining floors, and central thrust floor; no insertion force, stress, manufacturing or tolerance certification.'}
(DEST/'independent_access_qa_v3.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['status'],len(checks),fail)
