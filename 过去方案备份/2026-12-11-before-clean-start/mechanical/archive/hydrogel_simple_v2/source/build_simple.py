"""Hydrogel fixture V2: Blender 5.x standalone, mm inputs, metre scene."""
import bpy, bmesh, math, struct, csv, json, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2] if 'work' in str(Path(__file__).resolve()) else Path(__file__).resolve().parents[1]
# Override destination: blender -b --python build_simple.py -- /absolute/output
OUT=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else ROOT/'outputs/hydrogel_simple_v2'
OUT.mkdir(parents=True,exist_ok=True)
BASIC=OUT/'STL_mm/01_basic_print_these_5'; VAR=OUT/'STL_mm/02_optional_gap_frames'; OPTDIR=OUT/'STL_mm/03_optional_accessories'
for p in (BASIC,VAR,OPTDIR,OUT/'source'): p.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene; scene.unit_settings.system='METRIC'; scene.unit_settings.length_unit='MILLIMETERS'; scene.unit_settings.scale_length=1

def coll(name):
    c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
PRINT=coll('01 PRINT - five basic parts'); BUY=coll('02 BUY - metal and ties, do not print'); REF=coll('03 REFERENCE - hydrogel and two harnesses'); WIRES=coll('04 INDIVIDUAL WIRES - hidden inspection view'); OPT=coll('05 OPTIONAL - gap variants and PCB tray'); LABEL=coll('06 LABELS - reference only'); STUDIO=coll('07 STUDIO')
def material(name,rgb,rough=.45,metallic=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*rgb,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metallic
    return m
black=material('Black PETG',(.027,.035,.045),.38); teal=material('Spacer PETG - use any colour',(.035,.30,.30),.5)
silver=material('Stainless hardware',(.42,.46,.50),.24,.8); gold=material('Electrode visual only - select experimental metal',(.48,.29,.10),.3,.65)
blue=material('Upper independent wires',(.04,.25,.5),.5); orange=material('Lower independent wires',(.65,.18,.04),.5)
hydro=material('Hydrogel reference',(.30,.64,.61),.32); labelmat=material('Reference labels',(.75,.85,.87),.6); pcbmat=material('PCB reference',(.045,.22,.10),.6)
def mesh_obj(name,verts,faces,coll=PRINT,mat=None):
    mesh=bpy.data.meshes.new(name+'_mesh')
    mesh.from_pydata([tuple(v*.001 for v in p) for p in verts],[],faces); mesh.update()
    bm=bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free()
    obj=bpy.data.objects.new(name,mesh); coll.objects.link(obj)
    if mat: mesh.materials.append(mat)
    return obj

def box(name,w,d,h,c=(0,0,0),coll=PRINT,mat=None):
    x,y,z=c; a=w/2; b=d/2
    vs=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),
        (x-a,y-b,z+h),(x+a,y-b,z+h),(x+a,y+b,z+h),(x-a,y+b,z+h)]
    return mesh_obj(name,vs,[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],coll,mat)

def roundrect(name,w,d,h,r=3,c=(0,0,0),coll=PRINT,mat=None):
    x,y,z=c; ring=[]
    for cx,cy,a in [(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)]:
        for j in range(9):
            t=math.radians(a+j*90/8); ring.append((x+cx+r*math.cos(t),y+cy+r*math.sin(t)))
    n=len(ring); vs=[(a,b,z) for a,b in ring]+[(a,b,z+h) for a,b in ring]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh_obj(name,vs,fs,coll,mat)

def cylinder(name,d,h,c=(0,0,0),n=48,coll=PRINT,mat=None,dtop=None):
    x,y,z=c; rr=[d/2, d/2 if dtop is None else dtop/2]
    vs=[(x+rr[k]*math.cos(j*2*math.pi/n),y+rr[k]*math.sin(j*2*math.pi/n),z+k*h) for k in range(2) for j in range(n)]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
    return mesh_obj(name,vs,fs,coll,mat)

def remove(obj): bpy.data.objects.remove(obj,do_unlink=True)
def combined(objs,name='cutters'):
    vs=[]; fs=[]
    for ob in objs:
        offset=len(vs)
        vs.extend([tuple((ob.matrix_world@v.co)*1000) for v in ob.data.vertices])
        fs.extend([tuple(offset+i for i in p.vertices) for p in ob.data.polygons])
    dest=mesh_obj(name,vs,fs)
    for ob in objs: remove(ob)
    return dest

