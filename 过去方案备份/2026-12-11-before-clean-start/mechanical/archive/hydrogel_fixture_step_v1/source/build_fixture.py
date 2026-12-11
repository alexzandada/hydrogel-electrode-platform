"""Hydrogel fixture v1. Units: mm. Parametric CadQuery source.

Run: python build_fixture.py --out ..
Edit parameters.json then regenerate. STEP hardware has simplified, unthreaded
geometry. Geometry checks are not a load, seal, or experimental validation.
"""
from pathlib import Path
import argparse, csv, json, math
import cadquery as cq

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / 'parameters.json').read_text())

def box(x,y,z,at=(0,0,0)):
    return cq.Workplane('XY').box(x,y,z,centered=(True,True,False)).translate(at)

def cyl(d,h,at=(0,0,0)):
    return cq.Workplane('XY').circle(d/2).extrude(h).translate(at)

def hexagon(af,h,at=(0,0,0)):
    # Vertical flats at +/-af/2 in X; point at top in Y.
    return cq.Workplane('XY').polygon(6,af/math.cos(math.pi/6)).extrude(h).rotate((0,0,0),(0,0,1),30).translate(at)

def y_cyl(d,length,x,y,z):
    return cyl(d,length).rotate((0,0,0),(1,0,0),-90).translate((x,y,z))

def mounts():
    return [(sx*P['mount_x'],sy*P['mount_y']) for sx in (-1,1) for sy in (-1,1)]

def centers(which):
    n=P['upper_columns'] if which=='upper' else P['lower_columns']
    ys=[(j-(P['upper_rows']-1)/2)*P['electrode_pitch'] for j in range(P['upper_rows'])] if which=='upper' else [0]
    return [((i-(n-1)/2)*P['electrode_pitch'], y) for y in ys for i in range(n)]

def derived():
    face=P['contact_height']+P['flange_thickness']+P['pad_compressed']
    cassette=face+P['cover_thickness']
    rod_z=P['base_thickness']-P['rod_embed']
    bridge_z=rod_z+P['rod_length']-P['bridge_thickness']
    lower_face=P['base_thickness']+cassette
    return dict(face_thickness=face,cassette_thickness=cassette,rod_z=rod_z,
                bridge_z=bridge_z,lower_face_z=lower_face)

D=derived()

def front_plate(which):
    h=D['face_thickness']
    s=box(P['cassette_length'],P['cassette_width'],h)
    for x,y in centers(which):
        s=s.cut(box(P['electrode_size']+P['socket_clearance'],P['electrode_size']+P['socket_clearance'],h+2,(x,y,-1)))
        s=s.cut(box(P['flange_size']+P['flange_clearance'],P['flange_size']+P['flange_clearance'],h-P['contact_height']+1,(x,y,P['contact_height'])))
    for x,y in mounts():
        s=s.cut(cyl(P['mount_bore'],h+2,(x,y,-1)))
        s=s.cut(cyl(P['counterbore_diameter'],P['counterbore_depth']+1,(x,y,-1)))
    for x in (-P['rod_pitch']/2,P['rod_pitch']/2):
        s=s.cut(cyl(P['base_boss_diameter']+2,h+2,(x,0,-1)))
    return s.clean()

def rear_cover(which):
    h=P['cover_thickness']
    s=box(P['cassette_length'],P['cassette_width'],h)
    for x,y in centers(which):
        s=s.cut(cyl(P['wire_bore'],h+2,(x,y,-1)))
        sign=(1 if y>0 else -1) if which=='upper' else 1
        edge=sign*(P['cassette_width']/2+1)
        s=s.cut(box(P['wire_channel_width'],abs(edge-y),P['wire_channel_depth']+1,(x,(edge+y)/2,h-P['wire_channel_depth'])))
    for x,y in mounts():
        s=s.cut(cyl(P['mount_bore'],h+2,(x,y,-1)))
    for x in (-P['rod_pitch']/2,P['rod_pitch']/2):
        s=s.cut(cyl(P['base_boss_diameter']+2,h+2,(x,0,-1)))
    return s.clean()

