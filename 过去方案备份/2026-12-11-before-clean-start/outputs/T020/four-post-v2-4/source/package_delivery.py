from pathlib import Path
import hashlib
import json
import zipfile

O=Path(__file__).resolve().parents[1]
r=json.loads((O/'checks/independent_checks.json').read_text())
b=json.loads((O/'checks/blend_readback.json').read_text())
assert (b['electrode_count'],b['foot_count'],b['pcb_seat_count'],b['standoff_count'],b['m3_screw_count'])==(19,4,8,8,16)
assert len(b['connector_headers'])==3 and len(b['scenes'])==3
assert len(r['print_files'])==6 and len(r['assembly_checks'])==6
assert (O/'checks/verification.log').read_text().strip().endswith('ALL_CHECKS_PASS')
assert len(list((O/'images').glob('*.png')))==6

cs=r['countersink_checks']
nom=next(a for a in r['assembly_checks'] if a['gap_mm']==1)
svc=next(a for a in r['assembly_checks'] if a['gap_mm']==9)
assert cs['min_seat_below_electrode_mm']>.299 and 4.19<svc['upper_rod_remaining_mm']<4.21
assert all(g['base_lower_nut_thread_reserve_mm']>3.19 for g in r['assembly_checks'])

v=['# V2.4 验证摘要','',
   '2026-11-09，Blender 5.2.3 LTS 保存并回读三个场景。装配中有 4 件带胶脚杯、8 根 M3×20 铜柱、16 颗 M3×10 沉头螺钉、8 个独立沉头座、两块 PCB、19 个电极和 3 个 XH 插座。','',
   '| STL | 包络尺寸 mm | 网格 |','|---|---|---|']
for k,x in r['print_files'].items():
    assert x['watertight'] and x['components']==1 and x['winding_consistent'] and x['volume_mm3']>0
    v.append(f"| {k} | {'×'.join(f'{e:.4g}' for e in x['dimensions_mm'])} | 单连通、闭合、正体积、Z=0 放平 |")
v.extend(['','| 电极间隙 mm | 刚体穿插 | XH 预留体穿插 | 示例线束穿插 |','|---:|---:|---:|---:|'])
for a in r['assembly_checks']:
    counts=[len(a['intersections_above_0_01mm3']),sum(len(e['collisions']) for c in a['access'] for e in c['checks']),len(a['sample_cable_route_intersections'])]
    assert counts==[0,0,0]
    v.append(f"| {a['gap_mm']:g} | 0 | 0 | 0 |")
v.extend(['',
    f"- 两块 PCB 的 8 个安装孔经装配网格核对均为 Ø3.2 直通孔。两侧 P06 投影最短净距 {cs['min_xy_clearance_between_seats_mm']:.2f} mm，座顶、头顶分别比名义电极工作面低至少 {cs['min_seat_below_electrode_mm']:.2f} / {cs['min_head_below_electrode_mm']:.2f} mm。入铜柱量：PCB 侧 {cs['min_insertion_pcb_side_mm']:.2f} mm、托板侧 {cs['min_insertion_carrier_side_mm']:.2f} mm（按名义几何，不等于实际可用牙深）。",
    f"- 按脚杯商品图标称尺寸，底侧 M6 螺母下留约 {nom['base_lower_nut_thread_reserve_mm']:.1f} mm 牙段；上锁母以上在 1 / 9 mm 间隙时分别留约 {nom['upper_rod_remaining_mm']:.1f} / {svc['upper_rod_remaining_mm']:.1f} mm。实物下缘、螺纹尾端和毛刺未模拟。",
    '- 五个 3.2 mm 方孔对准下电极，14 个上电极投影下方均有承托面。9 mm 换样状态下，托片和样品垂直提升 4 mm、向前平移 95 mm，检查 104 个离散姿态无穿插。未模拟手指或湿样粘附。',
    '- 检测阈值 0.01 mm³。0 / 0.2 mm 为空载名义极限核查，不是实物运行下限。电极凸高按 2 mm 建模；湿样压缩、平面度、螺纹公差、打印收缩、胶体漏导和接触均需首件实测。',
    '',
    '复现：使用 Blender 后台依次运行 source/build_blender.py、source/readback_blend.py；用含 NumPy、Trimesh、manifold3d 的 Python 运行 source/verify_delivery.py。脚本 draw_interface.py、draw_tray.py 和 draw_fasteners.py 生成 SVG 图。',
    ''
])
(O/'checks/验证摘要.md').write_text('\n'.join(v))
fs=sorted(p for p in O.rglob('*') if p.is_file() and not p.name.startswith('.') and p.suffix not in ('.blend1','.zip')
    and p.name!='SHA256SUMS.txt' and 'assembly_meshes' not in p.parts and '__pycache__' not in p.parts)
(O/'SHA256SUMS.txt').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(O)}\n' for p in fs))
full=O.parent/'四螺杆平台_V2.4_M6脚杯_M3通孔_完整包.zip'
all_prints=O.parent/'四螺杆平台_V2.4_仅打印STL.zip'
with zipfile.ZipFile(full,'w',zipfile.ZIP_DEFLATED) as z:
    for p in fs+[O/'SHA256SUMS.txt']:
        z.write(p,O.name+'/'+str(p.relative_to(O)))
with zipfile.ZipFile(all_prints,'w',zipfile.ZIP_DEFLATED) as z:
    for part in sorted((O/'STL_mm').glob('*.stl')):
        z.write(part,part.name)
    z.writestr('READ_ME_mm.txt',
        'V2.4 / 毫米 / 100%比例\nP01 下托板、P02 上托板、P04 水凝胶托片各 1，P06 独立沉头座 8（建议先打一件并另加 2–4 个备件）。P03 通孔试片、P05 电极试片可选。\n'
        'STL 已按打印方向摆正。P01 沉头开口朝床，定位柱朝上；P02 与 P06 沉头口朝上。\nPCB 只开 M3 直通孔（设计 Ø3.2）；沉头在打印件上。先用实物 M3×10 试装，螺钉头与座都须低于焊后电极面。')
for p in [full,all_prints]:
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
    print(f'{p}: {p.stat().st_size:,} bytes')
