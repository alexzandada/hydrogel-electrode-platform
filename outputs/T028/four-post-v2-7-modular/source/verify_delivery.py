from pathlib import Path
import json,itertools,hashlib,time
import numpy as np
import trimesh
import manifold3d as mf
O=Path(__file__).resolve().parents[1]
P=json.loads((O/'design_parameters.json').read_text());RB=json.loads((O/'checks/blend_readback.json').read_text())
R={'method':'reloaded Blender meshes; manifold Boolean intersections; continuous Minkowski service sweeps; dimensions mm','intersection_threshold_mm3':.01,'print_files':{},'reused_files':{},'static':[],'service':[],'clearances':{},'warnings':[]}
def manifold(m):
 v=mf.Manifold(mf.Mesh(m.vertices.astype(np.float32),m.faces.astype(np.uint32)));assert v.status()==mf.Error.NoError;return v
def mb(v):return np.array(v.bounding_box()).reshape(2,3)
def hits(g,only=None):
 out=[]
 for a,b in itertools.combinations(g,2):
  if only and a not in only and b not in only:continue
  if any(n.endswith('_WIRE') and other.startswith(n[:-5]) for n,other in [(a,b),(b,a)]):continue
  if np.any(np.minimum(mb(g[a])[1],mb(g[b])[1])-np.maximum(mb(g[a])[0],mb(g[b])[0])<1e-5):continue
  vol=(g[a]^g[b]).volume()
  if vol>.01:out.append({'a':a,'b':b,'mm3':vol})
 return out
for f in sorted((O/'STL_mm').glob('*.stl')):
 m=trimesh.load_mesh(f,process=True)
 q={'dimensions_mm':m.extents.tolist(),'bounds_mm':m.bounds.tolist(),'watertight':bool(m.is_watertight),'consistent':bool(m.is_winding_consistent),'components':len(m.split(only_watertight=False,repair=False)),'volume_mm3':float(m.volume),'triangles':len(m.faces)}
 assert q['watertight'] and q['consistent'] and q['components']==1 and q['volume_mm3']>0 and abs(m.bounds[0,2])<1e-5,(f.name,q)
 R['print_files'][f.name]=q
for name,sha in P['reused_v26_print_sha256'].items():
 target=O/'STL_mm'/name
 if name.startswith('P04_'):target=O/'STL_mm'/P['tray_profiles'][1]['stl']
 got=hashlib.sha256(target.read_bytes()).hexdigest();assert got==sha,name
 R['reused_files'][target.name]=got

def moved(n):
 return n.startswith(('P02','E_UP','PCB_UPPER','H02','H03','H10','XH_UP')) or ('adjust_lower' in n) or ('lock_top' in n) or (n.startswith(('H06','H07','H08','P06','P07')) and 'UPPER' in n)
def read_profile(label):
 return {e['name']:manifold(trimesh.load_mesh(O/e['file'],process=True)) for e in RB['profiles'][label]['objects']}