def electrode():
    # Shoulder at local z=2; face at local z=0. Full 5x5 face exposed.
    return box(P['electrode_size'],P['electrode_size'],P['contact_height']).union(
        box(P['flange_size'],P['flange_size'],P['flange_thickness'],(0,0,P['contact_height']))).clean()

def pad():
    return box(6.8,6.8,P['pad_compressed']).cut(cyl(P['wire_bore'],1,(0,0,-.1)))

def base():
    h=P['base_thickness']
    s=box(P['base_length'],P['base_width'],h)
    for x in (-P['rod_pitch']/2,P['rod_pitch']/2):
        s=s.union(cyl(P['base_boss_diameter'],P['base_boss_height'],(x,0,h)))
        s=s.cut(cyl(P['fixed_rod_bore'],P['rod_embed']+P['base_boss_height']+1,(x,0,D['rod_z'])))
        s=s.cut(y_cyl(4.5,12,x,-13,15))
        s=s.cut(box(P['m4_slot_width'],P['m4_slot_depth'],14,(x,-6.5,10.7)))
    for x,y in mounts():
        s=s.cut(cyl(P['mount_bore'],h+2,(x,y,-1)))
        s=s.cut(hexagon(P['m3_nut_af'],2.6,(x,y,0)))
    return s.clean()

def guide_cut(x,depth):
    if x<0: return cyl(P['guide_bore'],depth,(x,0,-1))
    return cq.Workplane('XY').slot2D(P['floating_guide_length'],P['guide_bore'],0).extrude(depth).translate((x,0,-1))

def carriage():
    h=P['carriage_thickness']
    s=box(P['carriage_length'],P['carriage_width'],h)
    for x in (-P['rod_pitch']/2,P['rod_pitch']/2):
        s=s.union(cyl(P['guide_boss_diameter'],P['guide_boss_height'],(x,0,h)))
        s=s.cut(guide_cut(x,h+P['guide_boss_height']+2))
    for x,y in mounts():
        s=s.cut(cyl(P['mount_bore'],h+2,(x,y,-1)))
        s=s.cut(hexagon(P['m3_nut_af'],2.7,(x,y,h-2.6)))
    s=s.cut(cyl(14.4,2.1,(0,0,h-2)))
    return s.clean()

def bridge():
    h=P['bridge_thickness']
    s=box(P['bridge_length'],P['bridge_width'],h)
    for x in (-P['rod_pitch']/2,P['rod_pitch']/2):
        s=s.cut(cyl(P['fixed_rod_bore'],h+2,(x,0,-1)))
        s=s.cut(y_cyl(4.5,20,x,-21,h/2))
        s=s.cut(box(P['m4_slot_width'],P['m4_slot_depth'],12,(x,-10.2,1.7)))
    s=s.cut(cyl(6.6,h+2,(0,0,-1)))
    # Nut enters from the UNDERSIDE: screw reaction pushes it UP against the
    # pocket roof. An open-top nut pocket would eject its nut under compression.
    s=s.cut(hexagon(P['m6_nut_af'],P['m6_nut_depth']+1,(0,0,-1)))
    return s.clean()

def knob():
    s=cyl(30,12)
    for i in range(12):
        a=math.tau*i/12
        s=s.cut(cyl(5,14,(15*math.cos(a),15*math.sin(a),-1)))
    s=s.cut(cyl(6.6,14,(0,0,-1))).cut(hexagon(10.3,9,(0,0,4)))
    return s.clean()

def thrust_cup():
    return cyl(14,4).cut(cyl(12.3,2.1,(0,0,2)))

def spacer(h):
    # Two copies per height; X=43 means 2.5 mm clear of the gel ends.
    return box(6,26,h)

def coupon():
    s=box(64,26,6)
    for x,d in zip((-23,-11,1),(8.2,8.4,8.6)):
        s=s.cut(cyl(d,8,(x,0,-1)))
    s=s.cut(hexagon(10.4,5.5,(17,0,.5)))
    s=s.cut(cyl(6.6,8,(17,0,-1)))
    # Separate coupon for shoulder and flange seating, one electrode.
    s=s.cut(box(5.2,5.2,8,(28,-7,-1)))
    s=s.cut(box(7.3,7.3,5,(28,-7,2)))
    return s.clean()

