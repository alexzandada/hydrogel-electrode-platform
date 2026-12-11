"""Hydrogel V3: dual guides, central M6 swivel spindle, three hard stops.
Blender5.x; all construction dimensions in mm; export STL in mm.
"""
import bpy,bmesh,math,struct,csv,json,sys
from pathlib import Path
from mathutils import Vector
OUT=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else Path.cwd()/'hydrogel_pogo_v3_generated'
BASIC=OUT/'STL_mm/01_basic'; VAR=OUT/'STL_mm/02_choose_one_stop_height'; OPTDIR=OUT/'STL_mm/03_optional'
for p in (BASIC,VAR,OPTDIR,OUT/'source',OUT/'PCB_mechanical_only'): p.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='MILLIMETERS'
def collection(name):
 c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
PRINT=collection('01 PRINT - 9 files 11 pieces'); BUY=collection('02 BUY - never print'); ELECT=collection('03 PCB AND POGO - electronic references'); REF=collection('04 SAMPLE AND CABLES - references'); OPT=collection('05 OPTIONAL - other gaps and controller tray'); TEXT=collection('06 LABELS - do not print'); STUDIO=collection('07 STUDIO')
def material(name,c,metal=0,rough=.45):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
black=material('PETG charcoal',(.028,.045,.06));teal=material('PETG electrode carriers',(.055,.33,.35));white=material('PETG guide sleeves',(.54,.65,.67));stopmat=material('Three matched PETG stops',(.79,.40,.10));steel=material('Purchased stainless',(.42,.49,.53),.85,.23);gold=material('Experimental electrode metal visual',(.57,.35,.10),.7,.28);pcbmat=material('FR4 PCB visual',(.025,.23,.13));gelmat=material('Hydrogel visual',(.24,.61,.63),0,.3);ribbonmat=material('Ribbon cable reference',(.20,.26,.32));ink=material('Reference text',(.67,.8,.82))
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
GAP=6.;T=2.;DELTA=.05;D=T-DELTA;PLATE=6.;HWORK=4.60;BFACE=D+HWORK;PCB_T=1.6;REAR_SPACE=4.;CAP_FLOOR=8.;CAP_TOTAL_FROM_WET=BFACE+PCB_T+REAR_SPACE+CAP_FLOOR;CAP_H=CAP_TOTAL_FROM_WET-PLATE
LW=30.;UW=LW+GAP+2*DELTA;LPCB=LW-BFACE;UPCB=UW+BFACE
GUIDES=[(-70,0),(70,0)];STOPS=[(-53,-32),(53,-32),(0,40)];MOUNTS=[(x,y) for x in (-64,64) for y in (-40,40)];PCB_MOUNTS=[(x,y) for x in (-40,40) for y in (-17,20)]
TOP=[(x,y) for y in (-5,5) for x in range(-30,31,10)];BOTTOM=[(x,0) for x in range(-20,21,10)]
parts=[];moves=[];channels=[];board_specs=[]
def pos(o,x=0,y=0,z=0):o.location=(x*.001,y*.001,z*.001);return o
def move(o,dz):moves.append((o,dz));return o
def paint(o,mat):
 o.data.materials.clear();o.data.materials.append(mat)
 for p in o.data.polygons:p.material_index=0
 return o
def reg(o,fn,role,qty=1,folder=BASIC,mat=black,notes=''):
 paint(o,mat);o['PRINT_FILE']=fn+'.stl';o['PRINT_ROLE']=role;o['QUANTITY']=qty;o['PRINT_ORIENTATION']='STL is oriented on the bed; do not apply assembled transform';o['NOTES']=notes;parts.append((o,fn,role,qty,folder,notes));return o
def clone(o,name):
 c=o.copy();c.data=o.data.copy();o.users_collection[0].objects.link(c);c.name=name;return c
def hexcut(name,af,h,xyz):return cylinder(name,af/math.cos(math.pi/6),h,xyz,n=6)
def side_ports(o,z,h,top=False):return difference(o,[box('rear connector and cable opening',35,36,h,(x,-44 if top else 44,z)) for x in (-27.5,27.5)])

