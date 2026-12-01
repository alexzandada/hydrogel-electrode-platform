"""T028 / V2.7: based on T022 V2.6; tray profiles and interfaces read from design_parameters.json; unchanged chassis constants retained.
Numeric geometry is mm; Blender scale_length=.001. Rebuild in a new output folder.
Run: PLATFORM_V27_SKIP_RENDER=1 Blender --background --python source/build_blender.py
"""
import bpy, math, json, struct, os
from pathlib import Path
from mathutils import Vector, Matrix
OUT=Path(__file__).resolve().parents[1]
P=json.loads((OUT/'design_parameters.json').read_text())
assert P['version']=='V2.7-legacy-compatible'
profiles=P['tray_profiles']
for v in profiles:
    L,W,T=v['sample_size']
    assert 64<=L<=75 and 19<=W<=50 and T==1, 'Unsupported tray sample: rebuild and validate interfaces for other sizes'
    assert v['pocket']==[L+1,W+1]
UPPER_XY=P['electrodes']['upper_xy']; LOWER_XY=P['electrodes']['lower_xy']
for p in ['STL_mm','images','checks','checks/assembly_meshes']: (OUT/p).mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name!='Collection': bpy.data.collections.remove(c)
scene=bpy.context.scene; scene.name='01_ASSEMBLY_75x50_gap1'
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=0.001; scene.unit_settings.length_unit='MILLIMETERS'
root=scene.collection
cols={}
for name in ['01_PRINT_PETG','02_PCB_REFERENCE','03_ELECTRODES_REFERENCE','04_PURCHASE_HARDWARE','05_SAMPLE_REFERENCE','06_STUDIO','07_XH_REFERENCE','08_CABLE_REFERENCE','09_SAMPLE_TRAY']:
    c=bpy.data.collections.new(name);root.children.link(c);cols[name]=c
objects=[]
def mat(name,color,metal=0,rough=.4):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    m.node_tree.nodes.clear();s=m.node_tree.nodes.new('ShaderNodeBsdfPrincipled');out=m.node_tree.nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(s.outputs['BSDF'],out.inputs['Surface']);s.inputs['Base Color'].default_value=(*color,1);s.inputs['Metallic'].default_value=metal;s.inputs['Roughness'].default_value=rough;return m
blue=mat('PETG lower slate',(0.055,.16,.23)); orange=mat('PETG upper amber',(.77,.25,.055));pcb=mat('PCB FR4 green',(.025,.25,.15));gold=mat('Electrode reference',(.72,.53,.18),.8,.24);metal=mat('Stainless hardware',(.6,.67,.74),.78,.25);rubber=mat('Rubber feet',(.035,.04,.045));gel=mat('Hydrogel reference',(.2,.72,.78),0,.24);grey=mat('Studio',(.075,.093,.12))
tray_mat=mat('Insulating sample tray lavender',(.30,.40,.66),0,.31)
seat_mat=mat('Insulating PETG seat ivory',(.84,.75,.56))
brass=mat('Brass M3 standoff',(.58,.39,.14),.65,.27)
level_green=mat('Bubble level green',(.46,.68,.11),.1,.17)
white=mat('XH white housing',(.86,.84,.77))
offwhite=mat('XH plug ivory',(.75,.75,.67))
pinmark=mat('XH pin1 locator (illustrative)',(.62,.08,.06))
jacket_up5=mat('UP 5P blue',(.055,.18,.6))
jacket_up9=mat('UP 9P orange',(.7,.16,.025))
jacket_low5=mat('LOW 5P purple',(.37,.09,.46))
def assign(o,name,material,col):
    o.name=name;o.data.materials.append(material)
    for c in list(o.users_collection): c.objects.unlink(o)
    cols[col].objects.link(o); return o

def cube(name,dim,loc,material=blue,col='01_PRINT_PETG',bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    assign(o,name,material,col)
    if bevel:
        m=o.modifiers.new('Edge relief','BEVEL');m.width=bevel;m.segments=3;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=m.name)
    return o

def cyl(name,r,z0,z1,x=0,y=0,material=metal,col='04_PURCHASE_HARDWARE',verts=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=z1-z0,location=(x,y,(z0+z1)/2));return assign(bpy.context.object,name,material,col)

def boolean(o,tool,op='DIFFERENCE'):
    bpy.context.view_layer.objects.active=o;m=o.modifiers.new(op,'BOOLEAN');m.operation=op;m.solver='EXACT';m.object=tool;bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(tool,do_unlink=True)

def bore(o,x,y,d,z0,z1): boolean(o,cyl('CUT',d/2,z0,z1,x,y))

def ring(name,outer,inner,z0,z1,x,y,verts=96):
    o=cyl(name,outer/2,z0,z1,x,y,verts=verts);bore(o,x,y,inner,z0-1,z1+1);return o

