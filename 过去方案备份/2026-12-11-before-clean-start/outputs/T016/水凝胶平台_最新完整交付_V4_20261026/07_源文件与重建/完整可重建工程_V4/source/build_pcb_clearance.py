"""T016 V4: recess backing ribs, keeping PCB planes and mounting bosses fixed.
Blender 5.x. Dimensions in mm; native geometry in m. Input V3 is retained.
"""
import bpy,bmesh,math,json,struct,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parent.parent
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'inputs/v3_complete_before_clearance.blend'))
bpy.context.preferences.filepaths.save_version=0
assembly=bpy.context.scene;assembly.frame_set(1);bpy.context.view_layer.update()
sources=list(assembly.objects)
find=lambda prefix:next(o for o in sources if o.name.startswith(prefix))
def signature(o):
    h=hashlib.sha256()
    for v in o.data.vertices:h.update(struct.pack('<3f',*v.co))
    for p in o.data.polygons:h.update(struct.pack('<'+'I'*len(p.vertices),*p.vertices))
    for row in o.matrix_world:h.update(struct.pack('<4f',*row))
    return h.hexdigest()
unchanged={o.name:signature(o) for o in sources if o.type=='MESH' and not o.name.startswith(('P01','P04'))}
def box(name,w,d,h,xyz,coll):
    x,y,z=xyz
    verts=[((x+sx*w/2)*.001,(y+sy*d/2)*.001,(z+zz*h)*.001) for zz in (0,1) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]);me.update()
    ob=bpy.data.objects.new(name,me);coll.objects.link(ob);return ob
def difference(ob,cut):
    bpy.context.view_layer.objects.active=ob
    mod=ob.modifiers.new('PCB rear solder clearance','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cut
    bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cut,do_unlink=True)
temp=bpy.data.collections.new('BUILD TEMP');assembly.collection.children.link(temp)
parts=json.loads((ROOT/'validation_report.json').read_text())['parts']
changes=[]
for prefix,ys,floor in [('P01',[-8,8],18.85),('P04',[-12,0,12],9.0)]:
    ob=find(prefix);old=ob.data;users=[o for o in bpy.data.objects if o.type=='MESH' and o.data==old]
    ob.data=old.copy()  # Boolean apply requires a single-user mesh; relink inventory below.
    # Apply in local coordinates. Clear every affected rib over its whole width.
    for y in ys:
        cut=box('Remove3mm rear contact rib',70.2,2.7,3.2,(0,y,floor),temp)
        cut.matrix_world=ob.matrix_world.copy()
        difference(ob,cut)
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),prefix
    volume=bm.calc_volume(signed=True);assert volume>0
    bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    for u in users:u.data=ob.data
    ob['PCB_REAR_CLEARANCE_MM']=3.;ob['PCB_SUPPORT']='Only four mounting-hole bosses contact PCB. Other backing ribs set back3mm. Keep diameter12mm solder/component/copper-free zones around mounting holes.'
    ob['NOTES']=ob.get('NOTES','')+' V4: backing ribs recessed3mm; PCB and Ø10 mounting bosses unchanged.'
    fn=ob['PRINT_FILE'];p=ROOT/'STL_mm/01_basic'/fn
    coords=[v.co*1000 for v in ob.data.vertices];zmin=min(v.z for v in coords)
    with p.open('wb') as f:
        f.write(('T016 V4 mm '+fn).encode()[:80].ljust(80,b' '));f.write(struct.pack('<I',len(ob.data.polygons)))
        for face in ob.data.polygons:
            vs=[coords[i]-Vector((0,0,zmin)) for i in face.vertices];normal=(vs[1]-vs[0]).cross(vs[2]-vs[0]).normalized();f.write(struct.pack('<12fH',*normal,*vs[0],*vs[1],*vs[2],0))
    r=next(p for p in parts if Path(p['file']).name==fn);r['volume_cm3']=round(volume*1e6,3);r['notes']=ob['NOTES']
    changes.append({'part':prefix,'STL':fn,'rib_clearance_from_PCB_back_mm':3,'original_backing_rib_contact':True,'local_rib_top_after_mm':floor,'shared_scene_mesh_users_updated':[u.name for u in users]})