def base():
 o=roundrect('P01 Base lower dry housing',170,112,24,5)
 difference(o,[roundrect('lower dry chamber',100,88,18,3,(0,0,8))])
 # Three load columns are continuous to the base floor, separate from PCB.
 for x,y in STOPS:union(o,cylinder('lower hard stop load column',14,17,(x,y,7)))
 # PCB mounting pillars and underside backing rails support the spring load.
 for x,y in PCB_MOUNTS:union(o,cylinder('lower PCB support',10,LPCB-PCB_T-7.8,(x,y,7.8)))
 for y in (-8,8):union(o,box('lower PCB backing rail',70,2.5,LPCB-PCB_T-7.8,(0,y,7.8)))
 holes(o,GUIDES,8.4,1.0,15.3)
 difference(o,[cylinder('lower collar top recess',18,8.2,(x,y,15.9)) for x,y in GUIDES])
 difference(o,[box('collar set screw access',15,7,6,(math.copysign(80,x),0,18)) for x,y in GUIDES])
 # Plate mounting nuts: underside pockets, full engagement M3x20.
 holes(o,MOUNTS,3.4,15.5,10)
 difference(o,[hexcut('carrier M3 nut pocket',5.8,16.1,(x,y,-.1)) for x,y in MOUNTS])
 # PCB screws M3x10; nuts seat below the top of each support.
 holes(o,PCB_MOUNTS,3.4,LPCB-PCB_T-4.5,6)
 difference(o,[hexcut('PCB M3 nut pocket',5.8,LPCB-PCB_T-2.2,(x,y,-.1)) for x,y in PCB_MOUNTS])
 side_ports(o,15,10)
 return o

lowerbase=reg(base(),'P01_base_lower_dry_housing','底座及下PCB干腔',notes='Open chamber up; top-open collar pockets and underside nut pockets already modelled. Two backing rails do not touch pogo tails.')

def carrier(name,top=False):
 o=roundrect(name,160,100,6,5)
 # Both sides are open at the two rear connector bays. Complementary PCB wings
 # avoid a plug striking the opposite PCB at the minimum1mm contact gap.
 local_rear=-1 if top else 1
 difference(o,[box('rear bay',35,30,8,(x,local_rear*41,-1)) for x in (-27.5,27.5)])
 xy=[(x,-y if top else y) for x,y in (TOP if top else BOTTOM)]
 difference(o,[roundrect('rigid electrode seat',5.3,5.3,D+.3,.15,(x,y,PLATE-D)) for x,y in xy])
 # Four corner glue reservoirs keep bond material away from the pogo contact.
 difference(o,[cylinder('side bond key',1.2,D+.3,(x+sx*2.8,y+sy*2.8,PLATE-D),n=24) for x,y in xy for sx in (-1,1) for sy in (-1,1)])
 holes(o,xy,2.4,-1,PLATE-D+1.01)
 holes(o,GUIDES,14.4 if top else 8.8,-1,8)
 local_mounts=[(x,-y if top else y) for x,y in MOUNTS]
 holes(o,local_mounts,3.4,-1,8);csk(o,local_mounts,6,True)
 local_pcb=[(x,-y if top else y) for x,y in PCB_MOUNTS]
 difference(o,[cylinder('PCB screw head clearance',7,2.8,(x,y,-.1)) for x,y in local_pcb])
 if not top:
  holes(o,STOPS,14.4,-1,8)
  # A low sample locator and an open collection moat; not a pressure seal.
  lip=roundrect('sample locator rim',80,30,.6,2,(0,0,6))
  difference(lip,[roundrect('gel opening',76,26,1.0,1,(0,0,5.8))]);union(o,lip)
  outer=roundrect('spill moat outer',90,40,1.4,3,(0,0,4.9));inner=roundrect('spill moat inner',84,34,2,2,(0,0,4.7));boolean(outer,inner);boolean(o,outer)
  difference(o,[box('front drain',4,34,1.4,(0,-35,4.9))])
 # Front notch physical orientation mark, separate from nonprinted labels.
 difference(o,[box('FRONT datum notch',4,2,1.0,(-46,50 if top else -50,5.2))])
 return o
lower=reg(carrier('P02 Lower 5 electrode carrier'),'P02_lower_5_electrode_carrier','下5电极载板',mat=teal,notes='Rigid seat depth1.95mm for2mm blocks; side bond cured with PCB removed. Rear right connector bay; front drain.');pos(lower,0,0,LW-PLATE);move(lower,15)
upper=reg(carrier('P03 Upper 14 electrode carrier',True),'P03_upper_14_electrode_carrier','上14电极载板',mat=teal,notes='Printed wet seats up; flip for assembly. Two guide sleeves pass through14.4mm bores.');upper.rotation_euler.x=math.pi;pos(upper,0,0,UW+PLATE);move(upper,43)