def hexnut(name,size,h,z0,x,y,inner): return ring(name,size/math.cos(math.pi/6),inner,z0,z0+h,x,y,6)
rod_xy=[tuple(x) for x in P['rod_xy']]
lower_xy=[tuple(x) for x in P['pcb_holes']['lower_centers']]
upper_xy=[tuple(x) for x in P['pcb_holes']['upper_centers']]
locator_xy=[tuple(x['center']) for x in P['tray']['locators']]
deck_thickness=P['tray']['deck'][2];deck_top=P['tray']['z_deck'];deck_base=deck_top-deck_thickness
ear_top=P['tray']['ear_top_z'];pin_top=P['tray']['pin_top_z']
service_gap=P['service_gap'];service_lift=P['tray']['service_lift'];service_travel=P['tray']['service_front_travel']
def revolved(name,x,y,zr,matl=metal,col='04_PURCHASE_HARDWARE'):
    n=96;zr=sorted(zr)
    v=[(x+r*math.cos(2*math.pi*j/n),y+r*math.sin(2*math.pi*j/n),z) for z,r in zr for j in range(n)]
    f=[tuple(reversed(range(n)))]
    for k in range(len(zr)-1):
        a=k*n
        f.extend((a+j,a+(j+1)%n,a+n+(j+1)%n,a+n+j) for j in range(n))
    f.append(tuple(range(n*(len(zr)-1),n*len(zr))))
    me=bpy.data.meshes.new(name+'_mesh');me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me)
    cols[col].objects.link(o);me.materials.append(matl);return o
def countersink(o,x,y,face,d,inlet):
    # One continuous cutter avoids the sliver edges from subtracting an
    # almost-tangent cone and drill in separate Boolean operations.
    r=inlet/2
    boolean(o,revolved('CUT_90deg',x,y,[(face-9*d,1.6),(face-(r-1.6)*d,1.6),(face+.3*d,r+.3)]))

def carrier(name,z0,upper=False):
    o=cube(name,(150,110,6),(0,0,z0+3),orange if upper else blue,bevel=.8)
    # Backside access opening and rear-open XH window.
    cut=cube('CUT_window',(82,32,10),(0,0,z0+3),bevel=2);boolean(o,cut)
    # Rear-open window, 72 wide from y=25 to rear edge at y=55 (R3 inside).
    boolean(o,cube('CUT_rear',(72,52,12),(0,51,z0+3),bevel=3))
    # Slot pairs anchor straps on the fixed lower or moving upper carrier.
    for ax in [-47,47]:
        for ay in [39,49]:
            boolean(o,cube('CUT_strain_relief',(8,3.2,10),(ax,ay,z0+3),bevel=.7))
    for x,y in (upper_xy if upper else lower_xy):
        countersink(o,x,y,z0+6 if upper else z0,1 if upper else -1,5.86)
    for x,y in rod_xy:bore(o,x,y,6.6,z0-1,z0+7)
    if not upper:
        for x,y in locator_xy:
            # Three primary stops, one relieved rear stop. The pin envelope is
            # common at all four locations and the tapered tip leads the sleeve.
            z=deck_base-(.20 if (x,y)==(53,26) else 0)
            shoulder=revolved('TRAY_SHOULDER',x,y,[(5.6,4.8),(z-.05,4.5),(z,4.45)],blue,'01_PRINT_PETG')
            pin=revolved('TRAY_LOCATOR',x,y,[(z-.35,2.25),(33.45,2.25),(pin_top,1.55)],blue,'01_PRINT_PETG')
            boolean(o,shoulder,'UNION');boolean(o,pin,'UNION')
    for poly in o.data.polygons:poly.material_index=0
    o['manufacture']='FDM PETG';o['quantity']=1;o['units']='mm';return o
lower=carrier('P01_lower_carrier_PRINT_150x110x34p2',0)
upper=carrier('P02_upper_carrier_PRINT_150x110x6',55,True)

def board(name,z0,upper=False):
    o=cube(name,(96,70,2),(0,0,z0+1),pcb,'02_PCB_REFERENCE',.25)
    for x,y in (upper_xy if upper else lower_xy):
        bore(o,x,y,3.2,z0-1,z0+3)
    for poly in o.data.polygons:poly.material_index=0
    o['reference_only']='Mechanical dummy; straight M3 clearance NPTH only. No PCB countersink.'
    return o
board('PCB_LOWER_96x70x2',26);board('PCB_UPPER_96x70x2',33,True)
# Legacy layout coordinates are geometric IDs, not certified electrical channel numbers.
for i,(x,y) in enumerate(UPPER_XY,1):
    cube(f'E_UP_{i:02}',tuple(P['electrodes']['model_size']),(x,y,32),gold,'03_ELECTRODES_REFERENCE',.025)