def nut(af,h,bore):
    return hexagon(af,h).cut(cyl(bore,h+2,(0,0,-1)))

def mount_screw():
    # M3x16 button head, head recessed 0.35 mm below the contact face.
    return cyl(5.7,1.65,(0,0,.35)).union(cyl(3,16,(0,0,2)))

def spring(length):
    r=5.6; wire=.8; turns=20
    path=cq.Wire.makeHelix((length-wire)/turns,length-wire,r)
    return cq.Workplane('XZ').center(r,0).circle(wire/2).sweep(cq.Workplane(obj=path),isFrenet=True).translate((0,0,wire/2))

PRINT_BUILDERS={
 '01_base':base,'02_bridge':bridge,'03_upper_carriage':carriage,
 '04_upper_face_14':lambda:front_plate('upper'),
 '05_upper_cover_14':lambda:rear_cover('upper'),
 '06_lower_face_5':lambda:front_plate('lower'),
 '07_lower_cover_5':lambda:rear_cover('lower'),
 '08_knob':knob,'09_thrust_cup':thrust_cup,
 '10_spacer_1mm':lambda:spacer(1),'11_spacer_5mm':lambda:spacer(5),
 '12_spacer_10mm':lambda:spacer(10),'13_fit_coupon':coupon}

COLORS={'print':(.75,.81,.86),'face':(.96,.96,.93),'cover':(.23,.43,.53),
        'metal':(.64,.65,.66),'electrode':(.77,.48,.23),'pad':(.22,.24,.25),
        'gel':(.20,.75,.81,.4),'stop':(.96,.63,.17)}

def assembly(parts,gap=5,with_springs=True):
    items=[]
    def add(name,shape,kind='print',position=(0,0,0),flip=False,group='fixed'):
        if flip: shape=shape.rotate((0,0,0),(1,0,0),180)
        shape=shape.translate(position)
        items.append(dict(name=name,shape=shape,kind=kind,group=group))
    add('base',parts['01_base'])
    for x in (-66,66):
        for y in (-28,28):
            add(f'rubber_foot_{x}_{y}',cyl(12,4),'pad',(x,y,-4),group='hardware')
    add('bridge',parts['02_bridge'],position=(0,0,D['bridge_z']))
    cf=D['lower_face_z']+gap+D['cassette_thickness']
    add('carriage',parts['03_upper_carriage'],position=(0,0,cf),group='moving')
    for which,flip,z in [('upper',False,D['lower_face_z']+gap),('lower',True,D['lower_face_z'])]:
        prefix='04' if which=='upper' else '06'
        add(which+'_face',parts[prefix+'_'+which+'_face_'+('14' if which=='upper' else '5')],'face',(0,0,z),flip,'cassette_'+which)
        cover=parts[('05' if which=='upper' else '07')+'_'+which+'_cover_'+('14' if which=='upper' else '5')].translate((0,0,D['face_thickness']))
        add(which+'_cover',cover,'cover',(0,0,z),flip,'cassette_'+which)
        for i,(x,y) in enumerate(centers(which),1):
            add(('U' if which=='upper' else 'L')+f'{i:02}',electrode().translate((x,y,0)),'electrode',(0,0,z),flip,'electrodes')
            add(which+f'_pad_{i:02}',pad().translate((x,y,P['contact_height']+P['flange_thickness'])),'pad',(0,0,z),flip,'pads')
        for i,(x,y) in enumerate(mounts(),1):
            add(which+f'_mount_{i}',mount_screw().translate((x,y,0)),'metal',(0,0,z),flip,'hardware')
    # Captive M3 nuts, 0.1 mm off each pocket bottom.
    for i,(x,y) in enumerate(mounts()):
        add(f'base_nut_{i}',nut(5.5,2.4,3.2),'metal',(x,y,.1),'', 'hardware')
        add(f'carriage_nut_{i}',nut(5.5,2.4,3.2),'metal',(x,y,cf+P['carriage_thickness']-2.5),'','hardware')
    for x in (-P['rod_pitch']/2,P['rod_pitch']/2):
        side='left' if x<0 else 'right'
        add(side+'_rod',cyl(P['rod_diameter'],P['rod_length']),'metal',(x,0,D['rod_z']),group='hardware')
        for label,y,z,underhead,length in [('base',-6.5,15,-16,12),('bridge',-10.2,D['bridge_z']+6,-20,16)]:
            n=nut(7,3.2,4.3).rotate((0,0,0),(1,0,0),-90).translate((x,y-1.6,z))
            add(side+'_'+label+'_nut',n,'metal',group='hardware')
            screw=y_cyl(4,length,x,underhead,z).union(y_cyl(7,4,x,underhead-4,z))
            add(side+'_'+label+'_clamp',screw,'metal',group='hardware')
        if with_springs:
            spring_z=cf+P['carriage_thickness']+P['guide_boss_height']
            add(side+'_spring',spring(D['bridge_z']-spring_z),'metal',(x,0,spring_z),group='springs')
    add('M6_drive_nut',nut(10,5.2,6.2),'metal',(0,0,D['bridge_z']+P['m6_nut_depth']-5.2),group='hardware')
    top=cf+P['carriage_thickness']
    add('thrust_cup',parts['09_thrust_cup'],position=(0,0,top-2),group='moving')
    add('thrust_disc',cyl(12,2),'metal',(0,0,top),group='hardware')
    tip=top+2
    screw=cyl(6,P['screw_length'],(0,0,tip)).union(hexagon(10,4,(0,0,tip+P['screw_length'])))
    add('M6x80_drive',screw,'metal',group='hardware')
    add('knob',parts['08_knob'],position=(0,0,tip+P['screw_length']-4),group='moving')
    add('hydrogel_reference',box(P['gel_length'],P['gel_width'],gap),'gel',(0,0,D['lower_face_z']),group='reference')
    if gap in (1,5,10):
        for sign in (-1,1):
            add(f'stop_{sign}',spacer(gap),'stop',(sign*P['mount_x'],0,D['lower_face_z']),group='stop')
    return items