def topcap():
 o=roundrect('P04 Upper moving dry housing pressure plate',170,112,CAP_H,5)
 difference(o,[roundrect('upper PCB chamber',100,88,CAP_H-CAP_FLOOR+1,3,(0,0,CAP_FLOOR))])
 for x,y in STOPS:union(o,cylinder('upper hard stop load column',14,CAP_H-CAP_FLOOR+.1,(x,-y,CAP_FLOOR-.1)))
 for x,y in PCB_MOUNTS:union(o,cylinder('upper PCB support',10,4.1,(x,-y,CAP_FLOOR-.1)))
 # Pogo rows are at+-5; backing lands at0 and+-12 cannot touch their tails.
 for y in (-12,0,12):union(o,box('upper PCB backing rail',70,2.5,4.1,(0,y,CAP_FLOOR-.1)))
 holes(o,GUIDES,14.4,-1,CAP_H+2)
 local_mounts=[(x,-y) for x,y in MOUNTS]
 holes(o,local_mounts,3.4,-1,CAP_H+2)
 difference(o,[hexcut('module M3 nut pocket',5.8,5.6,(x,y,-.1)) for x,y in local_mounts])
 local_pcb=[(x,-y) for x,y in PCB_MOUNTS]
 holes(o,local_pcb,3.4,3.5,10)
 difference(o,[hexcut('PCB support M3 nut',5.8,8.1,(x,y,-.1)) for x,y in local_pcb])
 bushmounts=[(x,y) for x,_ in GUIDES for y in (-11,11)]
 holes(o,bushmounts,3.4,-1,CAP_H+2)
 difference(o,[hexcut('guide sleeve M3 nut',5.8,CAP_H-3.65+.5,(x,y,3.65)) for x,y in bushmounts])
 side_ports(o,CAP_FLOOR,7,top=True)
 # Distribute thrust through8mm floor, not through the FR4 PCB.
 return o
cap=reg(topcap(),'P04_upper_moving_dry_housing','上移动干腔及承压板',notes='Inside cavity up on bed;8mm closed pressure floor;Four upper PCB bosses and three backing rails have electronic keepouts.');cap.rotation_euler.x=math.pi;pos(cap,0,0,UW+CAP_TOTAL_FROM_WET);move(cap,90)

beam=roundrect('P05 Fixed central M6 crossbar',170,40,16,4)
holes(beam,GUIDES,8.4,-1,18);holes(beam,[(0,0)],6.6,-1,18);difference(beam,[hexcut('M6 nut pocket open underside',10.4,6.1,(0,0,-.1))])
reg(beam,'P05_M6_crossbar','固定横梁',notes='M6 nut pocket is underneath. Sandwich beam between two shaft collars on each rod.');pos(beam,0,0,76);move(beam,90)

def sleeve(slotted=False):
 o=roundrect('P07 Relieved sleeve' if slotted else 'P06 Round sleeve',18,30,3,3)
 union(o,cylinder('guide sleeve barrel',14,20.1,(0,0,2.9)))
 if slotted:difference(o,[roundrect('X relieved guide bore',9.3,8.3,25,4.15,(0,0,-1))])
 else:holes(o,[(0,0)],8.3,-1,25)
 holes(o,[(0,-11),(0,11)],3.4,-1,5);csk(o,[(0,-11),(0,11)],0,False)
 return o
for x,slotted in [(-70,False),(70,True)]:
 o=reg(sleeve(slotted),'P07_guide_sleeve_relief_X' if slotted else 'P06_guide_sleeve_round','X放松导向套' if slotted else '圆孔导向套',mat=white,notes='Print flange on bed. Bores are clearances, not precision bearing claims. Ream/fit to actual8mm shafts. Right sleeve relieved along X to avoid binding.')
 o.rotation_euler.x=math.pi;pos(o,x,0,UW+CAP_TOTAL_FROM_WET+3);move(o,90)

