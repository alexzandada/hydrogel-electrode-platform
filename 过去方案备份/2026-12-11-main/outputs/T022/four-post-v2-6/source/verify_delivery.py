from pathlib import Path
import json,itertools,hashlib
import numpy as np
import trimesh
import manifold3d as mf
O=Path(__file__).resolve().parents[1]
result={'method':'STL reload with trimesh, manifold3d volumetric intersections after AABB broad phase; threads represented by smooth envelopes','print_files':{},'assembly_checks':[]}
params=json.loads((O/'design_parameters.json').read_text())
tray_spec=params['tray']
deck=float(tray_spec['z_deck'])
locators=tray_spec['locators']
lift=float(tray_spec['service_lift'])
for p in sorted((O/'STL_mm').glob('*.stl')):
 m=trimesh.load_mesh(p,process=True)
 r={'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'components':len(m.split(only_watertight=False,repair=False)),'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'dimensions_mm':m.extents.tolist(),'triangles':len(m.faces)}
 assert r['watertight'] and r['winding_consistent'] and r['components']==1 and r['volume_mm3']>0,(p.name,r)
 assert abs(m.bounds[0,2])<1e-5
 exp={'P01':[150,110,34.2],'P02':[150,110,6],'P03':[48,20,4],'P04':[118,62,5.2],'P05':[43,13,1.6],'P06':[6.8,6.8,1.7]}[p.name[:3]]
 assert np.allclose(m.extents,exp,atol=1e-4)
 result['print_files'][p.name]=r
for name,sha in params['unchanged_v25_print_sha256'].items():
 assert hashlib.sha256((O/'STL_mm'/name).read_bytes()).hexdigest()==sha,name
result['identical_to_v25']=list(params['unchanged_v25_print_sha256'])
entries=json.loads((O/'checks/assembly_manifest.json').read_text()); meshes={e['name']:trimesh.load_mesh(O/'checks/assembly_meshes'/f"{e['name']}.stl",process=True) for e in entries}
wire_names=json.loads((O/'checks/wire_manifest.json').read_text())
wire_mesh={n:trimesh.load_mesh(O/'checks/assembly_meshes'/f'{n}.stl',process=True) for n in wire_names}
for n,m in wire_mesh.items():
 assert m.is_watertight and m.is_winding_consistent and m.volume>0,(n,m.is_watertight,m.volume)
def moves(name):
 return name.startswith(('P02','E_UP','PCB_UPPER','H02','H03','H10','XH_UP')) or ('adjust_lower' in name) or ('lock_top' in name) or (name.startswith(('H06','H07','H08','P06')) and 'UPPER' in name)