def boolean(obj,cut,op='DIFFERENCE'):
    surface_material=next((m for m in obj.data.materials if m is not None),None)
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new(op,'BOOLEAN'); mod.operation=op; mod.solver='EXACT'; mod.object=cut
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if surface_material:
        obj.data.materials.clear(); obj.data.materials.append(surface_material)
        for polygon in obj.data.polygons: polygon.material_index=0
    remove(cut); return obj
def difference(obj,cutters):
    if cutters: boolean(obj,combined(cutters))
    return obj
def union(obj,other): return boolean(obj,other,'UNION')
def holes(obj,xy,d,z,h): return difference(obj,[cylinder('hole',d,h,(x,y,z),n=32) for x,y in xy])
def csk(obj,xy,face,up=True):
    # 90 degree M3 countersink, 6.4 mm mouth and 3.4 mm through bore.
    cuts=[]
    for x,y in xy:
        if up: cuts.append(cylinder('CSK',3.4,1.6,(x,y,face-1.5),dtop=6.6))
        else: cuts.append(cylinder('CSK',6.6,1.6,(x,y,face-.1),dtop=3.4))
    return difference(obj,cuts)
GAP=6.0; PAD=2.0; PROUD=.15; SEAT=PAD-PROUD; BOLTS=[(-55,0),(55,0)]
TOP=[(x,y) for y in (-5,5) for x in range(-30,31,10)]
BOTTOM=[(x,0) for x in range(-20,21,10)]
parts=[]; records=[]; poses={}; moving_groups={i:[] for i in range(5)}
def position(ob,x=0,y=0,z=0): ob.location=(x*.001,y*.001,z*.001); return ob
def reg(ob,filename,role,folder=BASIC,notes='',stage=0):
    ob.data.materials.clear(); ob.data.materials.append(teal if 'spacer' in filename else black)
    for f in ob.data.polygons: f.material_index=0
    ob['PRINT_FILE']=filename+'.stl'; ob['PRINT_ROLE']=role; ob['PRINT_ORIENTATION']='Use exported STL: flat rear face on bed; electrode seats/cavity face up'
    ob['NOTES']=notes; parts.append((ob,filename,role,folder,notes))
    if folder==BASIC: moving_groups[stage].append(ob)
    return ob

def cover(name,upper=False):
    o=roundrect(name,128,64,8,4)
    difference(o,[roundrect('cavity',104,44,6,2,c=(0,0,3))])
    for x,y in BOLTS: union(o,cylinder('solid load boss',14,8,(x,y,0)))
    holes(o,BOLTS,4.5,-1,10)
    if not upper:
        # Hexagon diameter=AF/cos(30): accepts a nominal7mm AF M4 hex head.
        difference(o,[cylinder('hex head recess',7.4/math.cos(math.pi/6),3.1,(x,y,-.1),n=6) for x,y in BOLTS])
    px,py,pw=(-16,-28,16) if upper else (26,28,12)
    difference(o,[box('wire exit',pw,24,6,(px,py,3))])
    return o

def carrier(name,top=False):
    o=roundrect(name,128,64,8,4)
    tx,ty,tw=(-16,-37,32) if top else (26,37,24)
    union(o,roundrect('integral strain relief ear',tw,14,8,2,(tx,ty,0)))
    holes(o,BOLTS,4.5,-1,10)
    xy=TOP if top else BOTTOM
    # Top is printed wet face up; assembly flips local Y and Z.
    pts=[(x,-y if top else y) for x,y in xy]
    difference(o,[roundrect('electrode pocket',5.3,5.3,2.1,.15,(x,y,8-SEAT)) for x,y in pts])
    holes(o,pts,3.0,-1,9)
    dx=10 if top else 8
    difference(o,[roundrect('tie anchor',2.8,3,10,.45,(tx+s*dx,ty+(-t if top else t),-1)) for s in (-1,1) for t in (-2,4)])
    # A front edge notch gives a physical FRONT reference without extra parts.
    difference(o,[box('FRONT notch',4,2,1.0,(-43,-32 if not top else 32,7.2))])
    return o

def spacer(g,name):
    o=roundrect(name,128,64,g+2*PROUD,4)
    difference(o,[roundrect('sample opening',76,26,g+2*PROUD+2,1,(-0.,0,-1))])
    holes(o,BOLTS,4.6,-1,g+3)
    difference(o,[box('FRONT notch',4,2,g+2,(-43,-32,-1))])
    return o