for i,(x,y) in enumerate(LOWER_XY,1):
    cube(f'E_LOW_{i:02}',tuple(P['electrodes']['model_size']),(x,y,29),gold,'03_ELECTRODES_REFERENCE',.025)
sample=cube('GEL_75x50x1_REFERENCE',tuple(profiles[0]['sample_size']),(0,0,30.5),gel,'05_SAMPLE_REFERENCE',.10)
sample['reference_only']='Nominal wet geometry; no deflection/contact pressure simulation.'

# Lift-out tray: one round hole and X slot set XY; the two rear holes
# add loose guides. Stiff sleeves are wholly outside the PCB outline.
def planar_prism(name,outline,zlo,zhi,material=tray_mat):
    n=len(outline)
    signed=sum(outline[i][0]*outline[(i+1)%n][1]-outline[(i+1)%n][0]*outline[i][1] for i in range(n))
    if signed<0:outline=list(reversed(outline))
    verts=[(x,y,z) for z in [zlo,zhi] for x,y in outline]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    me=bpy.data.meshes.new(name+'_mesh');me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);cols['09_SAMPLE_TRAY'].objects.link(o);me.materials.append(material)
    return o
def arc(x,y,r,a0,a1,segments):
    return [(x+r*math.cos(math.radians(a0+(a1-a0)*i/segments)),
             y+r*math.sin(math.radians(a0+(a1-a0)*i/segments))) for i in range(segments+1)]
def tray_box(dim,loc,b=0):
    return cube('TRAY_TOOL',dim,loc,tray_mat,'09_SAMPLE_TRAY',b)
def square_bore(x,y,z_base,thickness,w):
    rings=[(z_base-.45,w+1.4),(z_base,w+1.4),(z_base+.70,w),(z_base+thickness+.50,w)]
    v=[(x+dx*width*.5,y+dy*width*.5,z) for z,width in rings for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0)]
    for i in range(3):
        for j in range(4):
            k=(j+1)%4;a=4*i;f.append((a+j,a+k,a+4+k,a+4+j))
    f.append((12,13,14,15))
    me=bpy.data.meshes.new('square_taper');me.from_pydata(v,[],f);me.update()
    o=bpy.data.objects.new('TAPER_CUT',me);cols['09_SAMPLE_TRAY'].objects.link(o);return o

def make_tray(profile):
    if profile['id']=='75x25':
        path=OUT/'reference/P04_gel_tray_deep_4guide_1p60_x1.stl'
        raw=path.read_bytes();count=struct.unpack_from('<I',raw,80)[0];vertices=[];faces=[];index={}
        for k in range(count):
            q=struct.unpack_from('<12fH',raw,84+50*k);face=[]
            for j in [3,6,9]:
                xyz=(q[j],q[j+1],q[j+2]+deck_base)
                if xyz not in index:index[xyz]=len(vertices);vertices.append(xyz)
                face.append(index[xyz])
            faces.append(face)
        me=bpy.data.meshes.new('V26_P04_exact_mesh');me.from_pydata(vertices,[],faces);me.update()
        o=bpy.data.objects.new('P04_TRAY_75x25_LEGACY_REUSE',me);cols['09_SAMPLE_TRAY'].objects.link(o);me.materials.append(tray_mat)
        o['source']='Exact V2.6 STL imported into assembly coordinates';return o
    # Broad deck plus independent 4 mm corner webs and ears. Relief bores are
    # outside the intact sample pocket. All four ears stay inside 118 x 62.
    name='P04_TRAY_'+profile['id']+'_LEGACY'
    o=tray_box(tuple(P['tray']['deck']),(0,0,deck_base+deck_thickness/2));o.name=name
    for sx in [-1,1]:
        for sy in [-1,1]:
            boolean(o,tray_box((11,4,deck_thickness),(sx*43.5,sy*22,deck_base+deck_thickness/2)),'UNION')
            boolean(o,tray_box((12,10,deck_thickness),(sx*53,sy*26,deck_base+deck_thickness/2)),'UNION')
    # Local rear relief for the lower connector's conservative solder envelope,
    # including the current EDA board-center shift. Does not cut the pocket rim.
    boolean(o,tray_box((22,1.2,deck_thickness+1),(0,27.5,deck_base+deck_thickness/2)))
    # Front pick-up notch: 16 x 4.2, radius-2 transitions inside sample support edge.
    boolean(o,tray_box((16,4.7,deck_thickness+1),(0,-25.65,deck_base+deck_thickness/2),.45))
    for x,y in locator_xy:
        boolean(o,revolved('EAR_SLEEVE',x,y,[(29.15,4.7),(32.95,4.7),(ear_top,4.45)],tray_mat,'09_SAMPLE_TRAY'),'UNION')
    for direction in [-1,1]:
        for y in [-26,26]:
            b=29.61;boolean(o,tray_box((2,12,34.6-b),(direction*47.75,y,(b+34.6)/2)))
    bore(o,-53,-26,5.1,27.5,34.0)
    capsule=arc(53.9,-26,2.55,-90,90,48)+arc(52.1,-26,2.55,90,270,48)
    boolean(o,planar_prism('LOCATING_SLOT',capsule,27.5,34.0))
    for x in [-53,53]:bore(o,x,26,6.2,27.5,34.0)
    for x,y in lower_xy:bore(o,x,y,P['tray']['fastener_reliefs']['diameter'],27.5,34.0)
    px,py=profile['pocket'];hw=px/2;hh=py/2;w=1.2
    # Rim's inner faces define the pocket. Forward edge is interrupted only at
    # the transfer notch; edges remain outside the intended electrode region.
    rim=[((px+w,w,.45),(0,hh+w/2,29.725)),
         ((w,py+w,.45),(-hw-w/2,0,29.725)),((w,py+w,.45),(hw+w/2,0,29.725))]
    for sx in [-1,1]:
        length=hw-8
        rim.append(((length,w,.45),(sx*(8+length/2),-hh-w/2,29.725)))
    for dim,loc in rim:boolean(o,tray_box(dim,loc),'UNION')
    for x,y in LOWER_XY:boolean(o,square_bore(x,y,deck_base,deck_thickness,P['tray']['top_windows'][0]))
    for poly in o.data.polygons:poly.material_index=0
    o['manufacture']='FDM PETG, 1.60 mm deck; no stiffness or wet-contact certification'
    o['deck_z_mm']=deck_top;o['deck_thickness_mm']=deck_thickness;o['pocket_mm']=profile['pocket']
    o['sample_size_mm']=profile['sample_size'];o['layout']='LEGACY; five original lower windows'
    return o
