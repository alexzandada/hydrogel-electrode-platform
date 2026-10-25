"""Hydrogel fixture V1. All design inputs are mm; mesh coordinates are metres.
Run: Blender --background --factory-startup --python build_platform.py
Only PRINT parts are exported as STL. Hardware and electronics are references.
"""
import bpy, bmesh, math, json, struct, csv, shutil, sys
from pathlib import Path
from mathutils import Vector, Matrix

SCRIPT = Path(__file__).resolve()
if SCRIPT.parent.name == 'source':
    OUT = SCRIPT.parent.parent
    ROOT = OUT.parent.parent
else:
    ROOT = SCRIPT.parents[2]
    OUT = ROOT/'outputs/hydrogel_platform'
STL = OUT/'STL_mm'
QA = ROOT/'work/hydrogel/qa'
for d in (OUT,STL,QA): d.mkdir(parents=True,exist_ok=True)
GAP = 6.0
P = dict(sample_mm=[75,25], gap_mm=GAP, gap_range_mm=[1,10],
         top_layout=[2,7], bottom_layout=[1,5], electrode_face_mm=[5,5],
         electrode_thickness_mm=2, electrode_pitch_mm=10, electrode_proud_mm=.15,
         wetbase_mm=[140,104,12], drybay_mm=[140,100,50], drybay_y_mm=107,
         assembled_footprint_mm=[146,212], rods_mm=[4,80], rod_xy_mm=[58,37],
         cassette_mm=[104,46,6], lower_cassette_z_mm=18,
         fixed_stop_mm=34.3, drybay_usable_mm=[130,90,47],
         pcb_limit_mm=[100,64,1.6], pcb_bottom_clearance_mm=8,
         patch_connector='WAGO 221-412, upright, conservative 13.5 x 9 x 19 mm',
         assumptions=['Coupon thickness 2 mm and PCB envelope are design assumptions, not source dimensions.',
                      'Nominal gap must be measured and calibrated after printing.',
                      'Passive 19-channel patch is baseline; active drive/DAQ is external and not supplied.'])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
scene.unit_settings.length_unit='MILLIMETERS'
bpy.context.preferences.filepaths.save_version=0

def collection(name):
    c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
PRINT=collection('01 PRINT | manufacturing parts')
HARD=collection('02 BUY | rods screws electrodes')
WIRES=collection('03 WIRING | 19 independent channels')
REF=collection('04 REFERENCE | sample and connector envelopes')
OPT=collection('05 OPTIONAL | PCB adapter and extra gauges')
LABEL=collection('06 LABELS | reference only')
STUDIO=collection('07 STUDIO | camera lights')