def to_assy(items):
    a=cq.Assembly(name='Hydrogel_fixture_v1')
    for it in items:
        a.add(it['shape'],name=it['name'],color=cq.Color(*COLORS[it['kind']]))
    return a

def check_layout():
    e=P['electrode_size']; pitch=P['electrode_pitch']
    assert pitch>=P['flange_size']+P['flange_clearance']+1, 'Flange pockets too close'
    for which in ('upper','lower'):
        for x,y in centers(which):
            assert abs(x)+e/2<=P['gel_length']/2
            assert abs(y)+e/2<=P['gel_width']/2
            for mx,my in mounts():
                dx=max(abs(x-mx)-(P['flange_size']+P['flange_clearance'])/2,0)
                dy=max(abs(y-my)-(P['flange_size']+P['flange_clearance'])/2,0)
                assert math.hypot(dx,dy)>P['counterbore_diameter']/2
    assert P['rod_pitch']/2-P['rod_diameter']/2>P['cassette_length']/2
    assert P['mount_x']-3>P['gel_length']/2
    assert 13<P['mount_y']-P['counterbore_diameter']/2

def validate(parts):
    import trimesh
    from itertools import combinations
    report={'units':'mm','parameters':P,'derived':D,'parts':{},'sweep':[]}
    check_layout()
    for name,shape in parts.items():
        assert shape.val().isValid(),name+' invalid BREP'
        assert len(shape.solids().vals())==1,name+' is not one solid'
        b=shape.val().BoundingBox()
        report['parts'][name]={'valid_brep':True,'solids':1,'volume_mm3':shape.val().Volume(),'bbox_mm':[b.xlen,b.ylen,b.zlen]}
    # Every integer mm in the intended working range, plus the loading position.
    # Exact solid intersections, including mounting screws, clamp screws, pads,
    # nut pockets and shoulder seating; exclude only soft reference gel and helixes.
    for gap in list(range(1,11))+[P['loading_gap']]:
        items=assembly(parts,gap,with_springs=False)
        items=[a for a in items if a['group']!='reference']
        bounds={a['name']:a['shape'].val().BoundingBox() for a in items}
        overlaps=[]; candidates=0
        for a,b in combinations(items,2):
            aa=bounds[a['name']]; bb=bounds[b['name']]
            if min(aa.xmax,bb.xmax)-max(aa.xmin,bb.xmin)<=1e-5:continue
            if min(aa.ymax,bb.ymax)-max(aa.ymin,bb.ymin)<=1e-5:continue
            if min(aa.zmax,bb.zmax)-max(aa.zmin,bb.zmin)<=1e-5:continue
            candidates+=1
            volume=a['shape'].val().intersect(b['shape'].val()).Volume()
            if volume>1e-5: overlaps.append([a['name'],b['name'],round(volume,6)])
        cf=D['lower_face_z']+gap+D['cassette_thickness']
        spring_length=D['bridge_z']-(cf+P['carriage_thickness']+P['guide_boss_height'])
        tip=cf+P['carriage_thickness']+2
        knob_bottom=tip+P['screw_length']-4
        report['sweep'].append(dict(gap=gap,overlaps=overlaps,candidates=candidates,
            spring_seat_length=spring_length,spring_solid_clearance=spring_length-P['spring_solid_height_max'],
            knob_bridge_clearance=knob_bottom-(D['bridge_z']+P['bridge_thickness']),
            spring_force_total_estimate=2*P['spring_rate_each']*(P['spring_free_length']-spring_length)))
    report['designed_clearances_mm']={
        'cassette_to_20mm_base_boss_radial':1.0,
        'gel_end_to_spacer':P['mount_x']-3-P['gel_length']/2,
        'spacer_end_to_mount_counterbore':P['mount_y']-P['counterbore_diameter']/2-13,
        'adjacent_flange_pocket_web':P['electrode_pitch']-P['flange_size']-P['flange_clearance']}
    return report

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',default=str(HERE.parent));args=ap.parse_args()
    out=Path(args.out);(out/'stl').mkdir(parents=True,exist_ok=True);(out/'step').mkdir(exist_ok=True)
    parts={name:fn() for name,fn in PRINT_BUILDERS.items()}
    for name,s in parts.items():
        print('Export',name,flush=True)
        # Each STL is one individual part, flat side down at Z=0.
        # Rubber feet are purchased items, not printed into the base.
        printable=s
        if name=='02_bridge':
            printable=s.rotate((0,0,0),(1,0,0),180).translate((0,0,P['bridge_thickness']))
        cq.exporters.export(printable,str(out/'stl'/f'{name}.stl'),tolerance=.02,angularTolerance=.08)
        cq.exporters.export(s,str(out/'step'/f'{name}.step'))
    cq.exporters.export(electrode(),str(out/'step'/'electrode_5x5_stepped.step'))
    a=to_assy(assembly(parts,P['assembly_gap']))
    a.export(str(out/'step'/'assembly_gap5.step'))
    to_assy(assembly(parts,P['loading_gap'])).export(str(out/'step'/'assembly_loading20.step'))
    report=validate(parts)
    import trimesh
    for name in parts:
        m=trimesh.load(out/'stl'/f'{name}.stl',force='mesh')
        report['parts'][name].update(stl_watertight=bool(m.is_watertight),stl_components=len(m.split()),stl_volume_mm3=float(m.volume))
        assert m.is_watertight,name+' STL not watertight'
        assert len(m.split())==1,name+' STL has disconnected components'
    (out/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    failures=[r for r in report.get('sweep',[]) if r['overlaps']]
    print('CHECK_RESULT',json.dumps({'parts':len(parts),'failed_positions':failures},ensure_ascii=False),flush=True)
    with (out/'electrode_coordinates.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['ID','X_mm','Y_mm','contact_side','wire_exit_global_Y','face_size_mm'])
        for which in ('upper','lower'):
            for i,(x,y) in enumerate(centers(which),1):
                w.writerow([('U' if which=='upper' else 'L')+f'{i:02}',x,y,'down' if which=='upper' else 'up',(1 if y>0 else -1) if which=='upper' else -1,'5x5'])
    if failures: raise RuntimeError('Interferences found; see verification.json')

if __name__=='__main__':main()