stop=cylinder('P08 Gap6 stop 1',14,GAP+6+2*DELTA)
reg(stop,'P08_gap6_stop_height12p1','6mm接触间距等高限位块',qty=3,mat=stopmat,notes='Print three; measure and match heights. Bottom sits on baseZ24 through lower carrier. Contact gap = stopheight -6.10mm.');pos(stop,*STOPS[0],24);move(stop,15)
for j,(x,y) in enumerate(STOPS[1:],2):o=clone(stop,'P08 Gap6 stop '+str(j));pos(o,x,y,24);move(o,15)
for g in range(1,11):
 if g==6:continue
 o=cylinder('OPTION stop gap'+str(g),14,g+6.1,coll=OPT);reg(o,f'G{g:02d}_stop_gap{g}_height{g+6}p1',f'可选{g}mm间距等高限位块',qty=3,folder=VAR,mat=stopmat,notes='Print three identical pieces; replace all three defaultP08. Never mix heights or stack. Actual gap must be calibrated.')

knob=cylinder('P09 M6 hand knob',25,13,n=64)
for j in range(6):union(knob,cylinder('knob lobe',9,13,(11.5*math.cos(j*math.pi/3),11.5*math.sin(j*math.pi/3),0),n=24))
difference(knob,[hexcut('two jammed M6 nut pocket',10.4,10.5,(0,0,2.8))]);reg(knob,'P09_M6_hand_knob','M6手拧旋钮',notes='Closed face on bed, open hex pocket up. TwoM6nuts jam directly on spindle; knob hex walls transmit torque. Small adhesive only retains knob axially, never carries clamp load.')
foot_z=UW+CAP_TOTAL_FROM_WET; spindle_end=foot_z+53.6;knob.rotation_euler.x=math.pi;pos(knob,0,0,spindle_end+2.8);move(knob,90)

# Optional tray and fit coupon, separate from the basic fixture.
tray=roundrect('OPTION controller tie tray',85,60,3,3,coll=OPT)
for x in (-25,25):
 for y in (-14,14):union(tray,roundrect('PCB support',8,8,3.1,1,(x,y,2.9)))
difference(tray,[roundrect('strap slot',3,6,5,.5,(x,y,-1)) for x in (-34,34) for y in (-14,14)])
reg(tray,'A01_controller_tie_tray','可选主控板扎带托板',folder=OPTDIR,notes='Only an example65x40mm mainboard; mount>=50mm behind fixture outside spill path. No active controller circuit is provided.');pos(tray,0,145,0)
coupon=roundrect('OPTION electrode guide and stop fit coupon',60,30,6,2,coll=OPT)
difference(coupon,[roundrect('electrode seat',5.3,5.3,2.2,.15,(-20,0,4.05))]);holes(coupon,[(-20,0)],2.4,-1,8);holes(coupon,[(0,0)],8.3,-1,8);holes(coupon,[(19,0)],14.4,-1,8)
reg(coupon,'A02_fit_coupon','建议先打的电极导向限位试配片',folder=OPTDIR,notes='Checks5.3mm seat,1.95mm depth,2.4mm pogo passage,8.3mm guide and14.4mm stop fit. Not a full pogo compression test without PCB.');pos(coupon,0,-85,0)

# Purchased guides and collars; smooth8mm shafts, NOT threaded guide screws.
for x,y in GUIDES:
 shaft=cylinder('BUY precision guide shaft D8 L100',8,100,(x,y,1),coll=BUY,mat=steel);shaft['NONPRINT']='Buy two precision ground8x100mm shafts; actual fit checked in coupon'
 for z in (16,68,92):
  collar=cylinder('BUY D8 shaft collar atZ'+str(z),16,8,(x,y,z),coll=BUY,mat=steel);holes(collar,[(x,y)],8.1,z-1,10)
  collar['NONPRINT']='Six purchased set-screw shaft collars, envelopeOD<=16mm,width8mm. Setscrews included. Check clamping on actual shafts.'
  if z>=68:move(collar,90)
# Central Ganter ball screw plus matching swivel pad: manufacturer envelopes.
foot=cylinder('BUY GN631 swivel pad D15',15,7.6,(0,0,foot_z),coll=BUY,mat=steel);move(foot,90)
shaft=cylinder('BUY GN632.1 M6x50 spindle envelope',6,45.5,(0,0,foot_z+8.1),coll=BUY,mat=steel);move(shaft,90)
def sphere(name,d,xyz,collection=BUY,mat=steel):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=d*.0005,location=tuple(v*.001 for v in xyz));o=bpy.context.object;o.name=name
 for c in list(o.users_collection):c.objects.unlink(o)
 collection.objects.link(o);o.data.materials.append(mat);return o