for gap in [0,.2,.5,1,3,9]:
 geom={}; bb={}; delta=gap-1
 for name,m in meshes.items():
  if name.startswith('GEL') and gap!=1:continue
  verts=m.vertices.copy()
  if moves(name):verts[:,2]+=delta
  geom[name]=mf.Manifold(mf.Mesh(verts.astype(np.float32),m.faces.astype(np.uint32)))
  assert geom[name].status()==mf.Error.NoError,(name,str(geom[name].status()))
  bb[name]=np.stack([verts.min(axis=0),verts.max(axis=0)])
 hits=[];broad=0
 for a,b in itertools.combinations(geom,2):
  overlap=np.minimum(bb[a][1],bb[b][1])-np.maximum(bb[a][0],bb[b][0])
  if np.any(overlap<1e-4):continue
  broad+=1;v=(geom[a]^geom[b]).volume()
  if v>0.01:hits.append({'a':a,'b':b,'intersection_mm3':v})
 cable_bodies={}
 for n,m in wire_mesh.items():
  vv=m.vertices.copy()
  if moves(n):vv[:,2]+=delta
  cable_bodies[n]=mf.Manifold(mf.Mesh(vv.astype(np.float32),m.faces.astype(np.uint32)))
  assert cable_bodies[n].status()==mf.Error.NoError
  bb[n]=np.stack([vv.min(axis=0),vv.max(axis=0)])
 cable_hits=[]
 for a,b in itertools.combinations([*geom,*cable_bodies],2):
  if a not in cable_bodies and b not in cable_bodies:continue
  if any(n in cable_bodies and other.startswith(n.removesuffix('_WIRE')) for n,other in [(a,b),(b,a)]):continue
  if np.any(np.minimum(bb[a][1],bb[b][1])-np.maximum(bb[a][0],bb[b][0])<1e-4):continue
  v=((geom|cable_bodies)[a]^(geom|cable_bodies)[b]).volume()
  if v>0.01:cable_hits.append([a,b,v])
 # A separate conservative, straight-line access test. Do not count the
 # connector being handled, its cable, or plastic deformation as rigid blockers.
 access=[]
 for n,x,w,z,d,g in [('XH_UP_A_5P',-20,18,35+delta,1,27),('XH_UP_B_9P',13,28,35+delta,1,37),('XH_LOW_C_5P',0,18,26,-1,27)]:
  def envelope(label,xw,y0,y1,h0,h1):
   za,zb=sorted([z+d*h0,z+d*h1])
   low=np.array([x-xw/2,y0,za]);high=np.array([x+xw/2,y1,zb])
   test=mf.Manifold.cube(tuple(high-low)).translate(tuple(low))
   collisions=[]
   for other,m in geom.items():
    if other.startswith(n):continue
    if np.any(np.minimum(bb[other][1],high)-np.maximum(bb[other][0],low)<1e-4):continue
    vol=(m^test).volume()
    if vol>0.01:collisions.append([other,vol])
   return {'name':label,'bounds_mm':[low.tolist(),high.tolist()],'collisions':collisions}
  access.append({'connector':n,'checks':[envelope('body_and_assembled_plug',w,24,44,0,10),envelope('axial_extraction_corridor',w,35,66,0,10),envelope('grip_and_release_probe',g,36,65,0,22),envelope('solder_tail_keepout',w,27.75,30.75,-3.8,-2)]})
 if gap==1:
  lo=sorted(n for n in bb if n.startswith('P06_M3_SEAT_LOWER'))
  up=sorted(n for n in bb if n.startswith('P06_M3_SEAT_UPPER'))
  sl=sorted(n for n in bb if n.startswith('H06_M3_CSK_PCB_LOWER'))
  su=sorted(n for n in bb if n.startswith('H06_M3_CSK_PCB_UPPER'))
  assert len(lo)==len(up)==len(sl)==len(su)==4
  center=lambda n:np.mean(bb[n],axis=0)[:2]
  sep=min(np.linalg.norm(center(a)-center(b)) for a in lo for b in up)
  seat_xy_clear=sep-6.8
  seat_clear=[30-bb[n][1,2] for n in lo]+[bb[n][0,2]-31 for n in up]
  head_clear=[30-bb[n][1,2] for n in sl]+[bb[n][0,2]-31 for n in su]
  recess=[bb[a][1,2]-bb[b][1,2] for a,b in zip(lo,sl)]+[bb[b][0,2]-bb[a][0,2] for a,b in zip(up,su)]
  assert seat_xy_clear>.41 and min(seat_clear)>.299 and min(head_clear)>.329 and min(recess)>.029
  # A cylindrical pass check at every mounting location, plus a wall probe at
  # the sample-facing and outward ends to catch a PCB countersink inadvertently introduced.
  for side,group,z0 in [('LOWER',lo,26),('UPPER',up,33)]:
   p=geom[f'PCB_{side}_96x70x2']
   for n in group:
    x,y=center(n)
    core=mf.Manifold.cylinder(2.1,1.595,circular_segments=96).translate((x,y,z0-.05))
    assert (core^p).volume()<1e-5
    for z in [z0+.005,z0+1.945]:
     wall=mf.Manifold.cube((.04,.04,.05)).translate((x+1.63,y-.02,z))
     assert abs((wall^p).volume()-.00008)<1e-6
  engagements=[26-bb[n][0,2] for n in sl]+[bb[n][1,2]-35 for n in su]
  backing=[bb[n][1,2]-6 for n in bb if n.startswith('H07_M3_CSK_CARRIER_LOWER')]
  backing += [55-bb[n][0,2] for n in bb if n.startswith('H07_M3_CSK_CARRIER_UPPER')]
  assert len(backing)==8 and min(engagements)>6.329 and min(backing)>4.029
  assert max(engagements)+max(backing)<11
  result['countersink_checks']={'gap_mm':gap,'count':len(lo)+len(up),
      'pcb_mounting_holes':'8 straight Ø3.2 bores; no countersinks in PCB',
      'min_head_recess_in_p06_mm':float(min(recess)), 'min_seat_below_electrode_mm':float(min(seat_clear)),
      'min_head_below_electrode_mm':float(min(head_clear)),
      'min_opposing_center_distance_mm':float(sep),'min_xy_clearance_between_seats_mm':float(seat_xy_clear),
      'min_insertion_pcb_side_mm':float(min(engagements)),'min_insertion_carrier_side_mm':float(min(backing))}
 if gap==1:
  tray_name=next(n for n in geom if n.startswith('P04'))
  gel_name=next(n for n in geom if n.startswith('GEL'))
  tm=geom[tray_name];support_faces=[];lo=[]
  for n,m in meshes.items():
   if not n.startswith(('E_UP','E_LOW')):continue
   assert np.allclose(m.extents,[2,2,2],atol=1e-4),(n,m.extents)
   x,y=(m.bounds[0,:2]+m.bounds[1,:2])*.5
   probe=mf.Manifold.cube((2,2,.05)).translate((x-1,y-1,deck-.075))
   volume=(tm^probe).volume()
   if n.startswith('E_UP'):
    assert abs(volume-.2)<1e-4,(n,volume)
    support_faces.append([n,float(x),float(y),volume/.2])
   else:
    assert volume<1e-5,(n,volume)
    # Verify nominal 3.2 mm opening cross-section immediately below the deck.
    clear=mf.Manifold.cube((3.2,3.2,.05)).translate((x-1.6,y-1.6,deck-.075))
    assert (tm^clear).volume()<1e-5
    lo.append([n,float(x),float(y),3.2])
  assert len(support_faces)==14 and len(lo)==5
  electrode_z=min(bb[n][1,2] for n in bb if n.startswith('E_LOW'))
  assert abs(electrode_z-deck-.4)<1e-4
  # Probe above deck within the sample footprint: the high sleeves are outside this zone.
  centre_keepout=mf.Manifold.cube((75,25,.4)).translate((-37.5,-12.5,deck+1e-4))
  assert (centre_keepout^tm).volume()<1e-5
  # All features taller than the rim lie beyond the nominal PCB side edge.
  inner_keepout=mf.Manifold.cube((97.48,70,4)).translate((-48.74,-35,29.956))
  assert (inner_keepout^tm).volume()<1e-5
  result['electrode_and_tray_checks']={'electrode_size_mm':[2,2,2],'upper_projection_supported':support_faces,'lower_window_centers_and_width':lo,'nominal_deck_to_electrode_height_mm':float(electrode_z-deck)}
  lower_name=next(n for n in geom if n.startswith('P01'))
  carrier=geom[lower_name]
  guide_checks=[]
  for q in locators:
   x,y=q['center'];z=q['shoulder_z']; d=q['diameter'];kind=q['type']
   def pin_probe(radius,z0,z1,dx=0,dy=0):
    return mf.Manifold.cylinder(z1-z0,radius,circular_segments=96).translate((x+dx,y+dy,z0))
   assert abs((carrier^pin_probe(2.24,28.1,33.4)).volume()-pin_probe(2.24,28.1,33.4).volume())<1e-4
   annulus=(pin_probe(4.2,z-.045,z-.005)-pin_probe(3.50,z-.06,z+.01))
   assert abs((carrier^annulus).volume()-annulus.volume())<1e-5
   assert (carrier^(pin_probe(4.2,z+.015,z+.04)-pin_probe(3.50,z+.01,z+.05))).volume()<1e-5
   aperture_shifts=([(-1.14,0),(1.14,0),(0,.25),(0,-.25)] if kind=='slot' else
                [(q,0) for q in ([-.77,.77] if kind=='auxiliary' else [-.25,.25])])
   for dx,dy in aperture_shifts:
    assert (tm^pin_probe(2.25,28,33.19,dx,dy)).volume()<1e-5,(kind,dx,dy)
   nominal_y=(d-4.5)/2
   assert (tm^pin_probe(2.25,28.1,33.1,0,nominal_y+.18)).volume()>.1
   guide_checks.append({'center_mm':[x,y],'hole_type':kind,'shoulder_z_mm':z,
        'pin_straight_engagement_mm':5.2,'axis_offsets_tested_mm':aperture_shifts})
  # Fit at all four vertical-guide corners with the complete gel-tray assembly:
  # tolerance offsets of ±0.20 mm per axis are inside the primary radial fit.
  tolerance=[]
  candidates=[*geom,*cable_bodies]
  for dx,dy in itertools.product((-.20,.20),repeat=2):
   t=tm.translate((dx,dy,0)); bounds=bb[tray_name]+(dx,dy,0)
   for n in candidates:
    if n==tray_name or np.any(np.minimum(bb[n][1],bounds[1])-np.maximum(bb[n][0],bounds[0])<1e-4):continue
    vol=(t^(geom|cable_bodies)[n]).volume()
    assert vol<.01,(dx,dy,n,vol)
   tolerance.append([dx,dy])
  blocked=(tm.translate((0,-3,5.8))^carrier).volume()
  assert blocked>.1
  result['guide_checks']={'guides':guide_checks,'seated_lateral_offsets_mm':tolerance,
      'sleeve_clearance_from_pcb_side_mm':tray_spec['tall_ear_inside_flat_abs_x']-48,
      'premature_withdrawal_5p8_lift_and_3mm_translation_intersection_mm3':blocked}
 if gap==9:
  tray_name=next(n for n in geom if n.startswith('P04'))
  gel_name=next(n for n in meshes if n.startswith('GEL'))
  sample_m=meshes[gel_name];gs=mf.Manifold(mf.Mesh(sample_m.vertices.astype(np.float32),sample_m.faces.astype(np.uint32)))
  motion=[(0,float(z)) for z in np.linspace(0,lift,round(lift/.25)+1)]+[(float(y),lift) for y in range(-1,-96,-1)]
  sweep_hits=[]
  for y,z in motion:
   shift=(0.,y,z)
   for moved,v,bounds in [(tray_name,geom[tray_name],bb[tray_name]),(gel_name,gs,sample_m.bounds)]:
    moved_bounds=bounds+shift; v=v.translate(shift)
    for other,m in (geom|cable_bodies).items():
     if other==tray_name:continue
     if np.any(np.minimum(bb[other][1],moved_bounds[1])-np.maximum(bb[other][0],moved_bounds[0])<1e-4):continue
     vol=(m^v).volume()
     if vol>.01:sweep_hits.append([moved,other,y,z,vol])
  pin_clearance=bb[tray_name][0,2]+lift-bb[next(n for n in geom if n.startswith('P01'))][1,2]
  sample_roof=min(bb[n][0,2] for n in geom if n.startswith('E_UP'))-sample_m.bounds[1,2]-lift
  assert abs(pin_clearance-.8)<1e-4 and abs(sample_roof-1.0)<1e-4
  result['tray_service_motion']={'upper_work_gap_mm':gap,'poses_checked':len(motion),'vertical_lift_mm':lift,'front_travel_mm':95,'shift_direction':'-Y','intersection_hits':sweep_hits,'pin_clearance_at_release_mm':pin_clearance,'sample_to_upper_electrodes_mm':sample_roof}
 shaft_names=sorted(n for n in bb if n.startswith('H01_M6_FOOT_SHAFT'))
 low_nuts=sorted(n for n in bb if n.startswith('H05_M6_BASE_NUT_bottom'))
 lock_nuts=sorted(n for n in bb if n.startswith('H03_M6_THIN'))
 assert len(shaft_names)==len(low_nuts)==len(lock_nuts)==4
 low_margin=min(bb[b][0,2]-bb[a][0,2] for a,b in zip(shaft_names,low_nuts))
 top_margin=min(bb[a][1,2]-bb[b][1,2] for a,b in zip(shaft_names,lock_nuts))
 assert low_margin>3.19 and top_margin>4.19
 result['assembly_checks'].append({'gap_mm':gap,'checked_objects':len(geom),'aabb_candidate_pairs':broad,'intersections_above_0_01mm3':hits,'base_lower_nut_thread_reserve_mm':float(low_margin),'upper_rod_remaining_mm':float(top_margin),'opposing_seat_vertical_plane_separation_mm':.6+gap,'opposing_solder_tail_clearance_mm':gap+4-3.6,'access':access,'sample_cable_route_intersections':cable_hits})

print(json.dumps(result,ensure_ascii=False,indent=2))
(O/'checks/independent_checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
assert not any(c['intersections_above_0_01mm3'] for c in result['assembly_checks'])
assert not any(e['collisions'] for g in result['assembly_checks'] for a in g['access'] for e in a['checks'])
assert not any(g['sample_cable_route_intersections'] for g in result['assembly_checks'])
assert not result['tray_service_motion']['intersection_hits']
print('ALL_CHECKS_PASS')