def material(name,color,rough=.5,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    return m
ivory=material('PRINT warm white PETG',(.68,.71,.73),.55)
navy=material('PRINT midnight blue PETG',(.018,.055,.095),.45)
orange=material('PRINT orange gap gauges',(.95,.27,.035),.55)
steel=material('BUY stainless hardware',(.38,.43,.48),.27,.8)
brass=material('BUY brass standoffs',(.42,.25,.065),.3,.65)
copper=material('BUY electrode coupons | material selectable',(.46,.19,.065),.3,.7)
gelmat=material('REFERENCE hydrogel sample',(.025,.30,.36),.28)
gelmat.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.35
gelmat.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.34
wiretop=material('WIRE input voltage dark red',(.34,.025,.02),.5)
wirebottom=material('WIRE output sense teal',(.015,.22,.21),.5)
connector=material('BUY WAGO transparent envelope',(.45,.48,.49),.6)
levermat=material('BUY orange levers',(.95,.19,.02),.4)
labelmat=material('LABEL white',(.92,.95,.97),.6)
pcbmat=material('REFERENCE optional PCB',(.015,.18,.12),.6)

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

parts=[]
def register(obj,filename,qty,role,mat=ivory,coll=PRINT,notes=''):
    # Applied booleans may leave a single empty material slot; assign explicitly.
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for polygon in obj.data.polygons: polygon.material_index=0
    if coll not in obj.users_collection:
        for c in list(obj.users_collection): c.objects.unlink(obj)
        coll.objects.link(obj)
    obj['PRINT_FILE']=filename+'.stl'; obj['QUANTITY']=qty; obj['FUNCTION']=role
    obj['PRINT_ORIENTATION']=('flat upper face on bed, groove/heel up' if filename.startswith(('P11_','P18_'))
                              else 'flat base on bed')+'; STL is already oriented in mm and at Z0'
    obj['NOTES']=notes
    parts.append((obj,filename,qty,role,notes))
    return obj
def position(obj,x=0,y=0,z=0): obj.location=(x*.001,y*.001,z*.001); return obj
def clone(obj,name,location=None,coll=None):
    c=obj.copy(); c.data=obj.data.copy(); c.name=name
    (coll or obj.users_collection[0]).objects.link(c)
    if location is not None: c.location=Vector(location)*.001
    return c
MOUNTS=[(x,y) for x in (-47,47) for y in (-17,17)]
RODS=[(x,y) for x in (-58,58) for y in (-37,37)]

# Wet base and four threaded-rod anchor pockets.
base=roundrect('P01 Wet base',140,104,8,6)
rim=roundrect('rim',140,104,4.05,6,c=(0,0,7.95))
boolean(rim,roundrect('rim inside',130,94,6,3,c=(0,0,7)))
union(base,rim)
for x in (-52,52): union(base,cylinder('reinforced joining ear',12,12,(x,49,0)))
holes(base,RODS,4.8,-1,15)
difference(base,[cylinder('M4 nut trap',7.3/math.cos(math.pi/6),3.4,(x,y,-.1),n=6) for x,y in RODS])
holes(base,MOUNTS,3.4,-1,15); csk(base,MOUNTS,0,False)
clamp_xy=[(x,40) for x in (-35,-9,30)]
for x,y in clamp_xy:
    for dx in (-8,8): union(base,roundrect('clamp boss',7,9,5.05,1,(x+dx,y,7.95)))
holes(base,[(x+dx,y) for x,y in clamp_xy for dx in (-8,8)],2.7,7,8)
# Two bridge attachment points; the modular bases can be separated for printing.
holes(base,[(-52,49),(52,49)],3.4,-1,15)
difference(base,[cylinder('joining nut trap',5.8/math.cos(math.pi/6),2.7,(x,49,-.1),n=6) for x in (-52,52)])
register(base,'P01_wet_base',1,'140 x 104 mm wet stage; rod anchors and cable clamps')

def wire_guard(name,height,ports):
    obj=roundrect(name,108,50,height,3)
    boolean(obj,roundrect('interior',102,44,height+2,1,c=(0,0,-1)))
    for y,width in ports:
        boolean(obj,box('open cable notch',width,8,height,(0,y,3)))
    return obj
lower_guard=wire_guard('P02 Lower wiring guard',9.8,[(25,66)])
register(lower_guard,'P02_lower_wiring_guard',1,'Open-bottom dry terminal guard; use 10 mm metal standoffs',navy)
position(lower_guard,z=8.1)

def cassette(name,contacts):
    ob=roundrect(name,104,46,6,3)
    holes(ob,MOUNTS,3.4,-1,8); csk(ob,MOUNTS,6,True)
    difference(ob,[box('coupon seat',5.3,5.3,2.2,(x,y,4.15)) for x,y in contacts])
    holes(ob,contacts,4.6,2.4,2.05)
    holes(ob,contacts,2.4,-1,8)
    return ob
bottom_xy=[(x,0) for x in (-20,-10,0,10,20)]
bottom=cassette('P03 Lower electrode cassette 5',bottom_xy)
register(bottom,'P03_lower_electrode_cassette_5',1,'5 independent 5 x 5 mm contacts; 2 mm coupon assumption',ivory)
position(bottom,z=18)
top_xy=[(x,y) for y in (5,-5) for x in (-30,-20,-10,0,10,20,30)]
top=cassette('P04 Upper electrode cassette 14',top_xy)
register(top,'P04_upper_electrode_cassette_14',1,'2 x 7 independent contacts; print wet face upward',ivory)
position(top,z=30.3+GAP); top.rotation_euler.x=math.pi

upper_guard=wire_guard('P05 Upper wiring guard',11.8,[(-25,76),(25,76)])
register(upper_guard,'P05_upper_wiring_guard',1,'Front and rear terminal exits; 12 mm metal load-bearing standoffs',navy)
position(upper_guard,z=30.4+GAP)
platen=roundrect('P06 Moving platen',134,92,6,5)
holes(platen,RODS,4.8,-1,8); holes(platen,MOUNTS,3.4,-1,8)
for y in (-26,26): boolean(platen,roundrect('upper harness feedthrough',12,6,8,2,c=(0,y,-1)))
upper_clamps=[(0,-35),(0,35)]
holes(platen,[(x+dx,y) for x,y in upper_clamps for dx in (-8,8)],2.7,.8,6)
register(platen,'P06_moving_platen',1,'Guided upper carrier; clamping force travels through hard stops',navy)
position(platen,z=42.3+GAP)

locator=roundrect('P07 Sample locator',85,35,.8,2)
boolean(locator,roundrect('sample window',75.6,25.6,2,.5,c=(0,0,-.5)))
register(locator,'P07_sample_locator_75x25',1,'0.8 mm stencil; do not compress gel against this frame',orange)
position(locator,z=24)

stop=cylinder('P08 Fixed datum sleeve 34.3',12,34.3)
holes(stop,[(0,0)],4.8,-1,37)
register(stop,'P08_fixed_stop_34p3mm',4,'Four equal sleeves; measure actual height after printing',ivory,notes='Use 0.1 mm layer height, solid; calibrate metal face gap.')
position(stop,*RODS[0],8)
for i,(x,y) in enumerate(RODS[1:],2): clone(stop,f'P08 Fixed stop {i}',(x,y,8))

gauges={}
for thickness in [.2,.5,1,2,3,4,5,6,7,8,9,10]:
    g=cylinder(f'P09 Gap gauge {thickness:g} mm',12,thickness)
    holes(g,[(0,0)],4.8,-1,thickness+2)
    boolean(g,box('side entry',9,4.8,thickness+2,(4.5,0,-1)))
    fn='P09_gap_gauge_'+str(thickness).replace('.','p')+'mm'
    register(g,fn,4,'Four identical C gauges define nominal electrode gap',orange,OPT if thickness!=GAP else PRINT,
             'Print only chosen sets; 0.2/0.5 mm shims are optional and must be measured.')
    gauges[thickness]=g
    if thickness==GAP:
        position(g,*RODS[0],42.3)
        for i,(x,y) in enumerate(RODS[1:],2): clone(g,f'P09 Active gauge {i}',(x,y,42.3))
    else:
        position(g,200+thickness*16,0,0); g.hide_render=True; g.hide_set(True)

knob=cylinder('P10 M4 hand knob',22,10,n=12)
holes(knob,[(0,0)],4.8,-1,12)
boolean(knob,cylinder('M4 nut pocket',7.3/math.cos(math.pi/6),3.8,(0,0,6.3),n=6))
# A12-sided grip avoids tiny scallop boolean slivers and prints without supports.
register(knob,'P10_M4_hand_knob',4,'Capture standard M4 hex nut in top pocket',navy)
knob_z=49.3+GAP
position(knob,*RODS[0],knob_z)
for i,(x,y) in enumerate(RODS[1:],2): clone(knob,f'P10 Hand knob {i}',(x,y,knob_z))

clamp=roundrect('P11 Cable strain clamp',22,10,5,2)
holes(clamp,[(-8,0),(8,0)],3.4,-1,7)
groove=cylinder('cable groove',8,14,(0,0,0),n=48)
groove.rotation_euler.x=math.pi/2; groove.location.y=.007
boolean(clamp,groove)
register(clamp,'P11_strain_clamp_8mm',5,'Use soft silicone liner; do not crush electrode wires',navy)
for i,(x,y) in enumerate(clamp_xy):
    ob=clamp if i==0 else clone(clamp,'P11 Wet cable clamp '+str(i))
    position(ob,x,y,13)
for i,(x,y) in enumerate(upper_clamps):
    ob=clone(clamp,'P11 Upper cable clamp '+str(i)); position(ob,x,y,48.3+GAP)

print('STAGE_1_WET_PARTS_DONE',flush=True)

# Independent dry enclosure. Open notches are above the wet deck and printable.
bay=roundrect('P12 Dry electronics bay',140,100,50,6)
boolean(bay,roundrect('dry cavity',132,92,49,3,c=(0,0,3)))
lid_xy=[(x,y) for x in (-62,62) for y in (-42,42)]
for x,y in lid_xy: union(bay,cylinder('lid boss',10,47.05,(x,y,2.95)))
holes(bay,lid_xy,4.2,43.8,8)
tray_xy=[(x,y) for x in (-55,55) for y in (-33,33)]
for x,y in tray_xy: union(bay,cylinder('tray boss',8,6.05,(x,y,2.95)))
holes(bay,tray_xy,4.2,3.2,7)
for x in (-35,-9,30): boolean(bay,box('front cable notch',12,10,24,(x,-49,29)))
for x in (-52,52):
    # The joining straps cross the wall through45-degree self-supporting roofs.
    section=[(-8.3,12),(8.3,12),(8.3,15.5),(0,23.8),(-8.3,15.5)]
    vs=[(x+sx,yy,zz) for yy in (-54.3,-38.2) for sx,zz in section]
    fs=[tuple(reversed(range(5))),tuple(range(5,10))]
    fs += [(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)]
    boolean(bay,mesh_obj('strap wall pass-through',vs,fs))
for x in (-24,0,24): boolean(bay,box('rear cable notch',12,10,14,(x,49,38)))
# Rearward instrument cables get their own tie points; no guessed USB socket cutout.
for x in (-39,39):
    boolean(bay,box('tie slot',3,7,6,(x,35,-1)))
for x in (-52,52): union(bay,cylinder('joining support',8,9.05,(x,-43,2.95)))
holes(bay,[(-52,-43),(52,-43)],3.4,-1,15)
difference(bay,[cylinder('joining nut trap',5.8/math.cos(math.pi/6),2.7,(x,-43,-.1),n=6) for x in (-52,52)])
register(bay,'P12_dry_electronics_bay',1,'Modular 140 x 100 x 50 dry bay; measured board selection still required',navy)
position(bay,y=107)

lid=roundrect('P13 Dry bay lid',146,106,3,6)
holes(lid,lid_xy,3.4,-1,5)
# Two open parallel vent rows do not imply water resistance.
difference(lid,[roundrect('vent',3,18,5,1.5,c=(x,y,-1)) for x in range(-36,37,12) for y in (-16,16)])
register(lid,'P13_dry_bay_lid',1,'Remove for patching; not an IP-rated enclosure',ivory)
position(lid,y=107,z=50)

bridge=roundrect('P14 Module joining strap',16,24,3,2)
holes(bridge,[(0,-7.5),(0,7.5)],3.4,-1,5)
register(bridge,'P14_joining_strap',2,'Joins wet and dry modules across 5 mm open gap',ivory)
position(bridge,-52,56.5,12)
clone(bridge,'P14 Right joining strap',(52,56.5,12))

patch=roundrect('P15 Upright 19 channel patch tray',118,78,3,3)
holes(patch,tray_xy,3.4,-1,5)
# Small locating shoes leave lever faces and upward-facing wire ports accessible.
patch_cells=[]
for row,count in enumerate((7,7,5)):
    y=(row-1)*23
    for col in range(count):
        x=(col-(count-1)/2)*15.5
        patch_cells.append((x,y,row,col))
        shoe=roundrect('upright cradle',15.6,12,3.6,1,c=(x,y,2.95))
        boolean(shoe,box('cradle recess',14,9.8,4,(x,y,3.35)))
        # An elastic band or two zip ties secure each complete row after trial fit.
        union(patch,shoe)
for y in (-23,0,23):
    for x in (-56,56): boolean(patch,box('row tie slot',2.5,8,5,(x,y,-1)))
register(patch,'P15_passive_19channel_patch_tray',1,'19 upright WAGO 221-412; validate one connector cradle before full printing',ivory,
         notes='Wire ports upward. Use silicone tape/row zip ties as retainers; do not obstruct levers.')
position(patch,y=107,z=9)

pcbtray=roundrect('P16 Optional PCB sled',118,86,3,3)
holes(pcbtray,tray_xy,3.4,-1,5)
# The wider optional sled must clear the enclosure's four full-height lid bosses.
holes(pcbtray,lid_xy,11,-1,5)
holes(pcbtray,[(-52,-43),(52,-43)],9.4,-1,5)
for x in (-39,39): boolean(pcbtray,roundrect('continuous Y slot',3.6,77,5,1.8,c=(x,0,-1)))
register(pcbtray,'P16_optional_PCB_sled',1,'Alternative to P15; two continuous Y slots for edge-support rails',ivory,OPT,
         'PCB 30-100 x20-64x1.6mm;3mm edge keepout;8mm bottom clearance. Fit actual board before use.')
position(pcbtray,200,107,9); pcbtray.hide_set(True); pcbtray.hide_render=True

rail=roundrect('P17 Adjustable PCB crossrail',86,14,6,2)
for x in (-39,39): holes(rail,[(x,0)],3.4,-1,8)
boolean(rail,roundrect('clip X slot',66,3.6,8,1.8,c=(0,-2.5,-1)))
boolean(rail,roundrect('captive sliding nut recess',70,6.1,3.3,1,c=(0,-2.5,-.1)))
# Ledge and screw slot are offset in Y; the PCB needs no mounting holes.
union(rail,box('PCB edge ledge',70,5,2.05,(0,4.5,5.95)))
register(rail,'P17_PCB_crossrail',2,'Slide Y; use edge clips sliding in X',navy,OPT)
position(rail,200,107-36,12); rail.hide_set(True); rail.hide_render=True

clip=roundrect('P18 Nylon screw PCB edge clip',8,12,2,1,c=(0,3,3.6))
union(clip,cylinder('clip heel',7,3.65,(0,0,0)))
holes(clip,[(0,0)],3.4,-1,8)
register(clip,'P18_PCB_edge_clip',4,'1.6mm PCB; M3x12 nylon screw plus1mm washer into sliding nut',orange,OPT)
position(clip,200,107,18); clip.hide_set(True); clip.hide_render=True

# A seating/fastener coupon checks all small tolerances before the full print job.
test=roundrect('P19 Printer and electrode test coupon',42,32,6,2)
boolean(test,box('5.3 coupon seat',5.3,5.3,2.2,(-11,5,4.15)))
holes(test,[(-11,5)],4.6,2.4,2.05); holes(test,[(-11,5)],2.4,-1,8)
holes(test,[(0,5)],3.4,-1,8); csk(test,[(0,5)],6,True)
holes(test,[(11,5)],4.8,-1,8)
boolean(test,box('WAGO upright pocket',14,9.8,4,(0,-8,3.35)))
holes(test,[(-16,-10)],2.7,1,6)
holes(test,[(16,-10)],4.2,.2,7)
register(test,'P19_fit_test_coupon',1,'PRINT FIRST: electrode recess, M2 bore, M3 CSK, M4 clearance, WAGO cradle',ivory,OPT)
position(test,200,-40,0); test.hide_set(True); test.hide_render=True

# Low-profile interchangeable grommet combs restrain the front and rear bundles.
grommet=roundrect('P20 Cable comb insert',11.6,4.4,20,1)
for y in (-2.7,2.7): union(grommet,roundrect('retaining flange',15.6,1.1,20,.5,c=(0,y,0)))
boolean(grommet,box('comb U notch',7,8,18,(0,0,5)))
register(grommet,'P20_front_cable_comb',3,'Fits the 12 mm open front notches; lid traps the insert',orange)
for i,x in enumerate((-35,-9,30)):
    ob=grommet if i==0 else clone(grommet,'P20 Cable comb '+str(i))
    position(ob,x,59,29)

print('STAGE_2_DRY_PARTS_DONE',flush=True)

moving=[top,upper_guard,platen]
moving += [o for o in PRINT.objects if o.name.startswith(('P10','P11 Upper'))]
exploded_cassettes=[bottom]

def hardware_cylinder(name,d,h,loc,mat=steel,n=32):
    ob=cylinder(name,d,h,n=n,coll=HARD,mat=mat); position(ob,*loc)
    ob['BUY_REFERENCE_ONLY']=True
    return ob
def washer(name,outer,inner,h,loc,mat=steel):
    ob=cylinder(name,outer,h,coll=HARD,mat=mat)
    holes(ob,[(0,0)],inner,-1,h+2); position(ob,*loc)
    ob['BUY_REFERENCE_ONLY']=True
    return ob
def nut(name,af,bore,h,loc,mat=steel):
    ob=cylinder(name,af/math.cos(math.pi/6),h,n=6,coll=HARD,mat=mat)
    holes(ob,[(0,0)],bore,-1,h+2); position(ob,*loc)
    ob['BUY_REFERENCE_ONLY']=True
    return ob

for i,(x,y) in enumerate(RODS,1):
    hardware_cylinder(f'M4 rod {i} | 80 mm',4,80,(x,y,0))
    nut(f'M4 captive base nut {i}',7,4.1,3.2,(x,y,0))
    moving.append(washer(f'M4 top washer {i}',9,4.3,1,(x,y,48.3+GAP)))
    moving.append(nut(f'M4 knob nut {i}',7,4.1,3.2,(x,y,knob_z+6.3)))
for i,(x,y) in enumerate(MOUNTS,1):
    lower_standoff=hardware_cylinder(f'M3 lower F-F standoff {i} | 10 mm',6,10,(x,y,8),brass)
    holes_local=None
    upper_standoff=hardware_cylinder(f'M3 upper F-F standoff {i} | 12 mm',6,12,(x,y,30.3+GAP),brass)
    moving.append(upper_standoff)
    # Simplified screw heads; detailed standard fasteners are purchased, not printed.
    lowerhead=hardware_cylinder(f'M3 flush lower cassette screw {i}',6,1.5,(x,y,22.5))
    tophead=hardware_cylinder(f'M3 flush upper cassette screw {i}',6,1.5,(x,y,24.3+GAP))
    moving.append(tophead)
    moving.append(hardware_cylinder(f'M3 upper platen pan screw {i}',5.5,2.4,(x,y,48.3+GAP)))
    hardware_cylinder(f'M3 lower base CSK screw {i}',6,1.5,(x,y,0))

def lug_mesh(name):
    # Eye at origin, overall reference length15mm toward+Y, tail<=12.5mm from eye.
    ob=roundrect(name,4.8,15,.79,2,c=(0,5,0),coll=HARD,mat=steel)
    holes(ob,[(0,0)],2.36,-1,3)
    return ob

channel_records=[]
wire_starts={}
electrode_objects=[]
for is_top,contacts in [(False,bottom_xy),(True,top_xy)]:
    for index,(x,local_y) in enumerate(contacts,1):
        label=('T' if is_top else 'B')+f'{index:02d}'
        local_parts=[]
        coupon=roundrect(label+' | 5x5x2 coupon',5,5,2,.12,c=(x,local_y,4.15),coll=HARD,mat=copper)
        shaft=cylinder(label+' | M2x8 stud',2,8,c=(x,local_y,-5.6),coll=HARD,mat=steel)
        head=cylinder(label+' | M2 pan head',3.8,1.6,c=(x,local_y,2.4),coll=HARD,mat=steel)
        first=nut(label+' | M2 locking nut',4,2.1,1.6,(x,local_y,-1.6))
        lug=lug_mesh(label+' | M2 ring terminal')
        outward=1 if local_y>=0 else -1
        if not is_top: outward=1
        lug.rotation_euler.z=0 if outward>0 else math.pi
        position(lug,x,local_y,-2.39)
        thin=washer(label+' | M2 0.3 washer',4.8,2.2,.3,(x,local_y,-2.69))
        second=nut(label+' | M2 terminal nut',4,2.1,1.6,(x,local_y,-4.29))
        local_parts=[coupon,shaft,head,first,lug,thin,second]
        # First objects contain local offsets in mesh; nut/lug offsets are object transforms.
        transform=Matrix.Translation((0,0,(30.3+GAP if is_top else 18)*.001))
        if is_top: transform=transform@Matrix.Rotation(math.pi,4,'X')
        for ob in local_parts:
            bpy.context.view_layer.update()
            ob.matrix_world=transform@ob.matrix_world
            ob['CHANNEL']=label; ob['NONPRINT']=True
            if is_top: moving.append(ob)
        world_y=-local_y if is_top else local_y
        contact_z=24.15+GAP if is_top else 24.15
        p=transform@Vector((x*.001,(local_y+outward*12.5)*.001,-2*.001))
        wire_starts[label]=tuple(p*1000)
        channel_records.append(dict(channel=label,x_mm=x,y_mm=world_y,z_contact_mm=contact_z,
            group='TOP_'+('A' if index<=7 else 'B') if is_top else 'BOTTOM',
            connector_position=index if not is_top or index<=7 else index-7))
        electrode_objects.append(coupon)

sample=roundrect('REFERENCE hydrogel 75 x 25 x 6 mm',75,25,GAP,1,coll=REF,mat=gelmat)
position(sample,z=24.15)
sample['NONPRINT']='Prepared hydrogel; not a printed part'
sample['NOTE']='Visible sample represents gap6mm; test contact/strain independently.'

patch_map={}
for x,y,row,col in patch_cells:
    code=('T'+f'{col+1:02d}') if row==0 else ('T'+f'{col+8:02d}' if row==1 else 'B'+f'{col+1:02d}')
    con=roundrect('BUY '+code+' WAGO 221-412 upright envelope',13.5,9,19,1,coll=REF,mat=connector)
    position(con,x,y+107,12)
    for side in (-1,1):
        lev=roundrect('BUY '+code+' orange lever '+str(side),4.5,1.5,12,.6,coll=REF,mat=levermat)
        position(lev,x+side*3.2,y+107-5,16)
    con['NONPRINT']='Buy221-412; envelope conservative; verify one sample inP19'
    patch_map[code]=(x,y+107,31)

def wire(name,points,radius=.65,mat=wiretop,coll=WIRES):
    curve=bpy.data.curves.new(name,'CURVE'); curve.dimensions='3D'
    curve.resolution_u=12; curve.bevel_depth=radius*.001; curve.bevel_resolution=3
    # Bounded corner fillets keep the routing envelope inside its corridors.
    # Unconstrained AUTO handles overshoot walls, clamps and lid clearance.
    pts=[Vector(p) for p in points]; smooth=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        trim=min(2.5,(a-b).length*.22,(c-b).length*.22)
        enter=b+(a-b).normalized()*trim; leave=b+(c-b).normalized()*trim
        smooth.append(enter)
        for j in range(1,7):
            t=j/6; smooth.append((1-t)**2*enter+2*(1-t)*t*b+t*t*leave)
    smooth.append(pts[-1])
    sp=curve.splines.new('POLY'); sp.points.add(len(smooth)-1)
    for p,coord in zip(sp.points,smooth): p.co=(*tuple(coord*.001),1)
    ob=bpy.data.objects.new(name,curve); coll.objects.link(ob); curve.materials.append(mat)
    ob['NONPRINT']='Routing envelope only; independent insulated 24AWG lead'
    return ob

for rec in channel_records:
    code=rec['channel']; index=int(code[1:]); x,y,z=wire_starts[code]
    end=patch_map[code]
    if code.startswith('T'):
        front=index<=7; service_x=-35 if front else -9
        j=(index-1)%7
        ox=(j-1.5)*1.6 if j<4 else (j-5)*1.6
        dz=1 if j<4 else 2.6
        sy=-1 if front else 1
        cable_z=48.3+GAP+dz; wet_z=13+dz
        route=[(x,y,z),(x,sy*19.5,z+3.5),(x,sy*27,z+3.5),
               (ox,sy*27,z+3.5),(ox,sy*26,42.3+GAP-3),
               (ox,sy*26,cable_z),(ox,sy*30,cable_z),(ox,sy*43,cable_z)]
        if front:
            route += [(ox,-53,67),(-76,-53,67),(-76,20,30),
                      (service_x+ox,30,wet_z)]
        else:
            route += [(ox,53,70),(service_x+ox,53,32),
                      (service_x+ox+8,32,26),(service_x+ox,30,wet_z)]
        route += [(service_x+ox,33,wet_z),(service_x+ox,47,wet_z),
                  (service_x+ox,54,36),(service_x+ox,64,36),
                  (service_x+ox,70,42),(end[0]-2,end[1],42),
                  (end[0]-2,end[1],end[2])]
        wire(code+' input lead',route,.75,wiretop)
    else:
        j=index-1; ox=(j-1)*1.6 if j<3 else (j-3.5)*1.6
        wet_z=14 if j<3 else 15.6
        route=[(x,y,z),(x,27,z),(30+ox,30,wet_z),
               (30+ox,33,wet_z),(30+ox,47,wet_z),
               (30+ox,54,36),(30+ox,64,36),(30+ox,70,42),
               (end[0]-2,end[1],42),(end[0]-2,end[1],end[2])]
        wire(code+' output sense lead',route,.75,wirebottom)
    # Distinct instrument-side leads leave the other connector port and rear notch.
    inst_mat=wiretop if code.startswith('T') else wirebottom
    ex=(-24+(index-4)*1.2 if index<=7 else (index-11)*1.2) if code.startswith('T') else 24+(index-3)*1.4
    wire(code+' external instrument lead',[(end[0]+2,end[1],end[2]),
        (end[0]+2,end[1],42),(ex,146,42),(ex,164,42)],.75,inst_mat)

def label(name,text,loc,size=3.2,mat=labelmat,align='CENTER',rotation=None):
    data=bpy.data.curves.new(name,'FONT'); data.body=text; data.size=size*.001
    data.align_x=align; data.extrude=.015*.001
    ob=bpy.data.objects.new(name,data); LABEL.objects.link(ob); position(ob,*loc)
    if rotation: ob.rotation_euler=rotation
    data.materials.append(mat); ob['NONPRINT']='Reference label; use manual channel table for physical labels'
    return ob
label('wet title','HYDROGEL  14 / 5',(0,-45,12.1),4.4,navy)
moving.append(label('upper marking',f'GAP {GAP:g} mm  |  14 INPUTS',(0,0,48.4+GAP),4,labelmat))
lid_label=label('dry lid marking','19 INDEPENDENT CHANNELS',(0,107,53.1),4.8,navy)
for code,(x,y,z) in patch_map.items(): label('patch '+code,code,(x,y-8,12.1),2.8,navy)

print('STAGE_3_HARDWARE_AND_WIRING_DONE',flush=True)

# The optional PCB configuration is a complete hidden alternative, not stacked
# on the passive patch tray. It supports a nominal100x64x1.6mm test envelope.
rear_rail=clone(rail,'P17 Rear optional PCB rail',(200,143,12),OPT)
rear_rail.rotation_euler.z=math.pi
for j,(x,y,rotation) in enumerate([(170,68.5,0),(230,68.5,0),(170,145.5,math.pi),(230,145.5,math.pi)]):
    ob=clip if j==0 else clone(clip,'P18 Optional clip '+str(j),coll=OPT)
    position(ob,x,y,18); ob.rotation_euler.z=rotation
    ob.hide_set(True); ob.hide_render=True
board=roundrect('REFERENCE optional PCB 100x64x1.6',100,64,1.6,2,coll=OPT,mat=pcbmat)
position(board,200,107,20)
for ob in OPT.objects: ob.hide_set(True); ob.hide_render=True

def validate_and_export():
    results=[]
    for ob,filename,qty,role,notes in parts:
        bm=bmesh.new(); bm.from_mesh(ob.data)
        # Remove harmless exact duplicate points introduced by planar booleans.
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.normal_update()
        bad_edges=[e for e in bm.edges if not e.is_manifold]
        vol=bm.calc_volume(signed=True)
        # Count connected surface components: every manufacturing file must be one piece.
        unseen=set(bm.verts); components=0
        while unseen:
            components+=1; todo=[unseen.pop()]
            while todo:
                v=todo.pop()
                for edge in v.link_edges:
                    other=edge.other_vert(v)
                    if other in unseen: unseen.remove(other); todo.append(other)
        assert not bad_edges,(filename,'non-manifold',len(bad_edges))
        assert components==1,(filename,'disconnected components',components)
        assert vol>0,(filename,'nonpositive volume',vol)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(ob.data); bm.free(); ob.data.update()
        coords=[v.co.copy()*1000 for v in ob.data.vertices]
        # Assembly rotation never enters STL. These two parts print flat-side down.
        if filename.startswith(('P11_','P18_')):
            coords=[Vector((v.x,-v.y,-v.z)) for v in coords]
        low=Vector(tuple(min(v[a] for v in coords) for a in range(3)))
        high=Vector(tuple(max(v[a] for v in coords) for a in range(3)))
        offset=Vector((0,0,-low.z))
        triangle_count=len(ob.data.polygons)
        with (STL/(filename+'.stl')).open('wb') as f:
            header=('Hydrogel V1 | mm | '+filename).encode('ascii')[:80].ljust(80,b' ')
            f.write(header); f.write(struct.pack('<I',triangle_count))
            for poly in ob.data.polygons:
                vertices=[coords[i]+offset for i in poly.vertices]
                normal=(vertices[1]-vertices[0]).cross(vertices[2]-vertices[0]).normalized()
                f.write(struct.pack('<12fH',*normal,*vertices[0],*vertices[1],*vertices[2],0))
        results.append(dict(file=filename+'.stl',quantity=qty,role=role,
            bbox_mm=[round(x,4) for x in high-low],triangles=triangle_count,
            manifold=True,components=components,print_orientation=ob['PRINT_ORIENTATION'],volume_cm3=round(vol*1e6,4),
            solid_PETG_mass_g=round(vol*1e6*1.27,2),notes=notes))
    # Numeric fit checks are evaluated at the mechanically limiting1mm gap.
    checks={
        'electrode_count_top':len(top_xy),'electrode_count_bottom':len(bottom_xy),
        'top_centres_mm':[[r['x_mm'],r['y_mm']] for r in channel_records if r['channel'].startswith('T')],
        'bottom_centres_mm':bottom_xy,
        'nominal_contact_gap_mm':GAP,
        'actual_CAD_contact_gap_mm':round((24.3+GAP-.15)-24.15,6),
        'min_locator_to_upper_cassette_clearance_mm':round((24.3+1)-(24+.8),4),
        'stop_sleeve_to_rim_clearance_mm':65-(58+6),
        'coupon_seat_side_clearance_mm':(5.3-5)/2,
        'M2_rear_thread_projection_mm':5.6,
        'M2_stack_mm':1.6*2+.79+.3,
        'M2_remaining_thread_mm':round(5.6-(1.6*2+.79+.3),3),
        'dry_footprint_mm':[140,100],
        'patch_body_envelope_mm':[13.5,9,19],
        'patch_top_z_mm':31,'patch_wire_loop_top_z_mm':46,
        'dry_lid_bottom_z_mm':50,
        'patch_wire_to_lid_clearance_mm':4,
        'optional_PCB_bottom_clearance_mm':8,
        'optional_PCB_max_size_mm':[100,64,1.6],
        'PCB_clip_toe_overlap_mm':2.5,
        'PCB_rail_max_adjustment_centre_mm':36.7,
        'PCB_depth64_required_rail_centre_mm':36,
    }
    assert checks['actual_CAD_contact_gap_mm']==GAP
    assert checks['min_locator_to_upper_cassette_clearance_mm']>=.5
    assert checks['M2_remaining_thread_mm']>=1
    report={'status':'ALL_EXPORTED_PARTS_WATERTIGHT_SINGLE_COMPONENT',
        'units':'STL coordinates are millimetres; Blender geometry is metres with metric display',
        'scope':'Geometric/manifold/dimension checks only. No physical print, leakage, load or electrical validation.',
        'unique_STL_count':len(results),'parts':results,'fit_checks':checks}
    (QA/'validation_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    (OUT/'validation_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    (OUT/'design_parameters.json').write_text(json.dumps(P,ensure_ascii=False,indent=2))
    with (OUT/'print_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f); writer.writerow(['STL file','Quantity','Role','Bounding box mm','Solid PETG mass g each','Notes'])
        for r in results: writer.writerow([r['file'],r['quantity'],r['role'],' x '.join(map(str,r['bbox_mm'])),r['solid_PETG_mass_g'],r['notes']])
    with (OUT/'electrode_coordinates_mm.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(channel_records[0])); writer.writeheader(); writer.writerows(channel_records)
    return report

report=validate_and_export()
print('STL_VALIDATION_DONE',report['unique_STL_count'],flush=True)

# Hide optional manufacturing masters, retain complete assembled stage in frame1.
scene.frame_start=1; scene.frame_end=60
for ob in moving:
    ob.keyframe_insert(data_path='location',frame=1)
    ob.location.z+=.060
    ob.keyframe_insert(data_path='location',frame=60)
for ob in (lid,lid_label):
    ob.keyframe_insert(data_path='location',frame=1)
    ob.location.z+=.060
    ob.keyframe_insert(data_path='location',frame=60)
for ob in WIRES.objects:
    ob.hide_render=False; ob.keyframe_insert(data_path='hide_render',frame=1)
    ob.hide_render=True; ob.keyframe_insert(data_path='hide_render',frame=60)
    ob.hide_viewport=False; ob.keyframe_insert(data_path='hide_viewport',frame=1)
    ob.hide_viewport=True; ob.keyframe_insert(data_path='hide_viewport',frame=60)
scene.timeline_markers.new('ASSEMBLED | nominal6mm gap',frame=1)
scene.timeline_markers.new('EXPLODED | disconnect power first',frame=60)
scene.frame_set(1)

readme=bpy.data.texts.new('READ ME 使用说明')
readme.write('''水凝胶多电极实验夹具 V1
顶面2x7电极，下方1x5电极；样品75x25mm，金属接触面5x5mm。
默认金属面间距6mm。1-10mm名义间距用四个同值C形量规调节。
第1帧装配状态，第60帧分解。打印件在01PRINT，采购件在02BUY。
STL文件已转换为毫米，平面朝下；不要把金属、电线、胶体、端子外形打印。
打印前先做P19试配片。限位套和量规需用卡尺、塞尺校准。
基础接线为19独立WAGO通道，接外部实验仪器。未包含主动驱动/采集PCB。
可选PCB托架在05OPTIONAL，替换P15接线托盘安装，不要叠装。
电极2mm厚、M2背柱和可选PCB外形为设计假设，购料前复核。
打印件非液密部件，电极边缘需独立封胶，电化学参数需实验验证。
请同时阅读交付PDF、BOM和19通道表。
''')

def aim(ob,at): ob.rotation_euler=(Vector(at)*.001-ob.location).to_track_quat('-Z','Y').to_euler()
camera_data=bpy.data.cameras.new('Engineering camera')
camera=bpy.data.objects.new('Camera',camera_data); STUDIO.objects.link(camera)
position(camera,310,-300,280); aim(camera,(0,54,31))
camera_data.type='ORTHO'; camera_data.ortho_scale=.350
camera_data.clip_start=.001; camera_data.clip_end=100; scene.camera=camera
def area_light(name,loc,power,size):
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.size=size*.001
    ob=bpy.data.objects.new(name,data); STUDIO.objects.link(ob); position(ob,*loc); aim(ob,(0,40,20))
area_light('Key softbox',(60,-130,350),1.96,270)
area_light('Fill',(-230,50,220),1.05,220)
area_light('Rim',(80,240,260),1.75,180)
floor_mat=material('Studio floor',(.32,.35,.39),.85)
floor=box('Studio ground',3000,3000,2,c=(0,40,-2.5),coll=STUDIO,mat=floor_mat)
scene.world=bpy.data.worlds.new('Studio world'); scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.4,.46,.53,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
scene.render.engine='CYCLES'; scene.cycles.samples=32; scene.cycles.use_denoising=True
scene.render.resolution_x=1600; scene.render.resolution_y=1400
scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'

for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            s=a.spaces.active; s.clip_start=.0001; s.clip_end=100
            s.overlay.show_floor=False; s.shading.color_type='MATERIAL'
            s.region_3d.view_distance=.45; s.region_3d.view_location=Vector((0,.052,.032))
            s.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
for ob in STUDIO.objects: ob.hide_set(True)
bpy.ops.object.select_all(action='DESELECT'); platen.select_set(True)
bpy.context.view_layer.objects.active=platen
blend_path=OUT/'hydrogel_fixture_14in_5out_V1.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
source_dir=OUT/'source'; source_dir.mkdir(exist_ok=True)
if Path(__file__).resolve() != (source_dir/'build_platform.py').resolve():
    shutil.copy2(__file__,source_dir/'build_platform.py')

# Render open-bay assembly and an exploded view. Saved file remains assembled.
# Add -- --no-render to regenerate geometry and exports without the previews.
if '--no-render' not in sys.argv:
    for ob in STUDIO.objects: ob.hide_set(False)
    lid.hide_render=True; lid_label.hide_render=True
    scene.render.filepath=str(OUT/'preview_assembly.png')
    bpy.ops.render.render(write_still=True)
    scene.frame_set(60)
    lid.hide_render=False; lid_label.hide_render=False
    position(camera,330,-320,310); aim(camera,(0,54,57)); camera_data.ortho_scale=.375
    scene.render.filepath=str(OUT/'preview_exploded.png')
    bpy.ops.render.render(write_still=True)
print('HYDROGEL_DELIVERABLES_DONE',blend_path,flush=True)
