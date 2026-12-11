"""Independent read-only audit of the saved V2 assembly; does not save .blend."""
import bpy, bmesh, json, math, itertools
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path('/Users/alexander/Documents/Codex/2026-10-23/xia')
DEST = ROOT / 'work/hydrogel_v2'
FILE = ROOT / 'outputs/hydrogel_simple_v2/hydrogel_simple_V2.blend'
bpy.ops.wm.open_mainfile(filepath=str(FILE))
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
AUDIT = bpy.data.collections.new('INDEPENDENT AUDIT - temporary only')
bpy.context.scene.collection.children.link(AUDIT)
depsgraph = bpy.context.evaluated_depsgraph_get()
VOL_TOL = 0.001  # cubic mm; sub-print-resolution numerical slivers ignored
LENGTH_TOL = 0.0001  # mm; float-coordinate contact-face tolerance

def audit_copy(src, name, shift_z=0.0, local_z=None):
    evaluated = src.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(evaluated)
    for v in mesh.vertices:
        v.co = ((src.matrix_world @ v.co) if local_z is None else v.co) * 1000
        v.co.z += shift_z if local_z is None else local_z
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    AUDIT.objects.link(obj)
    return obj

def bbox(obj):
    return [[min(v.co[i] for v in obj.data.vertices), max(v.co[i] for v in obj.data.vertices)] for i in range(3)]

def intersection(a, b):
    ba, bb = bbox(a), bbox(b)
    overlaps = [min(ba[i][1], bb[i][1]) - max(ba[i][0], bb[i][0]) for i in range(3)]
    if min(overlaps) <= LENGTH_TOL:
        return {'volume_mm3': 0.0, 'method': 'disjoint/touching bounding intervals', 'axis_overlap_mm': overlaps}
    tmp = a.copy()
    tmp.data = a.data.copy()
    AUDIT.objects.link(tmp)
    mod = tmp.modifiers.new('Independent exact solid intersection', 'BOOLEAN')
    mod.operation = 'INTERSECT'
    mod.solver = 'EXACT'
    mod.object = b
    bpy.context.view_layer.objects.active = tmp
    tmp.hide_set(False)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(tmp.data)
    volume = abs(bm.calc_volume(signed=True))
    bm.free()
    bpy.data.objects.remove(tmp, do_unlink=True)
    return {'volume_mm3': volume, 'method': 'Blender EXACT Boolean intersection in millimetre coordinates', 'axis_overlap_mm': overlaps}

basic = {k: next(o for o in bpy.data.objects if o.type == 'MESH' and o.get('PRINT_FILE', '').startswith(k+'_')) for k in ('S01','S02','S03','S04','S05')}
electrodes = sorted([o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('BUY ') and ' electrode 5x5x2' in o.name], key=lambda o:o.name)
bottom = [o for o in electrodes if o.name.startswith('BUY B')]
top = [o for o in electrodes if o.name.startswith('BUY T')]

result = {'source_file': str(FILE), 'scene_frame': 1, 'volume_failure_threshold_mm3': VOL_TOL,
          'coordinate_contact_tolerance_mm': LENGTH_TOL, 'electrode_count': {'lower':len(bottom), 'upper':len(top)},
          'cases': {}, 'issues': [], 'notes': ['Audit is on the saved mesh, not inferred solely from builder assertions.',
          'Endpoint cases use saved optional frame meshes and translate saved upper assembly by g-6 mm. No output files are altered.']}