bpy.data.collections.remove(temp)
assert all(signature(bpy.data.objects[n])==h for n,h in unchanged.items())
(ROOT/'validation_report.json').write_text(json.dumps({'scope':'V4 changed2 print meshes validated manifold and positive; other18 STL files inherited exactly. Independent readback follows. No physical testing.','parts':parts},ensure_ascii=False,indent=2))
params=json.loads((ROOT/'design_parameters.json').read_text());params['pcb_rear_clearance_v4']={'assembly_plane_changed':False,'rib_setback_mm':3,'assumed_max_rear_protrusion_mm':2,'nominal_spare_gap_mm':1,'support_boss_diameter_mm':10,'mount_solder_copper_component_keepout_diameter_mm':12,'support':'four existing mounting bosses per PCB; ribs no longer contact board','physical_verified':False}
(ROOT/'design_parameters.json').write_text(json.dumps(params,ensure_ascii=False,indent=2))
specs=json.loads((ROOT/'PCB_mechanical_only/interfaces.json').read_text())
for sp in specs:
    sp['recessed_ribs_reference']=sp.pop('backing_rail_keepouts')
    sp['recessed_ribs_reference']['clearance_below_PCB_back_mm']=3
    sp['dry_side_components_height_limit_mm']=2
    sp['mount_back_keepout_diameter_mm']=12;sp['mount_support_boss_diameter_mm']=10
    sp['rear_clearance_mm']=3;sp['assembly_spare_gap_mm']=1
    sp['rear_component_envelope_scope']='Whole opposite face except four Ø12mm mounting exclusion zones. Includes solder, residual leads and low components. Connector envelope is on pogo side and separate.'
(ROOT/'PCB_mechanical_only/interfaces.json').write_text(json.dumps(specs,ensure_ascii=False,indent=2))

# Explicit assumed solder envelopes: illustrative, not an actual selected solder process.
solder=bpy.data.collections.new('08 SOLDER ENVELOPES - 2mm ASSUMPTION - NONPRINT');assembly.collection.children.link(solder)
def material(name,color,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.32;return m
sm=material('Assumed rear solder envelope coral',(.75,.12,.06),.3)
for top in (False,True):
    pcb=find('REFERENCE '+('TOP' if top else 'BOTTOM')+' custom PCB')
    points=[pcb.matrix_world@v.co for v in pcb.data.vertices]
    back=(max(p.z for p in points) if top else min(p.z for p in points))
    for pin in [o for o in sources if 'Harwin P70 barrel' in o.name and o.name.startswith('BUY '+('T' if top else 'B'))]:
        b=[pin.matrix_world@v.co for v in pin.data.vertices];x=(min(p.x for p in b)+max(p.x for p in b))/2;y=(min(p.y for p in b)+max(p.y for p in b))/2
        bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.00175 if top else .0005,radius2=.0005 if top else .00175,depth=.002,location=(x,y,back+(.001 if top else -.001)))
        ob=bpy.context.object;ob.name='REFERENCE '+pin.name.split()[1]+' rear solder envelope ASSUMED2mm'
        for c in list(ob.users_collection):c.objects.unlink(ob)
        solder.objects.link(ob);ob.data.materials.append(sm);ob['PRINTABLE']=False;ob['ASSUMPTION']='2mm maximum rear projection allowance, includes residual lead and solder; not measured solder joint.'
        ob.keyframe_insert(data_path='location',frame=1);ob.location.z+=(66 if top else 5)*.001;ob.keyframe_insert(data_path='location',frame=60)
assembly.frame_set(1);bpy.context.view_layer.update()

# Re-render only the changed print-part previews.
print_scene=bpy.data.scenes['02_PRINT_PARTS_inventory'];bpy.context.window.scene=print_scene
pc=bpy.data.collections['PRINTABLE MESHES ONLY - 12 assembly pieces + 1 fit coupon'];cam=print_scene.camera
for prefix in ('P01','P04'):
    show=[o for o in pc.objects if o.get('PRINT_FILE','').startswith(prefix)]
    for o in pc.objects:o.hide_render=o not in show
    ob=show[0];bpy.context.view_layer.update();pts=[ob.matrix_world@v.co for v in ob.data.vertices];lo=Vector([min(p[a] for p in pts) for a in range(3)]);hi=Vector([max(p[a] for p in pts) for a in range(3)]);target=(lo+hi)/2
    cam.location=target+Vector((.13,-.18,.24));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.25
    print_scene.render.resolution_x=720;print_scene.render.resolution_y=520;print_scene.render.filepath=str(ROOT/'part_previews'/Path(ob['PRINT_FILE']).with_suffix('.png').name);bpy.ops.render.render(write_still=True)
for o in pc.objects:o.hide_render=False
cam.location=(.50,-.85,1.50);cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.14