trays=[make_tray(q) for q in profiles]
tray=trays[0]
for o in trays[1:]:o.hide_render=True;o.hide_viewport=True
# Separate fit coupon for actual 2 mm electrode fit; labeled left to right in guide.
tray_coupon=tray_box((43,13,deck_thickness),(220,0,deck_thickness/2));tray_coupon.name='P05_TRAY_WINDOW_COUPON_OPTIONAL'
for x,w in [(205,2.6),(215,2.8),(225,3.0),(235,3.2)]:
    boolean(tray_coupon,square_bore(x,0,0,deck_thickness,w))
tray_coupon.hide_render=True;tray_coupon.hide_viewport=True
for n,(x,y) in enumerate(rod_xy,1):
    # Ordered foot assembly, desk datum -32.5, housing top -15.5,
    # nominal thread from -9 to 79. Threads are smooth envelopes.
    rod=cyl(f'H01_M6_FOOT_SHAFT_{n}',3,-9,79,x,y)
    rod['order_reference']='OPPU Ø35 M6x100 rubber foot; listing 88 mm threaded, 111.5 mm total'
    revolved(f'H01_M6_FOOT_STEEL_CUP_{n}',x,y,[(-29.5,17.1),(-29.0,17.5),(-17.0,17.5),(-15.5,16.0)])
    cyl(f'H01_M6_FOOT_HEX_{n}',6.5,-15.5,-9,x,y,verts=6)
    cyl(f'H09_INTEGRAL_RUBBER_PAD_{n}',17.5,-32.5,-29.5,x,y,rubber)
    for suffix,z in [('base_bottom',-.8),('base_top',6),('adjust_lower',54.2),('lock_top',61)]:
        ring(f'H04_M6_WASHER_{n}_{suffix}',10,6.3,z,z+.8,x,y)
    hexnut(f'H05_M6_BASE_NUT_bottom_{n}',10,5,-5.8,x,y,6.10)
    hexnut(f'H05_M6_BASE_NUT_top_{n}',10,5,6.8,x,y,6.10)
    # Tall Ø24 x 15: wide hand-grip down, Ø12 neck up.
    o=cyl(f'H02_M6_TALL_D24_H15_{n}',12,39.2,44.2,x,y)
    boolean(o,cyl('neck',6,44,54.2,x,y),'UNION');bore(o,x,y,6.10,38,56)
    # Thin Ø20 x 5: shoulder down toward the upper washer.
    o=cyl(f'H03_M6_THIN_D20_H5_{n}',10,62.6,66.8,x,y)
    boolean(o,cyl('neck',5,61.8,62.8,x,y),'UNION');bore(o,x,y,6.10,60,68)