move(sphere('BUY ball end D4.5',4.5,(0,0,foot_z+5.85)),90)
# M6 nuts: one in beam and two jammed at spindle end.
for i,z in enumerate((77,spindle_end-10,spindle_end-5)):
 o=cylinder('BUY M6 nut '+str(i+1),10/math.cos(math.pi/6),5,(0,0,z),n=6,coll=BUY,mat=steel);holes(o,[(0,0)],6,z-1,7);move(o,90)

# Two complementary mechanical PCB outlines: upper connector rear-left,
# lower rear-right. These outlines are not electrical fabrication Gerbers.
def polygon_plate(name,poly,h,coll,mat):
 n=len(poly);vs=[(x,y,z) for z in (0,h) for x,y in poly];fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)];return mesh_obj(name,vs,fs,coll,mat)
LOW_POLY=[(-45,-22),(45,-22),(45,42),(10,42),(10,26),(-45,26)]
TOP_POLY=[(-45,-22),(45,-22),(45,26),(-10,26),(-10,42),(-45,42)]
for top,xy,poly,facez in [(False,BOTTOM,LOW_POLY,LPCB),(True,TOP,TOP_POLY,UPCB)]:
 side='TOP' if top else 'BOTTOM';board=polygon_plate('REFERENCE '+side+' custom PCB1.6mm',poly,PCB_T,ELECT,pcbmat)
 holes(board,xy,1.0,-1,4)
 # Three round clearance holes plus one X-elongated mounting hole; trial-fit before tightening.
 holes(board,[(-40,-17),(-40,20),(40,20)],3.2,-1,4)
 difference(board,[roundrect('mount tolerance slot',4.2,3.2,4,1.6,(40,-17,-1))])
 pos(board,0,0,facez if top else facez-PCB_T)
 move(board,66 if top else 5);board['NONPRINT']='CustomFR4 PCB required. Mechanical outline and pin coordinates only; no tracks or Gerbers. Top PCB world XY is defined viewed from above, opposite side pogo.'
 board_specs.append({'side':side,'outline_mm':poly,'thickness_mm':PCB_T,'pogo_face':'BOTTOM' if top else 'TOP','pogo_centres_mm':xy,'mount_holes_mm':PCB_MOUNTS,'round_hole_mm':3.2,'slot_at_mm':[40,-17],'slot_size_mm':[4.2,3.2],'pin_hole_mm':1.0,'pin_solder_pad_mm':2.64,'connector_centre_mm':[-27.5 if top else 27.5,34],'connector_combined_height_limit_mm':18,'backing_rail_keepouts':{'x_range_mm':[-35,35],'centres_y_mm':[-12,0,12] if top else [-8,8],'strip_width_mm':2.5},'dry_side_components_height_limit_mm':3.0})
 # Pogo: barrel4mm, flange0.5mm, working4.6mm, tail2mm from PCB face.
 for i,(x,y) in enumerate(xy,1):
  code=('T' if top else 'B')+f'{i:02d}';wet=UW if top else LW;pad_z=UW-DELTA if top else LW+DELTA-T
  pad=box('BUY '+code+' electrode5x5x2',5,5,T,(x,y,pad_z),coll=BUY,mat=gold);move(pad,43 if top else 15)
  sg=-1 if top else 1
  # Create pin in local+Z from PCB and flip for upper assembly.
  pin=cylinder('BUY '+code+' Harwin P70 barrel',1.54,4,(0,0,0),coll=ELECT,mat=gold)
  flange=cylinder('pin flange',2,.5,(0,0,0),coll=ELECT,mat=gold);union(pin,flange)
  tip=sphere('pin contact head',.9,(0,0,HWORK-.45),ELECT,gold);union(pin,tip)
  stem=cylinder('pin plunger stem',.9,HWORK-.45-3.55,(0,0,3.55),coll=ELECT,mat=gold);union(pin,stem)
  tail=cylinder('pin peg',.8,2,(0,0,-2),coll=ELECT,mat=gold);union(pin,tail)
  pin.rotation_euler.x=math.pi if top else 0;pos(pin,x,y,facez);move(pin,66 if top else 5);pin['NONPRINT']='HarwinP70-2100045R interface,4.60mm working height. Detailed pin barrel/plunger are simplified envelopes.'
  channels.append({'channel':code,'x_world_mm':x,'y_world_mm':y,'side':side,'contact_z_gap6_mm':UW-DELTA if top else LW+DELTA,'PCB_pogo_face':side=='TOP' and 'BOTTOM' or 'TOP','connector_signal_index':i,'pogo_height_mm':HWORK})
 # Combined header+plug envelope, deliberately conservative. Opposing PCB wing removed.
 hx=-27.5 if top else 27.5
 head=roundrect('REFERENCE '+side+' 20way header plus plug envelope',33.5,9,18,1,(hx,34,facez-18 if top else facez),coll=ELECT,mat=black);move(head,66 if top else 5)
 head['NONPRINT']='Mechanical envelope only; final20way connector and mating footprint not selected. Combined height must be<=18mm; smaller/side-entry preferred.'