for g in (6,1,10):
    copies = {}
    for k, src in basic.items():
        if k == 'S03' and g != 6:
            opt = next(o for o in bpy.data.objects if o.type == 'MESH' and o.get('PRINT_FILE', '').startswith(f'G{g:02d}_'))
            copies[k] = audit_copy(opt, f'QA g{g} {k}', local_z=16)
        else:
            copies[k] = audit_copy(src, f'QA g{g} {k}', shift_z=g-6 if k in ('S04','S05') else 0)
    pads = {src.name:audit_copy(src, f'QA g{g} {src.name}', shift_z=g-6 if src in top else 0) for src in electrodes}
    checks = []
    for ka,kb in itertools.combinations(copies,2):
        r = intersection(copies[ka],copies[kb]); r.update({'a':ka,'b':kb,'category':'print/print'}); checks.append(r)
    for name, pad in pads.items():
        for k, part in copies.items():
            r = intersection(pad,part); r.update({'a':name,'b':k,'category':'electrode/print'}); checks.append(r)
    # All electrode/electrode pairs, including between opposite plates.
    for na, nb in itertools.combinations(pads,2):
        r = intersection(pads[na], pads[nb]); r.update({'a':na,'b':nb,'category':'electrode/electrode'}); checks.append(r)
    lower_contacts = [bbox(pads[o.name])[2][1] for o in bottom]
    upper_contacts = [bbox(pads[o.name])[2][0] for o in top]
    measured_gap = min(upper_contacts) - max(lower_contacts)
    seat_distances = []
    for side, sources, carrier_key in (('lower',bottom,'S02'),('upper',top,'S04')):
        bm = bmesh.new(); bm.from_mesh(copies[carrier_key].data)
        tree = BVHTree.FromBMesh(bm)
        for src in sources:
            bounds = bbox(pads[src.name]); cx=sum(bounds[0])/2; cy=sum(bounds[1])/2
            back_z = bounds[2][0] if side == 'lower' else bounds[2][1]
            for dx,dy in ((2,0),(-2,0),(0,2),(0,-2)):
                point = Vector((cx+dx,cy+dy,back_z))
                nearest,normal,face,distance=tree.find_nearest(point)
                seat_distances.append(distance)
        bm.free()
    if max(seat_distances) > LENGTH_TOL:
        result['issues'].append(f'Gap {g}: electrode backface does not coincide with seat floor at sampled points')
    failures = [r for r in checks if r['volume_mm3'] > VOL_TOL]
    if abs(measured_gap-g) > LENGTH_TOL:
        result['issues'].append(f'Gap {g}: measured contact distance {measured_gap}')
    if failures:
        result['issues'].append(f'Gap {g}: {len(failures)} positive-volume overlaps')
    result['cases'][str(g)] = {'contact_gap_mm':measured_gap,
        'lower_contact_z_range_mm':[min(lower_contacts),max(lower_contacts)],
        'upper_contact_z_range_mm':[min(upper_contacts),max(upper_contacts)],
        'part_z_intervals_mm':{k:bbox(p)[2] for k,p in copies.items()},
        'checks_count':len(checks), 'exact_boolean_checks':sum(r['method'].startswith('Blender') for r in checks),
        'seat_floor_sample_count':len(seat_distances), 'maximum_pad_backface_to_seat_floor_distance_mm':max(seat_distances),
        'actual_lower_pad_proud_mm':max(lower_contacts)-bbox(copies['S02'])[2][1],
        'actual_upper_pad_proud_mm':bbox(copies['S04'])[2][0]-min(upper_contacts),
        'maximum_intersection_mm3':max(r['volume_mm3'] for r in checks),
        'positive_volume_failures':failures, 'checks':checks}
    for ob in list(copies.values())+list(pads.values()): bpy.data.objects.remove(ob, do_unlink=True)

def sample_inside_local(src, x, y, z):
    # Work in original local metre coordinates. Closed mesh nearest-surface normals
    # classify points sufficiently far from any surface.
    bm = bmesh.new(); bm.from_mesh(src.data)
    tree = BVHTree.FromBMesh(bm)
    p = Vector((x*.001,y*.001,z*.001))
    co,normal,face,distance = tree.find_nearest(p)
    inside = (p-co).dot(normal) < -1e-8
    bm.free()
    return bool(inside)