def pcb_seat(name,x,y,base,d):
    a,b=sorted([base,base+1.7*d])
    o=cyl(name,3.4,a,b,x,y,seat_mat,'01_PRINT_PETG')
    countersink(o,x,y,base+1.7*d,d,5.86)
    for poly in o.data.polygons:poly.material_index=0
    o['quantity_per_assembly']=8
    o['seat']='Flat side against plain PCB. 90-degree recess faces away from PCB.'
    return o

def m3_screw(name,x,y,outer,d):
    # Listing envelope: Ø5.2, head h1.4, 90° cone plus a 0.30 mm rim.
    # A 5.86 mm inlet allows the head to sit 0.03 mm below the seat.
    head=outer-.03*d
    o=revolved(name,x,y,[(head,2.6),(head-.3*d,2.6),(head-1.4*d,1.5),(head-10*d,1.5)])
    o['purchase']='M3x10 flat countersunk Phillips; nominal length including head'
    return o
seats=[]
for label,points,face,d,outside,post_z in [('LOWER',lower_xy,28,1,0,6),('UPPER',upper_xy,33,-1,61,35)]:
    for n,(x,y) in enumerate(points,1):
        seats.append(pcb_seat(f'P06_M3_SEAT_{label}_{n}',x,y,face,d))
        m3_screw(f'H06_M3_CSK_PCB_{label}_{n}',x,y,face+1.7*d,d)
        m3_screw(f'H07_M3_CSK_CARRIER_{label}_{n}',x,y,outside,-d)
        post=hexnut(f'H08_M3x20_BRASS_{label}_{n}',4.7,20,post_z,x,y,3.10)
        post.data.materials.clear();post.data.materials.append(brass)
        post['purchase']='M3x20 female/female hex brass spacer; confirm depth at each end'
bubble=cyl('H10_OPTIONAL_MAGNETIC_LEVEL_D15_H6',7.5,61,67,0,-44,level_green)
bubble['mounting']='Removable tape on the upper carrier flat; PETG is nonmagnetic. Not an electrode parallelism gauge.'
bubble.hide_render=True

# Connector graphics show representative 90-degree keyed headers and mating housings;
# they are deliberately independent from the mechanical keepout volumes in verify_delivery.py.
def xh(which,n,x,z,d,jacket,coords):
    prefix=f'XH_{which}_{n}P'
    col='07_XH_REFERENCE'
    w=14.9 if n==5 else 24.9
    o=cube(prefix+'_HEADER',(w,9.2,7),(x,30.4,z+d*3.5),white,col,.35)
    # Shallow opening remains visible with the plug hidden; internal mating geometry not specified.
    boolean(o,cube('CUT_socket',(w-1.8,2.4,4.9),(x,34.8,z+d*3.6),white,col,.15))
    plug=cube(prefix+'_PLUG',(w-.65,8,6.3),(x,39,z+d*3.6),offwhite,col,.42)
    boolean(plug,cube('KEY_REFERENCE',(w*.44,3,.85),(x,39,z+d*7.05),offwhite,col,.16),'UNION')
    # Pin 1 is intentionally not shown: its orientation depends on the selected part and board view.
    for i in range(n):
        px=x+(i-(n-1)/2)*2.5
        cube(prefix+f'_TAIL_{i+1}',(.65,.65,1.4),(px,29.25,z-d*2.7),metal,col,.06)
    # Short rear runs only; real cables loop outside +Y, then tie to the assigned ear.
    cd=bpy.data.curves.new(prefix+'_WIRE','CURVE');cd.dimensions='3D';cd.resolution_u=14
    cd.use_fill_caps=True;cd.bevel_depth=1.7 if n==5 else 2.2;cd.bevel_resolution=4
    spl=cd.splines.new('BEZIER');spl.bezier_points.add(len(coords)-1)
    for bp,co in zip(spl.bezier_points,coords):
        bp.co=co;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    o=bpy.data.objects.new(prefix+'_WIRE',cd);cols['08_CABLE_REFERENCE'].objects.link(o);cd.materials.append(jacket)
    o['reference_only']='Loose wire route for visualization, no simulated strain or bend radius'

xh('UP_A',5,-20,35,1,jacket_up5,[(-20,43,38.6),(-20,53,38.6),(-25,62,41),(-38,60,47),(-47,49,51)])
xh('UP_B',9,13,35,1,jacket_up9,[(13,43,38.6),(13,53,38.6),(20,65,41),(35,61,47),(47,49,51)])
xh('LOW_C',5,0,26,-1,jacket_low5,[(0,43,22.4),(0,55,22.4),(-11,68,18),(-33,65,12),(-47,49,9.4)])

