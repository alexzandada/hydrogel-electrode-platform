"""Create the V2.6 editable bundle and two print bundles after validation."""
from pathlib import Path
import hashlib
import json
import struct
import zipfile

O=Path(__file__).resolve().parents[1]
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

r=json.loads((O/'checks/independent_checks.json').read_text())
b=json.loads((O/'checks/blend_readback.json').read_text())
motion=r['tray_service_motion']
guides=r['guide_checks']
assert (b['electrode_count'],b['foot_count'],b['pcb_seat_count'],b['standoff_count'],b['m3_screw_count'])==(19,4,8,8,16)
assert len(b['connector_headers'])==3 and len(b['scenes'])==4
assert len(r['print_files'])==6 and len(r['assembly_checks'])==6
assert len(list((O/'images').glob('*.png')))==7
assert motion['poses_checked']==124 and not motion['intersection_hits']
assert len(guides['guides'])==4 and guides['sleeve_clearance_from_pcb_side_mm']>.74
assert guides['premature_withdrawal_5p8_lift_and_3mm_translation_intersection_mm3']>.1
assert len(r['identical_to_v25'])==4
assert abs(r['electrode_and_tray_checks']['nominal_deck_to_electrode_height_mm']-.40)<1e-4
cs=r['countersink_checks']
svc=next(a for a in r['assembly_checks'] if a['gap_mm']==9)
assert cs['min_seat_below_electrode_mm']>.299 and 4.19<svc['upper_rod_remaining_mm']<4.21

lines=['# V2.6 验证摘要','',
    '2026-11-18，使用 Blender 5.2.3 LTS 保存并回读四个场景：总装、爆炸、托片近景、换样。模型仍用 4 件 M6 脚杯、8 根 M3×20 铜柱、16 颗 M3×10 沉头螺钉、8 个 P06、两块 PCB、19 个电极、3 个 XH 插座。','',
    '| STL | 包络尺寸 mm | 网格 |','|---|---|---|']
for name,m in r['print_files'].items():
    assert m['watertight'] and m['components']==1 and m['winding_consistent'] and m['volume_mm3']>0
    lines.append(f"| {name} | {'×'.join(f'{e:.4g}' for e in m['dimensions_mm'])} | 单件、闭合、正体积、Z=0 放平 |")
lines+=['','| 电极间隙 mm | 实体穿插 | XH 预留穿插 | 示例线束穿插 |','|---:|---:|---:|---:|']
for a in r['assembly_checks']:
    counts=(len(a['intersections_above_0_01mm3']),sum(len(e['collisions']) for c in a['access'] for e in c['checks']),len(a['sample_cable_route_intersections']))
    assert counts==(0,0,0)
    lines.append(f"| {a['gap_mm']:g} | 0 | 0 | 0 |")
lines += ['',
    '- 1.60 mm 承托面低于下电极名义 0.40 mm。五个 3.2 mm 窗口露出下电极，14 个上电极投影下保留承托面；导向耳座由 4.60 加到 5.20 mm，只在 PCB 外侧；圆孔与长孔的 XY 尺寸不变。',
    '- 四个 Ø4.5 导柱中，前排为定位圆孔、X 向长圆孔，后排为松配孔。前两柱肩、左后柱肩承托，右后止摆柱肩低 0.20 mm。核对了四孔偏移和托片 X/Y 各 ±0.20 mm 组合平移；抬到 5.80 mm 后提前向前移动 3 mm，仍被导柱挡住。',
    f"- 电极开到 9 mm 后，P04 垂直抬 7.0 mm 再向前平移 95 mm。{motion['poses_checked']} 个离散姿态无穿插；开始横移时托片底面距柱尖 {motion['pin_clearance_at_release_mm']:.2f} mm、样品顶面距上电极 {motion['sample_to_upper_electrodes_mm']:.2f} mm。",
    '- P02、P03、P05、P06 四个 STL 的 SHA256 与 V2.5 一致。PCB 仍为 Ø3.2 通孔，沉头座与名义电极面留 0.30 mm；9 mm 换样工况顶部 M6 螺纹名义余 4.2 mm。',
    '- 检测阈值 0.01 mm³。0 / 0.2 mm 是空载几何核查；不代表建议实验间隙。打印尺寸、焊后平面、湿膜下垂、压力、粘附与导通均需实测。','',
    '复现：在 Blender 后台依次运行 source/build_blender.py、source/readback_blend.py；用含 NumPy、Trimesh、manifold3d 的 Python 运行 source/verify_delivery.py。用 draw_interface.py、draw_tray.py、draw_fasteners.py 生成 SVG 并转为 PNG。','']
(O/'checks/验证摘要.md').write_text('\n'.join(lines))

# Preserve the rendered pixels while omitting workstation metadata.
for p in (O/'images').glob('*.png'):
    raw=p.read_bytes()
    out=bytearray(raw[:8]); pos=8
    while pos<len(raw):
        n,tag=struct.unpack_from('>I4s',raw,pos)
        end=pos+n+12
        if tag not in {b'eXIf',b'tEXt',b'zTXt',b'iTXt'}:
            out.extend(raw[pos:end])
        pos=end
    if bytes(out)!=raw:
        p.write_bytes(out)

manifest=O/'SHA256SUMS.txt'
files=sorted(p for p in O.rglob('*') if p.is_file() and not p.name.startswith('.') and p!=manifest
             and p.suffix not in ('.blend1','.zip','.log') and 'assembly_meshes' not in p.parts and '__pycache__' not in p.parts)
manifest.write_text(''.join(f'{digest(p)}  {p.relative_to(O).as_posix()}\n' for p in files))
full=O.parent/'四螺杆平台_V2.6_加深导向孔_完整包.zip'
all_prints=O.parent/'四螺杆平台_V2.6_整套打印STL.zip'
update=O.parent/'四螺杆平台_V2.6_升级打印STL.zip'
with zipfile.ZipFile(full,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files+[manifest]:
        z.write(p,f'{O.name}/{p.relative_to(O).as_posix()}')
for target in [all_prints,update]:
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for part in sorted((O/'STL_mm').glob('*.stl')):
            if target==all_prints or part.name[:3] in ('P01','P04','P05'):
                z.write(part,part.name)
        kind=('整套：P01、P02、P04 各 1，P06 8；P03/P05 可选。\n' if target==all_prints
            else '已有 V2.4 或 V2.5：只重打 P01、P04 各 1，P05 试片可选。沿用 P02/P03/P06 和全部五金。\n')
        z.writestr('READ_ME_mm.txt','V2.6 / 毫米 / 100% 比例\n'+kind
            +'P01/P04 按 STL 平放，导柱和耳座朝上；二者配套。电极开口约 9 mm 后，托片直抬 7.0 mm 再向 −Y 抽出。\n'
            +'承托面 1.60 mm。首件以湿胶实测接触为准，不能强压到 CAD 标称间隙。')
for p in [full,all_prints,update]:
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        if p==full:
            for payload in files:
                assert hashlib.sha256(z.read(f'{O.name}/{payload.relative_to(O).as_posix()}')).hexdigest()==digest(payload)
    print(f'{p}: {p.stat().st_size:,} bytes')