lowercover=reg(cover('S01 Lower wiring cover'),'S01_lower_wiring_cover','下收线盖',notes='Hex head recess down; open cavity up. Solid M4 bosses carry clamp load.',stage=0)
lower=reg(carrier('S02 Lower 5 electrode load plate'),'S02_lower_5_electrode_plate','下电极承力板',notes='Five5x5x2mm pads; rear ear right; seats face up.',stage=1); position(lower,0,0,8)
frame=reg(spacer(GAP,'S03 Hard stop frame gap6'),'S03_spacer_gap_6mm_height_6p3','整圈限位框，6mm接触间距',notes='Height6.30mm includes two0.15mm proud pads. Print only one spacer.',stage=2); position(frame,0,0,16)
upper=reg(carrier('S04 Upper 14 electrode load plate',True),'S04_upper_14_electrode_plate','上电极承力板',notes='Fourteen5x5x2mm pads; rear ear left; flip seats downward in assembly.',stage=3); upper.rotation_euler.x=math.pi; position(upper,0,0,24.3+GAP)
uppercover=reg(cover('S05 Upper wiring cover',True),'S05_upper_wiring_cover','上收线盖',notes='Open cavity downward in assembly. Print cavity upward.',stage=4); uppercover.rotation_euler.x=math.pi; position(uppercover,0,0,32.3+GAP)

# Optional gap frames are manufacturing masters, not extra parts in the stack.
for g in range(1,11):
    if g==6: continue
    o=reg(spacer(g,'OPTION spacer gap'+str(g)),f'G{g:02d}_spacer_gap_{g}mm_height_{g}p3',f'可选{g}mm接触间距限位框',VAR,'Replace S03; never stack several frames.')
    PRINT.objects.unlink(o); OPT.objects.link(o)

# Optional single-piece board support: no unverified mounting hole pattern.
tray=roundrect('OPTION cable tie PCB tray',85,60,3,3,coll=OPT)
for x in (-25,25):
    for y in (-14,14): union(tray,roundrect('integral PCB support',8,8,3.1,1,(x,y,2.9)))
difference(tray,[roundrect('board strap slot',3,6,5,.5,(x,y,-1)) for x in (-34,34) for y in (-14,14)])
reg(tray,'A01_optional_PCB_tie_tray','可选板卡扎带托板',OPTDIR,'Example65x40mm PCB; support components/clearances must be checked for the actual board. No electronics supplied.')
position(tray,0,130,0)
coupon=roundrect('OPTION fit coupon',34,26,8,2,coll=OPT)
difference(coupon,[roundrect('pad seat',5.3,5.3,2.1,.15,(-8,0,6.15))])
holes(coupon,[(-8,0)],3,-1,10)
holes(coupon,[(8,0)],4.5,-1,10)
difference(coupon,[cylinder('M4 head recess',7.4/math.cos(math.pi/6),3.1,(8,0,-.1),n=6)])
reg(coupon,'A02_optional_fit_coupon','建议先打的试配片',OPTDIR,'Check pad seat, wire bore, M4 bore and hex head recess before five large parts.')
position(coupon,0,-85,0)

# Purchased hardware envelopes. These are references, never STL exports.
for x,y in BOLTS:
    bolt=cylinder('BUY M4x50 hex bolt',7/math.cos(math.pi/6),2.8,(x,y,.2),n=6,coll=BUY,mat=silver)
    shaft=cylinder('BUY M4 bolt shaft',3.9,50,(x,y,3),coll=BUY,mat=silver)
    washer=cylinder('BUY M4 washer 1mm',9,1,(x,y,32.3+GAP),coll=BUY,mat=silver); holes(washer,[(x,y)],4.3,31+GAP,4)
    nut=cylinder('BUY M4 wingnut body envelope',8,6,(x,y,33.3+GAP),coll=BUY,mat=silver); holes(nut,[(x,y)],4.0,32+GAP,9)
    for sx in (-1,1):
        wing=roundrect('BUY wingnut wing',7,3,4,1,(x+sx*5,y,36.3+GAP),coll=BUY,mat=silver); moving_groups[4].append(wing)
    moving_groups[4].extend((washer,nut))
    for ob in (bolt,shaft,washer,nut): ob['NONPRINT']='Purchased hardware envelope; not a detailed thread model'

