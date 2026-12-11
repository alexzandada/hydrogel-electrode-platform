"""Independent saved-file audit. Never saves or changes deliverable Blender file."""
import bpy,bmesh,json,itertools,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
DEST=ROOT/'QA_recheck';DEST.mkdir(exist_ok=True);FILE=ROOT/'完整机械总装_PCB焊点避空.blend'
bpy.ops.wm.open_mainfile(filepath=str(FILE));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
AUDIT=bpy.data.collections.new('QA TEMPORARY ONLY');bpy.context.scene.collection.children.link(AUDIT)
DEPS=bpy.context.evaluated_depsgraph_get();VOL_TOL=.003;LEN_TOL=.00015

def copy(src,shift=0,stopxy=None):
 mesh=bpy.data.meshes.new_from_object(src.evaluated_get(DEPS))
 for v in mesh.vertices:
  if stopxy is not None:v.co=v.co*1000+Vector((stopxy[0],stopxy[1],24))
  else:v.co=(src.matrix_world@v.co)*1000+Vector((0,0,shift))
 mesh.update();obj=bpy.data.objects.new('QA '+src.name,mesh);AUDIT.objects.link(obj);return obj

def bb(ob):return [[min(v.co[i] for v in ob.data.vertices),max(v.co[i] for v in ob.data.vertices)] for i in range(3)]
def intersect(a,b):
 ba,bb_=bb(a),bb(b);ov=[min(ba[i][1],bb_[i][1])-max(ba[i][0],bb_[i][0]) for i in range(3)]
 if min(ov)<=LEN_TOL:return 0.,False
 temp=a.copy();temp.data=a.data.copy();AUDIT.objects.link(temp)
 mod=temp.modifiers.new('QA solid intersect','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=temp;bpy.ops.object.modifier_apply(modifier=mod.name)
 bm=bmesh.new();bm.from_mesh(temp.data);v=abs(bm.calc_volume(signed=True));bm.free();bpy.data.objects.remove(temp,do_unlink=True)
 return v,True

def upper(src):
 n=src.name
 if n.startswith(('P03','P04','P06','P07','P09')):return True
 if 'TOP custom PCB' in n or 'TOP 20way' in n or n.startswith('BUY T'):return True
 if n.startswith(('BUY GN631','BUY GN632','BUY ball end')):return True
 if n.startswith('BUY M6 nut'):return int(n.split(' ')[-1].split('.')[0])!=1
 if n.startswith(('BUY M3x22 carrier','BUY M3 carrier nut','BUY M3x10 PCB','BUY M3 PCB')):
  bounds=bb(copy(src));obj=AUDIT.objects[-1];bpy.data.objects.remove(obj,do_unlink=True)
  return bounds[2][0]>30.01
 if n.startswith(('BUY M3x10 sleeve','BUY M3 sleeve')):return True
 return False

prints=list(bpy.data.collections['01 PRINT - 10 files 12 pieces'].objects)
elec=list(bpy.data.collections['03 PCB AND POGO - electronic references'].objects)
buy=list(bpy.data.collections['02 BUY - never print'].objects)
allsource=prints+buy+elec
# Cache world bounds without creating deletion order dependence.
def srcbb(src):
 pts=[src.matrix_world@v.co*1000 for v in src.data.vertices]
 return [[min(v[i] for v in pts),max(v[i] for v in pts)] for i in range(3)]
def moving(src):
 n=src.name
 if n.startswith(('P03','P04','P06','P07','P09')):return True
 if 'TOP custom PCB' in n or 'TOP 20way' in n or n.startswith('BUY T'):return True
 if n.startswith(('BUY GN631','BUY GN632','BUY ball end')):return True
 if n.startswith('BUY M6 nut'):return int(n.split(' ')[-1].split('.')[0])!=1
 if n.startswith(('BUY M3x22 carrier','BUY M3 carrier nut','BUY M3x10 PCB','BUY M3 PCB')):return srcbb(src)[2][0]>30.01
 if n.startswith(('BUY M3x10 sleeve','BUY M3 sleeve')):return True
 return False

result={'source_file':str(FILE),'threshold_mm3':VOL_TOL,'contact_interval_tolerance_mm':LEN_TOL,'cases':{},'issues':[],'scope':'Saved meshes; exact Boolean intersections in mm coordinates. No print, adhesion, sealing, electrical or strength validation.'}
for g in (6,1,10,14):
 objects={}
 for src in allsource:
  if src.name.startswith('P08') and g not in (6,14):
   opt=next(o for o in bpy.data.objects if o.get('PRINT_FILE','').startswith('G'+f'{g:02d}'+'_'))
   bounds=srcbb(src);xy=[sum(bounds[i])/2 for i in (0,1)];objects[src.name]=copy(opt,stopxy=xy)
  else:objects[src.name]=copy(src,g-6 if moving(src) else 0)
 checks=[]
 def check(na,nb,category):
  v,exact=intersect(objects[na],objects[nb]);checks.append({'a':na,'b':nb,'category':category,'volume_mm3':v,'exact':exact})
 for a,b in itertools.combinations(prints,2):check(a.name,b.name,'print/print')
 for p in prints:
  for ob in buy+elec:check(p.name,ob.name,'print/hardware or electronics')
 # Electronics boards/headers/pins/electrodes: do not test intentional physical overlaps inside one soldered pogo/header assembly.
 boards=[s for s in elec if 'custom PCB' in s.name]
 headers=[s for s in elec if '20way header' in s.name]
 pads=[s for s in buy if 'electrode5x5x5' in s.name]
 pins=[s for s in elec if 'Harwin P70 barrel' in s.name]
 for b in boards:
  for o in headers+pins+pads:check(b.name,o.name,'PCB/electrode or header or pogo')
 for a,b in itertools.combinations(pads,2):check(a.name,b.name,'electrode/electrode')
 # Pin head must contact its own electrode back face and every electrode must clear printed solid.
 contacts=[]
 for pin in pins:
  code=pin.name.split()[1];pad=next(p for p in pads if p.name.split()[1]==code)
  pb,eb=bb(objects[pin.name]),bb(objects[pad.name]);isupper=code.startswith('T')
  contact=(pb[2][0]-eb[2][1]) if isupper else (eb[2][0]-pb[2][1]);contacts.append({'channel':code,'pin_to_electrode_back_mm':contact})
  check(pin.name,pad.name,'pogo/electrode contact')
 lowfaces=[bb(objects[o.name])[2][1] for o in pads if o.name.startswith('BUY B')]
 topfaces=[bb(objects[o.name])[2][0] for o in pads if o.name.startswith('BUY T')]
 # Every electrode seat has four check points outside the pogo hole.
 seatdist=[]
 for side in ('B','T'):
  carrier=next(o for o in prints if o.name.startswith('P02' if side=='B' else 'P03'));bm=bmesh.new();bm.from_mesh(objects[carrier.name].data);tree=BVHTree.FromBMesh(bm)
  for pad in [o for o in pads if o.name.startswith('BUY '+side)]:
   bounds=bb(objects[pad.name]);x,y=[sum(bounds[i])/2 for i in (0,1)];z=bounds[2][0 if side=='B' else 1]
   for dx,dy in ((2,0),(-2,0),(0,2),(0,-2)):
    co,no,fa,dist=tree.find_nearest(Vector((x+dx,y+dy,z)));seatdist.append(dist)
  bm.free()
 failures=[r for r in checks if r['volume_mm3']>VOL_TOL]
 gap=min(topfaces)-max(lowfaces);badcontacts=[c for c in contacts if abs(c['pin_to_electrode_back_mm'])>LEN_TOL]
 result['cases'][str(g)]={'target_gap_mm':g,'actual_electrode_gap_mm':gap,'checks_count':len(checks),'exact_checks':sum(c['exact'] for c in checks),'positive_overlap_count':len(failures),'failures':failures,'pogo_contacts':contacts,'pogo_contact_errors':badcontacts,'seat_point_count':len(seatdist),'seat_max_distance_mm':max(seatdist),'bounds_mm':{n:bb(o) for n,o in objects.items()},'checks':checks}
 if failures:result['issues'].append(f'{g}mm gap: {len(failures)} overlaps > {VOL_TOL}mm3')
 if abs(gap-g)>LEN_TOL:result['issues'].append(f'{g}mm electrode gap measured {gap}')
 if badcontacts:result['issues'].append(f'{g}mm pogo contact errors {badcontacts}')
 if max(seatdist)>LEN_TOL:result['issues'].append(f'{g}mm rigid seat misses {max(seatdist)}mm')
 print('CASE',g,'gap',gap,'failures',len(failures),'exact',sum(c['exact'] for c in checks),flush=True)
 for r in failures:print('OVERLAP',r,flush=True)
 for o in objects.values():bpy.data.objects.remove(o,do_unlink=True)
# Analytic travel and load lines checked from exact modeled dimensions.
triangle=[(-53,-32),(53,-32),(0,40)];area=abs(sum(triangle[i][0]*triangle[(i+1)%3][1]-triangle[(i+1)%3][0]*triangle[i][1] for i in range(3)))/2
weights=[]
for i in range(3):
 b,c=triangle[(i+1)%3],triangle[(i+2)%3];weights.append(abs(b[0]*c[1]-c[0]*b[1])/2/area)
result['load_line']={'stops_xy_mm':triangle,'central_force_xy_mm':[0,0],'barycentric_weights':weights,'force_inside_triangle':all(w>0 for w in weights) and abs(sum(weights)-1)<1e-9}
# Sleeve flange at upper cap top +3; underside of lower beam collar at68.
result['travel']={'upper_sleeve_top_at_gap14_mm':33+14+.1+23.15+3,'under_beam_collar_bottom_mm':74,'clearance_at_gap14_mm':74-(33+14+.1+23.15+3),'note':'Gap14 is loading position, not a stop option; manual lift after spindle retraction.'}
result['status']='PASS_GEOMETRY' if not result['issues'] else 'FAIL'
(DEST/'independent_geometry_qa_5mm.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print('FINAL',result['status'],result['issues'],flush=True)
