import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(O/'四螺杆平台_V2.6_加深导向孔.blend'))
s=bpy.data.scenes['01_ASSEMBLY_gap_1mm']
r={'scenes':list(bpy.data.scenes.keys()),'scene_unit_scale':s.unit_settings.scale_length,'print_objects':{},'hardware_object_count':len(bpy.data.collections['04_PURCHASE_HARDWARE'].objects),'pcb_object_count':len(bpy.data.collections['02_PCB_REFERENCE'].objects),'electrode_count':len(bpy.data.collections['03_ELECTRODES_REFERENCE'].objects)}
for name,expected in [('P01_lower_carrier_PRINT_150x110x34p2',[150,110,34.2]),('P02_upper_carrier_PRINT_150x110x6',[150,110,6]),('P04_LIFT_OUT_GEL_TRAY_PRINT',[118,62,5.2]),('P06_M3_SEAT_LOWER_1',[6.8,6.8,1.7])]:
 o=bpy.data.objects[name];r['print_objects'][name]=list(o.dimensions);assert all(abs(a-b)<.001 for a,b in zip(o.dimensions,expected))
r['foot_count']=sum(o.name.startswith('H01_M6_FOOT_SHAFT_') for o in s.objects)
r['pcb_seat_count']=sum(o.name.startswith('P06_M3_SEAT_') for o in s.objects)
r['standoff_count']=sum(o.name.startswith('H08_M3x20_BRASS_') for o in s.objects)
r['m3_screw_count']=sum(o.name.startswith(('H06_M3_CSK','H07_M3_CSK')) for o in s.objects)
assert r['electrode_count']==19 and r['pcb_object_count']==2 and abs(r['scene_unit_scale']-.001)<1e-7
assert (r['foot_count'],r['pcb_seat_count'],r['standoff_count'],r['m3_screw_count'])==(4,8,8,16)
r['connector_headers']=[o.name for o in bpy.data.collections['07_XH_REFERENCE'].objects if o.name.endswith('_HEADER')];r['harness_count']=len(bpy.data.collections['08_CABLE_REFERENCE'].objects)
r['tray_object_dimensions_mm']=list(bpy.data.objects['P04_LIFT_OUT_GEL_TRAY_PRINT'].dimensions)
assert len(r['scenes'])==4 and len(r['connector_headers'])==3 and r['harness_count']==3
svc=bpy.data.scenes['04_SERVICE_gap9_lift7']
for prefix,rise in [('P04_',7.0),('GEL_',7.0),('P02_',8),('E_UP_01',8),('E_LOW_01',0),('P01_',0)]:
 orig=next(o for o in s.objects if o.name.startswith(prefix))
 moved=next(o for o in svc.objects if o.name.startswith(prefix))
 assert abs(moved.location.z-orig.location.z-rise)<1e-5,(orig.name,moved.name,rise)
r['service_pose']={'work_gap_mm':9,'lift_mm':7.0}
for m in bpy.data.materials:
 if m.use_nodes:assert len([n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL'])==1
(O/'checks/blend_readback.json').write_text(json.dumps(r,indent=2));print('BLEND_READBACK_PASS',r)
# Evaluate the three rendered cable curves into closed meshes for the clearance test.
import struct
dg=bpy.context.evaluated_depsgraph_get()
items=[]
for curve in bpy.data.collections['08_CABLE_REFERENCE'].objects:
 obj=curve.evaluated_get(dg);mesh=obj.to_mesh();mesh.calc_loop_triangles()
 path=O/'checks/assembly_meshes'/f'{curve.name}.stl'
 with path.open('wb') as f:
  f.write(b'Cable graphic, assembly coordinates in mm'.ljust(80,b' '));f.write(struct.pack('<I',len(mesh.loop_triangles)))
  for tri in mesh.loop_triangles:
   a,b,c=(obj.matrix_world@mesh.vertices[v].co for v in tri.vertices)
   n=(b-a).cross(c-a).normalized()
   f.write(struct.pack('<12fH',*n,*a,*b,*c,0))
 obj.to_mesh_clear();items.append(curve.name)
(O/'checks/wire_manifest.json').write_text(json.dumps(items,indent=2))