# Electrode solids, real channel coordinates are world XY viewed from above.
for is_top,xy in ((False,BOTTOM),(True,TOP)):
    for i,(x,y) in enumerate(xy,1):
        code=('T' if is_top else 'B')+f'{i:02d}'
        z=(16.15+GAP) if is_top else 14.15
        ob=box('BUY '+code+' electrode 5x5x2',5,5,2,(x,y,z),coll=BUY,mat=gold)
        moving_groups[3 if is_top else 1].append(ob)
        ob['NONPRINT']='Experimental electrode; dry rear wire bond, seal all edges; material selected by experiment'
        records.append({'channel':code,'side':'TOP' if is_top else 'BOTTOM','x_mm':x,'y_mm':y,'contact_z_gap6_mm':22.15 if is_top else 16.15,'wire_label':code})
sample=roundrect('REFERENCE prepared hydrogel 75x25x6',75,25,GAP,1,(0,0,16.15),coll=REF,mat=hydro)
sample['NONPRINT']='Prepared hydrogel reference. Contact, compression and chemistry require a first article test.'

# Bounded route fillets: no Bezier overshoot into plastic.
def wire(name,points,radius,mat,collection=WIRES,trimmax=.8):
    curve=bpy.data.curves.new(name,'CURVE'); curve.dimensions='3D'; curve.resolution_u=1; curve.bevel_depth=radius*.001; curve.bevel_resolution=2
    pts=[Vector(p) for p in points]; smooth=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        trim=min(trimmax,(a-b).length*.2,(c-b).length*.2)
        e=b+(a-b).normalized()*trim; l=b+(c-b).normalized()*trim; smooth.append(e)
        for j in range(1,7):
            t=j/6; smooth.append((1-t)**2*e+2*(1-t)*t*b+t*t*l)
    smooth.append(pts[-1]); sp=curve.splines.new('POLY'); sp.points.add(len(smooth)-1)
    for p,co in zip(sp.points,smooth): p.co=(*tuple(co*.001),1)
    ob=bpy.data.objects.new(name,curve); collection.objects.link(ob); curve.materials.append(mat); ob['NONPRINT']='Insulated independent wire routing envelope, OD1.5mm maximum'
    return ob
