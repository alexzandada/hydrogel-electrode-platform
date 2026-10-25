import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
R=Path('/Users/alexander/Documents/Codex/2026-10-23/xia'); O=R/'outputs/hydrogel_simple_v2'
bpy.ops.wm.open_mainfile(filepath=str(O/'hydrogel_simple_V2.blend'));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
solids=[]
for ob in bpy.data.collections['01 PRINT - five basic parts'].objects:
    vs=[ob.matrix_world@v.co for v in ob.data.vertices]; fs=[tuple(p.vertices) for p in ob.data.polygons]
    low=Vector([min(v[i] for v in vs) for i in range(3)]);high=Vector([max(v[i] for v in vs) for i in range(3)])
    solids.append((ob.name,BVHTree.FromPolygons(vs,fs,all_triangles=False),low,high))
def inside(p,bvh,low,high):
    if any(p[i]<low[i]-1e-8 or p[i]>high[i]+1e-8 for i in range(3)):return False
    co,n,ind,d=bvh.find_nearest(p)
    return co is not None and (p-co).dot(n)<-2e-7
errors=[]; total=0
for ob in bpy.data.collections['04 INDIVIDUAL WIRES - hidden inspection view'].objects:
    mesh=ob.to_mesh(); counts={}
    for v in mesh.vertices:
        p=ob.matrix_world@v.co; total+=1
        for name,bvh,low,high in solids:
            if inside(p,bvh,low,high):counts[name]=counts.get(name,0)+1
    if counts:errors.append({'wire':ob.name,'solid_vertex_count':counts})
    ob.to_mesh_clear()
report={'method':'All tube surface vertices of19 independent OD1.5mm reference wires tested against five transformed assembly solids using BVH nearest oriented face; interior threshold0.0002mm. This is a CAD routing check, not physical bend-radius or packing validation.','checked_wires':19,'tube_vertices':total,'wire_print_penetrations':errors,'gap_mm':6}
(R/'work/hydrogel_v2/wire_geometry_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False))