boss_samples=[]
for key in ('S01','S05'):
    for x in (-55,55):
        for angle in (0,90,180,270):
            for z in (.5,3.5,7.5):
                xx=x+5*math.cos(math.radians(angle)); yy=5*math.sin(math.radians(angle))
                inside=sample_inside_local(basic[key],xx,yy,z)
                boss_samples.append({'part':key,'bolt_x':x,'radius_mm':5,'angle_deg':angle,'local_z_mm':z,'inside_solid':inside})
if not all(r['inside_solid'] for r in boss_samples): result['issues'].append('One or more full-height boss samples were not solid')
result['boss_material_sampling']={'samples':boss_samples,'all_48_points_inside_solid':all(r['inside_solid'] for r in boss_samples),
   'limitation':'Finite material samples at radius5, depths0.5/3.5/7.5mm; this is not a load or stress test.'}

# Seat bottom / contact distances from actual saved electrode and printed mesh.
result['seat_analysis']={'nominal_own_plate_z_overlap_mm':1.85,
    'actual_electrode_print_positive_volume_checked':True,
    'interpretation':'Each pad extends1.85mm into its empty pocket, touches the pocket floor, and protrudes0.15mm into the sample window. Boolean checks distinguish this from an overlap with solid plastic.'}
result['status']='PASS_GEOMETRY' if not result['issues'] else 'FAIL'
(DEST/'independent_geometry_qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
lines=['# V2 独立几何检查（保存后的 Blender 文件）','',
       f"结论：{result['status']}。读取 `hydrogel_simple_V2.blend` 的第1帧，只在临时场景副本中检测，未保存或改动交付文件。",'',
       '## 实际检查','',
       '- 上电极14个、下电极5个；读取实际金属网格。',
       '- 默认6mm，以及用已保存可选限位框替换并移动上部得到的1mm、10mm端点装配：分别检查5个打印件全部10对、19个电极对全部5件的95对、电极之间全部171对。',
       '- 含后方一体扎带耳的完整打印网格参与碰撞检查；上板和上盖按实际翻转变换参与。共同接触面允许，数值容差0.0001mm，正体积阈值0.001mm³。']
for g in (6,1,10):
    r=result['cases'][str(g)]
    lines.append(f"- 目标{g}mm：实际接触面距离{r['contact_gap_mm']:.6f}mm；{r['checks_count']}对检查（其中{r['exact_boolean_checks']}对运行实体布尔），最大相交体积{r['maximum_intersection_mm3']:.9f}mm³，超阈值{len(r['positive_volume_failures'])}对。19片电极各取背面4点，76点到实际座底的最大距离{r['maximum_pad_backface_to_seat_floor_distance_mm']:.8f}mm；实际上下凸出量各约0.15mm。")
lines += ['- 两护盖的两螺孔周围，在半径5mm、四个方向、局部高度0.5/3.5/7.5mm共48个采样点均位于实体内：'+str(result['boss_material_sampling']['all_48_points_inside_solid'])+'。这核查了实心承压柱几何，不能据此判断允许拧紧力。','',
          '## 解析与首件限制','',
          '- 1–10mm的其他间距由同一尺寸链得到：限位框高g+0.30mm，两片电极各凸0.15mm，理论接触面间距g；本报告实际运算的是1、6、10mm。',
          '- 电极在空槽内嵌入1.85mm，与打印实体零正体积相交；袋底接触、侧面装配余量和0.15mm凸出仍需用实际金属片与打印试配片验证。',
          '- 没有实物材料兼容、密封、导电胶粘接、夹紧后中心挠度、载荷或电化学测试。不可把本几何检查称为实物可靠性认证。','']
if result['issues']: lines += ['发现问题：']+['- '+i for i in result['issues']]
(DEST/'independent_geometry_qa.md').write_text('\n'.join(lines))
print(json.dumps({'status':result['status'],'issues':result['issues'],'cases':{g:{k:v for k,v in r.items() if k not in ('checks','positive_volume_failures')} for g,r in result['cases'].items()}}))