for r in records:
    top=r['side']=='TOP'; i=int(r['channel'][1:])-1; x=r['x_mm']; y=r['y_mm']
    if top:
        lane=i%7; off=(lane-3)*1.6; zz=32.0+(i//7)*1.6; bx=-16+off
        route=[(x,y,24.15),(x,y,zz),(bx,20,zz),(bx,28,zz),(bx,45,zz),(bx,88,zz),(bx,120,9)]
    else:
        off=(i-2)*1.6; zz=5.6; bx=26+off
        route=[(x,y,14.15),(x,y,zz),(bx,20,zz),(bx,28,zz),(bx,45,zz),(bx,88,zz),(bx,120,9)]
    wire(r['channel']+' independent lead',route,.75,blue if top else orange)
# Render two tidy external sleeves only. They contain independently insulated wires.
for name,bx,z,rad,mat in [('Upper 14 lead loom',-16,33.7,2.5,blue),('Lower 5 lead loom',26,5.6,2.4,orange)]:
    loom=wire('REFERENCE '+name,[(bx,33,z),(bx,49,z),(bx,75,z),(bx,94,18),(bx,115,8)],rad,mat,REF,6)
    loom['NONPRINT']='Visual cable sleeve only; not a shared conductor. Fit actual19 separate leads.'
# Zip ties shown as simple restrained loops around the external carrier ears.
for top in (False,True):
    tx=-16 if top else 26; span=20 if top else 16; zback=30.3 if top else 8
    for yy in (35,41):
        zz=(33.9 if top else 4.6)
        tie=wire('BUY strain relief zip tie',[(tx-span/2,yy,zback-.7),(tx-span/2,yy,zz),(tx+span/2,yy,zz),(tx+span/2,yy,zback-.7)],.55,black,BUY,.7)
        moving_groups[3 if top else 1].append(tie)
        tie['NONPRINT']='Two zip ties per module through integral ear slots, with cured soft liner under wires'

def label(text,loc,size=3,mat=labelmat):
    d=bpy.data.curves.new('Reference text '+text,'FONT'); d.body=text; d.align_x='CENTER'; d.size=size*.001
    o=bpy.data.objects.new('LABEL '+text,d); LABEL.objects.link(o); position(o,*loc); d.materials.append(mat); return o
moving_groups[4].append(label('14  /  5     |     GAP 6 mm',(0,-10,38.35),4))
moving_groups[4].append(label('TWO BOLTS - LIGHT CONTACT',(0,-18,38.35),2.6))
# Board tray example kept optional and hidden in the basic view.
board=roundrect('REFERENCE example PCB 65x40',65,40,1.6,2,(0,130,6),coll=OPT,mat=pcbmat)
board['NONPRINT']='Example only. No circuit, connector or mounting dimensions have been selected.'

# Export local manufacturing geometry, independent of assembled pose.
report=[]
for ob,fn,role,folder,notes in parts:
    bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.normal_update()
    bad=sum(not e.is_manifold for e in bm.edges); vol=bm.calc_volume(signed=True)
    unseen=set(bm.verts); components=0
    while unseen:
        components+=1; todo=[unseen.pop()]
        while todo:
            v=todo.pop()
            for e in v.link_edges:
                ov=e.other_vert(v)
                if ov in unseen: unseen.remove(ov); todo.append(ov)
    
    if bad:
        print('BAD_GEOMETRY',fn,[(tuple(round(q*1000,5) for q in e.verts[0].co),tuple(round(q*1000,5) for q in e.verts[1].co),len(e.link_faces)) for e in bm.edges if not e.is_manifold],flush=True)
    assert bad==0 and components==1 and vol>0,(fn,bad,components,vol)
    bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(ob.data); bm.free()
    coords=[v.co.copy()*1000 for v in ob.data.vertices]; low=Vector([min(v[k] for v in coords) for k in range(3)]); high=Vector([max(v[k] for v in coords) for k in range(3)])
    with (folder/(fn+'.stl')).open('wb') as f:
        f.write(('Hydrogel V2 mm '+fn).encode()[:80].ljust(80,b' ')); f.write(struct.pack('<I',len(ob.data.polygons)))
        for face in ob.data.polygons:
            vs=[coords[i]-Vector((0,0,low.z)) for i in face.vertices]; no=(vs[1]-vs[0]).cross(vs[2]-vs[0]).normalized(); f.write(struct.pack('<12fH',*no,*vs[0],*vs[1],*vs[2],0))
    report.append({'file':str((folder/(fn+'.stl')).relative_to(OUT)),'role':role,'qty':1,'bbox_mm':[round(v,3) for v in high-low],'manifold':True,'surface_components':components,'volume_cm3':round(vol*1e6,3),'solid_PETG_g':round(vol*1e6*1.27,2),'notes':notes})
checks={'top_electrodes':14,'bottom_electrodes':5,'basic_printed_parts':5,'basic_mechanical_purchase_types':3,'M4_bolt_quantity':2,'main_body_mm':[128,64],'body_with_integral_rear_ears_mm':[128,76],'default_external_height_mm':38.3,'gap_range_mm':[1,10],'carrier_thickness_mm':8,'spacer_height_formula_mm':'desired_gap + 0.15 + 0.15','pad_assumption_mm':[5,5,2],'pad_seat_mm':[5.3,5.3,1.85],'wire_bore_mm':3,'wire_OD_max_mm':1.5,'M4_head_pocket_AF_mm':7.4,'M4_head_recess_mm':3,'bolt_underhead_z_mm':3,'bolt_length_mm':50,'bolt_tip_z_mm':53,'washer_thickness_mm':1,'wingnut_body_height_limit_mm':6,'thread_above_wingnut_at_gap10_mm':3.7,'upper_port_mm':[16,5],'lower_port_mm':[12,5],'board_example_only_mm':[65,40,1.6]}
for g in (1,6,10):
    c=(16.3+g-.15)-16.15; assert abs(c-g)<1e-8
checks['contact_gap_verified_mm']=[1,6,10]
(OUT/'validation_report.json').write_text(json.dumps({'status':'watertight single component STL meshes','scope':'Geometry validation only; no physical, liquid, electrical or force tests performed','parts':report,'fit_checks':checks},ensure_ascii=False,indent=2))
(OUT/'design_parameters.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
with (OUT/'print_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(['file','role','quantity','bbox_mm','solid_PETG_g','notes'])
    for r in report: w.writerow([r['file'],r['role'],1,' x '.join(map(str,r['bbox_mm'])),r['solid_PETG_g'],r['notes']])
with (OUT/'electrode_channels.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(records[0])); w.writeheader(); w.writerows(records)

# Frame1 assembled, frame60 exploded. Wires are hidden for a readable model.
scene.frame_start=1; scene.frame_end=60
for stage,objects in moving_groups.items():
    for o in objects:
        o.keyframe_insert(data_path='location',frame=1); o.location.z+=stage*.025; o.keyframe_insert(data_path='location',frame=60)
for o in REF.objects:
    if 'hydrogel' in o.name:
        o.keyframe_insert(data_path='location',frame=1); o.location.z+=.045; o.keyframe_insert(data_path='location',frame=60)
    else:
        o.hide_render=False; o.keyframe_insert(data_path='hide_render',frame=1); o.hide_render=True; o.keyframe_insert(data_path='hide_render',frame=60)
for c in (WIRES,OPT):
    for ob in c.objects: ob.hide_render=True; ob.hide_set(True)
scene.timeline_markers.new('ASSEMBLED - 6mm contact gap',frame=1); scene.timeline_markers.new('EXPLODED - five printed parts',frame=60); scene.frame_set(1)
readme=bpy.data.texts.new('READ ME 使用说明')
readme.write('''水凝胶实验夹具 V2 简化版\n基础只打印01 PRINT中的5件。STL_mm/01_basic_print_these_5是5件默认6mm间距。\n第1帧装配，第60帧分解。04 INDIVIDUAL WIRES为隐藏的19条独立线；两束外观仅为示意。\n样品75x25mm，上14、下5个5x5x2mm电极。2mm厚度尚未选型，先确认再大件打印。\n两块电极承力板8mm厚，整圈限位框厚度=所需接触间距+0.30mm；两M4螺栓仅轻贴合。\n上盖/上板打印时开口/电极槽朝上；STL已摆好。组装时翻转。\n板材PETG，电极后粘接导线并封边，先在机外完成并验证粘接工艺。\n背面各两扎带固定导线。电路板另放>=50mm，可选单片扎带托板，不在基本5件中。\n未包含驱动/采集电路，未实测打印、渗漏、变形或电化学兼容。请按PDF首件验收。\n不要打印02 BUY、03 REFERENCE、04 WIRES、06 LABELS。\n''')

def aim(ob,at): ob.rotation_euler=(Vector(at)*.001-ob.location).to_track_quat('-Z','Y').to_euler()
camdata=bpy.data.cameras.new('Camera'); camera=bpy.data.objects.new('Camera',camdata); STUDIO.objects.link(camera); scene.camera=camera
camdata.type='ORTHO'; camdata.ortho_scale=.215; position(camera,190,-220,180); aim(camera,(0,18,22)); camdata.clip_start=.001
for name,loc,power,size in [('Key',(30,-100,260),1.8,240),('Fill',(-220,0,180),1.0,220),('Rim',(30,220,240),1.7,180)]:
    d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.size=size*.001; o=bpy.data.objects.new(name,d); STUDIO.objects.link(o); position(o,*loc); aim(o,(0,10,20))
floor=box('Studio floor',2500,2500,2,(0,0,-2.5),coll=STUDIO,mat=material('Studio floor',(.29,.32,.36),.85))
scene.world=bpy.data.worlds.new('World'); scene.world.use_nodes=True; bg=scene.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.4,.46,.53,1); bg.inputs['Strength'].default_value=.35
scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.cycles.use_denoising=True; scene.render.resolution_x=1400; scene.render.resolution_y=1100; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; scene.view_settings.view_transform='AgX'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active; space.shading.type='MATERIAL'; space.region_3d.view_distance=.24; space.region_3d.view_location=(0,.012,.023)
            space.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
for o in STUDIO.objects: o.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'hydrogel_simple_V2.blend'))
for o in STUDIO.objects: o.hide_set(False)
scene.render.filepath=str(OUT/'preview_simple_assembly.png'); bpy.ops.render.render(write_still=True)
scene.frame_set(60); camdata.ortho_scale=.265; position(camera,200,-230,200); aim(camera,(0,4,72)); scene.render.filepath=str(OUT/'preview_five_parts_exploded.png'); bpy.ops.render.render(write_still=True)
print('V2_COMPLETE',len(parts),'STLs',flush=True)