# Screws and nuts are shown separately from print collection.
def nut(name,af,h,xyz):
 o=cylinder(name,af/math.cos(math.pi/6),h,xyz,n=6,coll=BUY,mat=steel);holes(o,[xyz[:2]],3,xyz[2]-1,h+2);return o
for top in (False,True):
 for x,y in MOUNTS:
  # CSK screw underhead20, represented flush to wet reference.
  z=UW if top else LW-20;sc=cylinder('BUY M3x20 carrier screw',3,20,(x,y,z),coll=BUY,mat=steel);move(sc,43 if top else 15)
  # upper screw extends dry+Z; lower screw extends dry-Z.
  nz=UW+CAP_TOTAL_FROM_WET-5.5 if top else 13.6
  n=nut('BUY M3 carrier nut',5.5,2.4,(x,y,nz));move(n,90 if top else 0)
 for x,y in PCB_MOUNTS:
  face=UPCB if top else LPCB;z=face if top else face-10
  sc=cylinder('BUY M3x10 PCB screw',3,10,(x,y,z),coll=BUY,mat=steel);move(sc,66 if top else 5)
  # Pan heads project toward wet plate into its7mm rear pockets.
  h=cylinder('BUY M3 PCB screw pan head',5.5,2,(x,y,face-2 if top else face),coll=BUY,mat=steel);move(h,66 if top else 5)
  n=nut('BUY M3 PCB nut',5.5,2.4,(x,y,UW+CAP_TOTAL_FROM_WET-8 if top else LPCB-PCB_T-4.7));move(n,90 if top else 0)
for x,_ in GUIDES:
 for y in (-11,11):
  sc=cylinder('BUY M3x10 sleeve screw',3,10,(x,y,UW+CAP_TOTAL_FROM_WET-7),coll=BUY,mat=steel);move(sc,90)
  n=nut('BUY M3 sleeve nut',5.5,2.4,(x,y,UW+CAP_TOTAL_FROM_WET-6.05));move(n,90)

sample=roundrect('REFERENCE hydrogel75x25x6',75,25,GAP,.7,(0,0,LW+DELTA),coll=REF,mat=gelmat);move(sample,28)
def cable(name,x,z,mat=ribbonmat):
 #20 insulated conductors form a flat ribbon; entire envelope shown, not a conductor.
 pts=[(x,38,z),(x,65,z),(x,90,12),(x,135,12)]
 cr=bpy.data.curves.new(name,'CURVE');cr.dimensions='3D';cr.bevel_depth=.001;cr.bevel_resolution=2;sp=cr.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,v in zip(sp.points,pts):p.co=(*tuple(c*.001 for c in v),1)
 o=bpy.data.objects.new(name,cr);REF.objects.link(o);cr.materials.append(mat);o.scale.x=6.;o.location.x=x*.001*(1-6);o['NONPRINT']='Reference ribbon envelope; two independent harnesses,19 signal channels. Leave service loop and strain relief on dry side.';return o
cable('REFERENCE upper ribbon cable',-27.5,UPCB-15);cable('REFERENCE lower ribbon cable',27.5,LPCB+15)

def text(body,xyz,size=3,mat=ink):
 d=bpy.data.curves.new('text '+body,'FONT');d.body=body;d.align_x='CENTER';d.size=size*.001;o=bpy.data.objects.new('LABEL '+body,d);TEXT.objects.link(o);pos(o,*xyz);d.materials.append(mat);return o
text('M6  |  DUAL GUIDES',(0,-11,92.05),3)
text('14 / 5   HYDROGEL',(0,-49,24.05),3.3)
move(text('THREE HARD STOPS - GAP 6 mm',(0,-37,UW+CAP_TOTAL_FROM_WET+.05),2.7),90)