def mesh_stats(o):
    import bmesh
    bm=bmesh.new();bm.from_mesh(o.data)
    ans={'vertices':len(bm.verts),'faces':len(bm.faces),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'volume_mm3':abs(bm.calc_volume()),'dimensions_mm':list(o.dimensions)};bm.free();return ans

def stl(o,path,transform=None):
    me=o.data;me.calc_loop_triangles();M=(transform if transform is not None else Matrix.Identity(4))@o.matrix_world
    with open(path,'wb') as f:
        tag=(b'V2.6 deep-ear tray / units mm' if any(t in path.name for t in ('long_guides','deep_4guide')) else
             b'V2.5 four-guide thin tray / units mm' if path.name.startswith('P05_') else b'Blender V2.4 M6 M3 hydrogel fixture / units mm')
        if path.name.startswith(('P04_WIDE','P07_')):tag=b'V2.7 legacy-compatible / units mm'
        f.write(tag.ljust(80,b' '));f.write(struct.pack('<I',len(me.loop_triangles)))
        for t in me.loop_triangles:
            pts=[M@me.vertices[v].co for v in t.vertices];n=(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized();f.write(struct.pack('<12fH',*n,*pts[0],*pts[1],*pts[2],0))
stl(lower,OUT/'STL_mm/P01_lower_M6_long_guides_x1.stl')
# Upper: the PCB-facing side goes on the bed; the countersinks print open-side up.
stl(upper,OUT/'STL_mm/P02_upper_M6_XH_x1.stl',Matrix.Translation((0,0,-55)))
# Center X/Y of the printing bounds; leave the flat lower face at Z=0.
for q,o in zip(profiles,trays):stl(o,OUT/'STL_mm'/q['stl'],Matrix.Translation((0,0,-deck_base)))
stl(tray_coupon,OUT/'STL_mm/P05_OPTIONAL_square_window_coupon_1p60.stl',Matrix.Translation((-220,0,0)))
seat=seats[0]
stl(seat,OUT/'STL_mm/P06_M3_countersunk_PCB_seat_x8.stl',Matrix.Translation((42,29,-28)))
report={o.name:mesh_stats(o) for o in [lower,upper,tray,tray_coupon,seat]}
# Small optional coupon: same XY hole geometry to tune actual printer clearance.
coupon=cube('P03_OPTIONAL_fit_coupon',(48,20,4),(220,0,2),blue)
for x,d in [(204,3.2),(214,3.4),(226,6.6),(236,6.8)]:bore(coupon,x,0,d,-1,5)
stl(coupon,OUT/'STL_mm/P03_OPTIONAL_fit_coupon_x1.stl',Matrix.Translation((-220,0,0)))
report[coupon.name]=mesh_stats(coupon);coupon.hide_render=True;coupon.hide_viewport=True
(OUT/'checks/blender_mesh_checks.json').write_text(json.dumps(report,indent=2))
# Meshes in world assembly coordinates, independent checking only; NEVER print these.
manifest=[]
for o in list(scene.objects):
    if o.type=='MESH' and o not in (coupon,tray_coupon,*trays[1:]):
        stl(o,OUT/'checks/assembly_meshes'/f'{o.name}.stl');manifest.append({'name':o.name,'collection':o.users_collection[0].name})
(OUT/'checks/assembly_manifest.json').write_text(json.dumps(manifest,indent=2))
# Preserve the exact printable bytes for all parts advertised as reused.
for name in P['reused_v26_print_sha256']:
    if name.startswith('P04_'):continue
    (OUT/'STL_mm'/name).write_bytes((OUT/'reference'/name).read_bytes())
(OUT/'STL_mm'/profiles[1]['stl']).write_bytes((OUT/'reference/P04_gel_tray_deep_4guide_1p60_x1.stl').read_bytes())
# Optional 0.40 mm flat shims for measured 1.60 mm PCB; one at each standoff.
shim=ring('P07_OPTIONAL_PCB_SHIM_0p40',6.8,3.2,0,.4,220,0)
shim.data.materials.clear();shim.data.materials.append(seat_mat)
stl(shim,OUT/'STL_mm/P07_OPTIONAL_PCB_shim_0p40_x8.stl',Matrix.Translation((-220,0,0)))
shim.hide_render=True;shim.hide_viewport=True
# Studio setup.
floor=cube('Studio floor',(1600,1600,2),(0,0,-33.6),grey,'06_STUDIO')
def aim(o,point):o.rotation_euler=(Vector(point)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,power,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);cols['06_STUDIO'].objects.link(o);o.location=loc;aim(o,(0,0,20))
area('Key',(20,-100,250),2200000,200);area('Fill',(-170,-50,120),1200000,170);area('Rim',(100,140,200),2300000,130)
scene.world.color=(.25,.25,.25)
d=bpy.data.cameras.new('Assembly camera');cam=bpy.data.objects.new('Assembly camera',d);cols['06_STUDIO'].objects.link(cam);cam.location=(152,272,146);aim(cam,(0,4,24));d.type='ORTHO';d.ortho_scale=243;d.clip_end=4000;scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=1500;scene.render.resolution_y=1150;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
# Set usable opening viewport.
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.clip_end=5000;a.spaces.active.region_3d.view_distance=270;a.spaces.active.region_3d.view_location=(0,0,27);a.spaces.active.region_3d.view_rotation=cam.rotation_euler.to_quaternion();a.spaces.active.shading.color_type='MATERIAL'
# Add scene notes to embedded text.
notes=bpy.data.texts.new('READ_ME_中文');notes.write('V2.7 / 75x50 与 75x25 可换托片 / 单位mm / 沿用旧14+5阵列；75x50电极集中在中间。\n上PCB孔距76x46、下PCB孔距84x58，板厚2.0为机械假设；实测1.6板按06场景加0.4垫片并核对孔偏移。\n换样开口9、抬升7、向前95。托面低于下电极0.4，湿态接触需实测。')
# Duplicate scene with independent objects for exploded illustration.
expl=bpy.data.scenes.new('02_EXPLODED_75x50');expl.unit_settings.system='METRIC';expl.unit_settings.scale_length=.001;expl.world=scene.world
for o in list(scene.objects):
    if o in (coupon,tray_coupon,shim,*trays[1:]) or o.type=='CURVE':continue
    c=o.copy();c['canonical_name']=o.get('canonical_name',o.name);expl.collection.objects.link(c)
    name=o.name
    if o.type=='CAMERA':expl.camera=c;c.data=o.data.copy();c.location=(150,295,205);aim(c,(0,10,73));c.data.ortho_scale=291
    elif name.startswith('P02'):c.location.z+=90
    elif name=='PCB_UPPER_96x70x2' or name.startswith(('E_UP','XH_UP')):c.location.z+=56
    elif 'UPPER' in name and name.startswith(('H06','P06')):c.location.z+=56
    elif 'UPPER' in name and name.startswith('H07'):c.location.z+=90
    elif 'UPPER' in name and name.startswith('H08'):c.location.z+=73
    elif name.startswith(('H03','H10')) or ('lock_top' in name):c.location.z+=90
    elif name.startswith('H02') or ('adjust_lower' in name):c.location.z+=82
    elif name=='GEL_75x50x1_REFERENCE':c.location.z+=26
    elif name.startswith('P04'):c.location.z+=12
expl.render.engine='CYCLES';expl.cycles.samples=24;expl.cycles.use_denoising=True;expl.render.resolution_x=1500;expl.render.resolution_y=1350;expl.render.resolution_percentage=100;expl.view_settings.view_transform='AgX'
# Close-up shows the 5 exposed electrodes, tray locators and seat reliefs.
detail=bpy.data.scenes.new('03_TRAY_75x50_detail')
detail.unit_settings.system='METRIC';detail.unit_settings.scale_length=.001;detail.world=scene.world
for o in list(scene.objects):
    if not (o==cam or o.type=='LIGHT' or o==floor or o==tray or o==lower or
            o.name.startswith(('PCB_LOWER','E_LOW','H06_M3_CSK_PCB_LOWER','P06_M3_SEAT_LOWER','H08_M3x20_BRASS_LOWER'))):continue
    c=o.copy();c['canonical_name']=o.get('canonical_name',o.name);detail.collection.objects.link(c)
    if o==cam:
        detail.camera=c;c.data=o.data.copy();c.location=(62,-128,172);aim(c,(0,-7,26));c.data.ortho_scale=140
    elif o==floor:c.location.z=-3
detail.render.engine='CYCLES';detail.cycles.samples=32;detail.cycles.use_denoising=True
detail.render.resolution_x=1400;detail.render.resolution_y=970;detail.render.resolution_percentage=100;detail.view_settings.view_transform='AgX'
# A selectable service pose shows how to pass all four pins before extraction.
service=bpy.data.scenes.new('04_SERVICE_gap9_lift7')
service.unit_settings.system='METRIC';service.unit_settings.scale_length=.001;service.unit_settings.length_unit='MILLIMETERS';service.world=scene.world
def moves_with_upper(name):
    return name.startswith(('P02','E_UP','PCB_UPPER','H02','H03','H10','XH_UP')) or 'adjust_lower' in name or 'lock_top' in name or (name.startswith(('H06','H07','H08','P06')) and 'UPPER' in name)
for o in list(scene.objects):
    if o in (coupon,tray_coupon,shim,*trays[1:]):continue
    c=o.copy();c['canonical_name']=o.get('canonical_name',o.name);service.collection.objects.link(c)
    if moves_with_upper(o.name):c.location.z+=service_gap-1
    if o==tray or o==sample:c.location.z+=service_lift
    if o==cam:
        service.camera=c;c.data=o.data.copy();c.location=(141,-174,89);aim(c,(0,-3,32));c.data.ortho_scale=218
service.render.engine='CYCLES';service.cycles.samples=20;service.cycles.use_denoising=True;service.render.resolution_x=1400;service.render.resolution_y=1000;service.render.resolution_percentage=100;service.view_settings.view_transform='AgX'
# Alternative tray uses the same frame and legacy electrode PCB geometry.
alt=bpy.data.scenes.new('05_ASSEMBLY_75x25_gap1');alt.unit_settings.system='METRIC';alt.unit_settings.scale_length=.001;alt.world=scene.world
for o in list(scene.objects):
    if o in (coupon,tray_coupon,shim,*trays[1:]):continue
    c=o.copy();c['canonical_name']=o.get('canonical_name',o.name);alt.collection.objects.link(c)
    if o==tray:c.data=trays[1].data;c.matrix_world=trays[1].matrix_world.copy();c.name='P04_75x25_ACTIVE'
    if o==sample:c.data=o.data.copy();c.dimensions=profiles[1]['sample_size'];c.name='GEL_75x25_ACTIVE'
    if o==cam:alt.camera=c
alt.render.engine='CYCLES';alt.cycles.samples=16;alt.cycles.use_denoising=True
alt.render.resolution_x=1400;alt.render.resolution_y=1050;alt.render.resolution_percentage=100;alt.view_settings.view_transform='AgX'
# Current EDA interface scenario, kept separate from the historical nominal assembly.
eda=bpy.data.scenes.new('06_EDA_1p6_SHIM_0p4');eda.unit_settings.system='METRIC';eda.unit_settings.scale_length=.001;eda.world=scene.world
for o in list(scene.objects):
    if o in (coupon,tray_coupon,shim,*trays[1:]):continue
    c=o.copy();c['canonical_name']=o.name;eda.collection.objects.link(c)
    n=o.name
    if n.startswith('PCB_'):
        bpy.data.objects.remove(c,do_unlink=True)
        isup='UPPER' in n;z0=33 if isup else 26.4
        # Two 1.6 mm boards with measured 0.4 mm backing shims maintain work faces.
        cc=cube(n+'_EDA',(96,70,1.6),(0,-.254,z0+.8),pcb,'02_PCB_REFERENCE',.25)
        for x,y in (upper_xy if isup else lower_xy):bore(cc,x,y,3.18,z0-1,z0+3)
        for col in list(cc.users_collection):col.objects.unlink(cc)
        eda.collection.objects.link(cc);cc['canonical_name']=n
    elif n.startswith(('E_UP','E_LOW','XH_')):
        c.location.y-=.254
        if n.startswith('XH_UP'):c.location.z-=.4
        if n.startswith('XH_LOW'):c.location.z+=.4
    if o==cam:eda.camera=c
for label,points,z in [('UPPER',upper_xy,34.6),('LOWER',lower_xy,26)]:
    for i,(x,y) in enumerate(points,1):
        cc=ring('P07_SHIM_'+label+str(i),6.8,3.2,z,z+.4,x,y)
        for col in list(cc.users_collection):col.objects.unlink(cc)
        eda.collection.objects.link(cc);cc.data.materials.clear();cc.data.materials.append(seat_mat)
eda.render.engine='CYCLES';eda.cycles.samples=16;eda.cycles.use_denoising=True;eda.render.resolution_x=1400;eda.render.resolution_y=1050;eda.render.resolution_percentage=100;eda.view_settings.view_transform='AgX'
# Hide studio meshes and light/camera icons in interactive viewport only.
for o in cols['06_STUDIO'].objects:o.hide_set(True)
bpy.context.window.scene=scene
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'水凝胶平台_V2.7_75x50_可换托片.blend'))
if os.environ.get('PLATFORM_V27_SKIP_RENDER')=='1':raise SystemExit(0)
detail.render.filepath=str(OUT/'images/03_tray_detail.png');bpy.ops.render.render(write_still=True,scene=detail.name)
scene.render.filepath=str(OUT/'images/01_assembly.png');bpy.ops.render.render(write_still=True,scene=scene.name)
expl.render.filepath=str(OUT/'images/02_exploded.png');bpy.ops.render.render(write_still=True,scene=expl.name)
service.render.filepath=str(OUT/'images/07_service_gap9.png');bpy.ops.render.render(write_still=True,scene=service.name)
alt.render.filepath=str(OUT/'images/08_assembly_75x25.png');bpy.ops.render.render(write_still=True,scene=alt.name)
print('BUILD_COMPLETE',OUT)