base={x:read_profile(x) for x in RB['profiles']}
base['eda_compact']=dict(base['eda']);base['eda_compact']['P04_ACTIVE']=base['compact']['P04_ACTIVE'];base['eda_compact']['GEL_ACTIVE']=base['compact']['GEL_ACTIVE']
for label,g0 in base.items():
 for gap in np.append(np.arange(.5,3.001,.25),9):
  delta=float(gap-1)
  g={n:(v.translate((0,0,delta)) if moved(n) else v) for n,v in g0.items() if n!='GEL_ACTIVE' or gap==1}
  h=hits(g);R['static'].append({'profile':label,'gap_mm':float(gap),'objects':len(g),'hits':h});assert not h,(label,gap,h)
 # All assembled samples: keep intended contact distinct from collision.
 for dx,dy in itertools.product([-.20,.20],repeat=2):
  g=dict(g0);g['P04_ACTIVE']=g0['P04_ACTIVE'].translate((dx,dy,0));h=hits(g,{'P04_ACTIVE'})
  assert not h,('seated_tolerance',label,dx,dy,h)
 print('STATIC_PASS',label,flush=True)
 # Independent connector access envelopes against wide support deck and old mounting seats.
 access=[]
 for n,x,w,z,d,gwidth in [('XH_UP_A_5P',-20,18,35,1,27),('XH_UP_B_9P',13,28,35,1,37),('XH_LOW_C_5P',0,18,26,-1,27)]:
  yy=-.254 if label.startswith('eda') else 0;zz=(-.4 if d==1 else .4) if label.startswith('eda') else 0
  z+=zz
  for kind,xw,y0,y1,h0,h1 in [('mated_body',w,24,44,0,10),('withdrawal',w,35,66,0,10),('hand_grip',gwidth,36,65,0,22),('tails',w,27.75,30.75,-3.8,-2)]:
   za,zb=sorted([z+d*h0,z+d*h1]);low=np.array([x-xw/2,y0+yy,za]);high=np.array([x+xw/2,y1+yy,zb]);probe=mf.Manifold.cube(tuple(high-low)).translate(tuple(low));hh=[]
   for other,v in g0.items():
    if other.startswith(n) or other=='GEL_ACTIVE':continue
    if np.any(np.minimum(mb(v)[1],high)-np.maximum(mb(v)[0],low)<1e-5):continue
    vv=(probe^v).volume()
    if vv>.01:hh.append([other,vv])
   access.append({'connector':n,'probe':kind,'hits':hh});assert not hh,(label,n,kind,hh)
 R.setdefault('connector_access',{})[label]=access
 # Full continuous sweeps. Minkowski with a very thin box is a conservative
 # superset of every translated pose along a line segment. No temporal sampling.
 g9={n:(v.translate((0,0,8)) if moved(n) else v) for n,v in g0.items()}
 eps=.0001
 segments=[('vertical',(0,0,0),mf.Manifold.cube((2*eps,2*eps,7)).translate((-eps,-eps,0))),('front',(0,0,7),mf.Manifold.cube((2*eps,95,2*eps)).translate((-eps,-95,-eps)))]
 record={'profile':label,'gap_mm':9,'lift_mm':7,'front_travel_mm':95,'transverse_conservative_inflation_mm':eps,'sweeps':[],'reverse_insertion':'same swept sets traversed in reverse; identical collision result'}
 for direction,start,kernel in segments:
  for name in ['P04_ACTIVE','GEL_ACTIVE']:
   ts=time.time();swept=g0[name].translate(start).minkowski_sum(kernel);assert swept.status()==mf.Error.NoError
   hh=[];near=[]
   for other,v in g9.items():
    if other in ['P04_ACTIVE','GEL_ACTIVE']:continue
    sep=mb(swept);obb=mb(v)
    if np.any(np.minimum(sep[1],obb[1])-np.maximum(sep[0],obb[0])<1e-5):continue
    vv=(swept^v).volume()
    if vv>.01:hh.append([other,vv])
    if direction=='front':near.append([other,swept.min_gap(v,2)])
   record['sweeps'].append({'segment':direction,'object':name,'triangles':swept.num_tri(),'elapsed_s':round(time.time()-ts,3),'hits':hh,'near_gaps_mm':near});assert not hh,('continuous',label,direction,name,hh)
 record['pin_tip_release_mm']=28+7-34.2;record['sample_to_upper_electrodes_mm']=39-31-7
 R['service'].append(record);print('CONTINUOUS_SWEEP_PASS',label,flush=True)
 # At gap 1 these clearances are measured from reloaded mesh geometry.
 tray=g0['P04_ACTIVE'];upper=min((v for n,v in g0.items() if n.startswith('PCB_UPPER')),key=lambda v:mb(v)[0,2])
 lowseats=[v for n,v in g0.items() if n.startswith('P06') and 'LOWER' in n]
 upseats=[v for n,v in g0.items() if n.startswith('P06') and 'UPPER' in n]
 vals={'tray_to_lower_seats_mm':min(tray.min_gap(v,2) for v in lowseats),'tray_to_upper_pcb_mm':tray.min_gap(upper,3),'tray_to_upper_seats_mm':min(tray.min_gap(v,4) for v in upseats),'seat_below_electrode_mm':min(30-mb(v)[1,2] for v in lowseats)}
 R['clearances'][label]=vals
# An enlarged uncompressed sample would hit old upper seats if closed too far.
# Nominal g=1 sample-to-seat distance is 0.30; no pressure or compression model.
R['warnings']=['75x50 uses legacy 62x17 electrode coverage; not layout B','2.0 mm PCB nominal and 1.6 mm plus 0.4 shim cases are separate','1.60 mm deck is 0.40 below lower electrode; wet deflection/contact not simulated','Old upper seat XY projections overlap the wide sample: nominal g=1 sample-to-seat Z gap 0.30 mm; limit compression and check real highest points','No EDA routing/DRC changes, strength, wet compatibility or manufacturing validation']
(O/'checks/independent_checks.json').write_text(json.dumps(R,ensure_ascii=False,indent=2));print('ALL_CHECKS_PASS',len(R['print_files']),len(R['static']),len(R['service']),flush=True)