# Validate every exported manufacturing mesh, convert to binary millimetre STL.
report=[]
for ob,fn,role,qty,folder,notes in parts:
 bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update();bad=[e for e in bm.edges if not e.is_manifold];vol=bm.calc_volume(signed=True)
 unseen=set(bm.verts);components=0
 while unseen:
  components+=1;todo=[unseen.pop()]
  while todo:
   v=todo.pop()
   for e in v.link_edges:
    q=e.other_vert(v)
    if q in unseen:unseen.remove(q);todo.append(q)
 if bad:print('NONMANIFOLD',fn,[(tuple(round(c*1000,4) for c in e.verts[0].co),tuple(round(c*1000,4) for c in e.verts[1].co),len(e.link_faces)) for e in bad][:20],flush=True)
 assert not bad and components==1 and vol>0,(fn,len(bad),components,vol)
 bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free();coords=[v.co*1000 for v in ob.data.vertices];lo=Vector([min(v[a] for v in coords) for a in range(3)]);hi=Vector([max(v[a] for v in coords) for a in range(3)])
 with (folder/(fn+'.stl')).open('wb') as f:
  f.write(('HydrogelV3 mm '+fn).encode()[:80].ljust(80,b' '));f.write(struct.pack('<I',len(ob.data.polygons)))
  for face in ob.data.polygons:
   vs=[coords[i]-Vector((0,0,lo.z)) for i in face.vertices];normal=(vs[1]-vs[0]).cross(vs[2]-vs[0]).normalized();f.write(struct.pack('<12fH',*normal,*vs[0],*vs[1],*vs[2],0))
 report.append({'file':str((folder/(fn+'.stl')).relative_to(OUT)),'role':role,'qty':qty,'bbox_mm':[round(q,4) for q in hi-lo],'manifold':True,'surface_components':components,'volume_cm3':round(vol*1e6,3),'notes':notes})