# Exploded inspection scene: cavity faces upward, PCB lifted20mm for visibility.
demo=bpy.data.scenes.new('05_PCB_REAR_CLEARANCE_背面避空');demo.unit_settings.system='METRIC';demo.unit_settings.length_unit='MILLIMETERS';demo.world=assembly.world.copy()
dc=bpy.data.collections.new('PCB rear assembly inspection - display copies');ds=bpy.data.collections.new('PCB rear studio');demo.collection.children.link(dc);demo.collection.children.link(ds)
bpy.context.window.scene=assembly;assembly.frame_set(1);bpy.context.view_layer.update()
def display_copy(src,matrix):
    ob=src.copy();ob.data=src.data.copy();ob.animation_data_clear();ob.name='CLEARANCE DEMO '+src.name;dc.objects.link(ob);ob.matrix_world=matrix;ob.hide_render=False;ob['PRINTABLE']=False;ob['NOTE']='Inspection scene exploded20mm, not actual assembled clearance.';return ob
for top,shift in [(False,-.115),(True,.115)]:
    housing=find('P04' if top else 'P01');transform=Matrix.Translation((shift,0,0))@housing.matrix_world.inverted()
    display_copy(housing,transform@housing.matrix_world)
    pcb=find('REFERENCE '+('TOP' if top else 'BOTTOM')+' custom PCB')
    lift=Matrix.Translation((0,0,.020))
    display_copy(pcb,lift@transform@pcb.matrix_world)
    for ob in solder.objects:
        if ob.name.startswith('REFERENCE '+('T' if top else 'B')):display_copy(ob,lift@transform@ob.matrix_world)
for src in bpy.data.collections['07 STUDIO'].objects:
    if src.type=='LIGHT':
        ob=src.copy();ob.data=src.data.copy();ds.objects.link(ob);ob.hide_render=False;ob.location*=1.5;ob.data.energy*=2
cd=bpy.data.cameras.new('PCB rear inspection camera');cam=bpy.data.objects.new('PCB rear inspection camera',cd);ds.objects.link(cam);demo.camera=cam
cam.location=(.24,-.37,.42);target=Vector((0,0,.025));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=.46;cd.clip_start=.001
demo.render.engine='CYCLES';demo.cycles.samples=24;demo.cycles.use_denoising=True;demo.render.film_transparent=True;demo.render.resolution_x=1800;demo.render.resolution_y=1100;demo.render.resolution_percentage=100;demo.render.image_settings.file_format='PNG';demo.view_settings.view_transform='AgX'
demo['说明']='左：下PCB与底座；右：上PCB与翻面上壳。为露出背面，PCB在此场景分解20mm；红色为假设背面突出2mm包络。实际筋面退让3mm，净余量1mm，四个安装孔处为唯一接触支承。'
bpy.context.window.scene=demo;bpy.context.view_layer.update();demo.render.filepath=str(ROOT/'PCB背面避空_Blender.png');bpy.ops.render.render(write_still=True)

# Save complete editable assembly as opening state.
bpy.context.window.scene=assembly;assembly.frame_set(1);bpy.context.view_layer.update()
assembly['PCB背面']='V4:四个Ø10安装柱接触；其余支承筋退让3mm。暂定背面突出≤2mm，保留1mm名义余量。安装孔背面Ø12范围禁焊点、元件和裸铜。PCB平面不变。'
read=bpy.data.texts.new('V4_PCB焊点避空_先读');read.write(assembly['PCB背面']+'\n第五场景为PCB背面分解检查。2mm是假定上限，不是实测；超出需重新扩大避空。需实测板翘曲与顶针加载挠度。\nP01/P04重新打印，其余打印件不变；五金数量不变。')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_distance=.32;area.spaces.active.region_3d.view_location=(0,0,.055);area.spaces.active.region_3d.view_rotation=assembly.camera.rotation_euler.to_quaternion()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'完整机械总装_PCB焊点避空.blend'))
(ROOT/'QA_recheck/build_changes.json').write_text(json.dumps({'changed_parts':changes,'unchanged_assembly_meshes_sha256':unchanged,'added_assumed_solder_envelopes':len(solder.objects),'parameters':params['pcb_rear_clearance_v4']},ensure_ascii=False,indent=2))

# Native standalone only printable meshes. Save after deleting all other objects/scenes.
bpy.context.window.scene=print_scene
for sc in list(bpy.data.scenes):
    if sc!=print_scene:bpy.data.scenes.remove(sc)
for ob in list(bpy.data.objects):
    if ob.name not in pc.objects:bpy.data.objects.remove(ob,do_unlink=True)
for c in list(bpy.data.collections):
    if c!=pc:bpy.data.collections.remove(c)
print_scene.camera=None
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'仅打印件.blend'))
print('V4_CLEARANCE_BUILD_COMPLETE',flush=True)