parameters={'source_scheme':'Two guide columns + one central M6 swivel spindle + three equal-height stops; upper14/lower5 PCB pogo arrays','sample_mm':[75,25],'target_gap_range_mm':[1,10],'default_gap_mm':GAP,'contact_proud_mm':DELTA,'electrode_mm':[5,5,T],'electrode_pocket_mm':[5.3,5.3,D],'pitch_mm':10,'array_envelope_top_mm':[65,15],'array_envelope_bottom_mm':[45,5],'lower_wet_plane_z_mm':LW,'upper_wet_plane_z_gap6_mm':UW,'stop_base_z_mm':24,'stop_height_formula_mm':'g + 6.10','three_stop_centres_mm':STOPS,'guide_centres_mm':GUIDES,'guide_shaft_mm':[8,100],'beam_z_interval_mm':[76,92],'pogo_model_reference':'HarwinP70-2100045R','pogo_free_height_mm':5.5,'pogo_free_height_tolerance_mm':.15,'pogo_installed_height_nominal_mm':HWORK,'pogo_assembly_acceptance_height_mm':[4.5,4.7],'manufacturer_allowed_working_height_mm':[4.2,4.7],'PCB_pogo_face_to_wet_datum_mm':BFACE,'PCB_thickness_mm':PCB_T,'upper_wet_to_cap_top_mm':CAP_TOTAL_FROM_WET,'upper_cap_height_mm':CAP_H,'spindle_reference':'GN632.1-M6-50 + GN631-15-4,5','spindle_plus_swivel_total_mm':53.6,'connector_height_limit_mm':18,'loading_open_gap_mm':14,'basic_unique_STLs':9,'basic_printed_quantity':11,'main_footprint_mm':[170,112],'electrode_retention':'Rigid seat floor with structural side bond; separate noncorrosive RTV edge sealing. Not a glue-free quick-release design.'}
(OUT/'design_parameters.json').write_text(json.dumps(parameters,ensure_ascii=False,indent=2));(OUT/'validation_report.json').write_text(json.dumps({'scope':'Mesh/manifold validation only; no physical print, force, adhesive, sealing or electrical testing','parts':report},ensure_ascii=False,indent=2));(OUT/'PCB_mechanical_only/interfaces.json').write_text(json.dumps(board_specs,ensure_ascii=False,indent=2))
with (OUT/'print_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['file','role','quantity','bbox_mm','notes'])
 for r in report:w.writerow([r['file'],r['role'],r['qty'],' x '.join(map(str,r['bbox_mm'])),r['notes']])
with (OUT/'electrode_channels.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(channels[0]));w.writeheader();w.writerows(channels)

# Saved editable model defaults to assembled view. Frame60 is a diagrammatic
# exploded view, not an allowed in-use lift height. Optional masters stay hidden.
scene.frame_start=1;scene.frame_end=60
for ob,dz in moves:
 ob.keyframe_insert(data_path='location',frame=1);ob.location.z+=dz*.001;ob.keyframe_insert(data_path='location',frame=60)
for ob in OPT.objects:ob.hide_render=True;ob.hide_set(True)
for ob in REF.objects:
 if 'ribbon' in ob.name:
  ob.hide_render=False;ob.keyframe_insert(data_path='hide_render',frame=1);ob.hide_render=True;ob.keyframe_insert(data_path='hide_render',frame=60)
scene.timeline_markers.new('ASSEMBLED - gap6',frame=1);scene.timeline_markers.new('EXPLODED - diagram only',frame=60);scene.frame_set(1)
info=bpy.data.texts.new('READ ME 中文')
info.write('水凝胶夹具V3：双导向、中央M6摆动压脚、三点限位、背面顶针PCB。\n基础01 PRINT为9种STL、共11件，限位块P08需3个。第1帧装配，第60帧分解示意。\n电极5x5x2mm，刚性座深1.95，露出0.05；周边结构胶防脱＋非腐蚀中性RTV封边，PCB安装前固化。不是无胶机械卡扣。\n目标接触间距g=1..10mm，限位块物理高度g+6.10mm，三块必须实测等高。\n顶针接口HarwinP70-2100045R，PCB面至电极背面4.60，装配验收4.50..4.70mm；换针必须重算高度。\nPCB仅机械外形参考，上后左连接翼，下后右，互相避让；不含原理图、走线或Gerber。\nM6采用GN632.1-M6-50＋GN631-15-4,5，不是未核实的80mm球头螺杆。\n导向杆8x100两根、8mm轴环六个，横梁夹在每根杆的上下轴环间。\n使用时回退螺杆后手抬上模块，最大开口约14mm；分解帧不是操作行程。\n只有01PRINT导出打印；金属、PCB、顶针、胶体、线、文字不能打印。首件须测间距共面、顶针预压、粘接推出力、渗漏与19路导通。\n')

def aim(o,at):o.rotation_euler=(Vector(at)*.001-o.location).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('Engineering camera');camera=bpy.data.objects.new('Camera',cd);STUDIO.objects.link(camera);scene.camera=camera;cd.type='ORTHO';cd.ortho_scale=.280;cd.clip_start=.001
pos(camera,240,-300,225);aim(camera,(0,4,55))
for name,xyz,power,size in [('Key',(20,-150,330),2.4,260),('Fill',(-230,0,230),1.3,220),('Rim',(40,220,300),2.2,180)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size*.001;o=bpy.data.objects.new(name,d);STUDIO.objects.link(o);pos(o,*xyz);aim(o,(0,5,45))
floor=box('Studio ground',3000,3000,2,(0,0,-2.5),coll=STUDIO,mat=material('Floor',(.31,.34,.37)))
scene.world=bpy.data.worlds.new('World');scene.world.use_nodes=True;bg=scene.world.node_tree.nodes['Background'];bg.inputs['Color'].default_value=(.4,.46,.53,1);bg.inputs['Strength'].default_value=.35
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.resolution_x=1600;scene.render.resolution_y=1300;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX'
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':a.spaces.active.shading.type='MATERIAL';a.spaces.active.region_3d.view_distance=.32;a.spaces.active.region_3d.view_location=(0,0,.055);a.spaces.active.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
for o in STUDIO.objects:o.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'hydrogel_pogo_V3.blend'))
for o in STUDIO.objects:o.hide_set(False)
scene.render.filepath=str(OUT/'preview_V3_assembly.png');bpy.ops.render.render(write_still=True)
scene.frame_set(60);cd.ortho_scale=.365;pos(camera,260,-340,275);aim(camera,(0,3,93));scene.render.filepath=str(OUT/'preview_V3_exploded.png');bpy.ops.render.render(write_still=True)
print('V3_BUILD_COMPLETE',len(parts),flush=True)
