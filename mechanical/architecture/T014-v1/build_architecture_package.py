"""Recalculate the 5 mm architecture. Does not build or modify CAD or old V3 files."""
import argparse
import csv
import hashlib
import html
import json
import math
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '087c18e9573cf332a0be2c34a27a4a3e421e2629'
T013 = '388586956e886094c5564ff972663bcd4b40e5b9'


def write_json(name, value):
    with (HERE / name).open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def write_csv(name, rows):
    with (HERE / name).open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def r(value):
    return round(value, 6)


def dimensions(gap):
    # The seat floor and both PCB-to-carrier offsets retain their V3 thickness.
    t, p, plate, h, pcb = 5.0, .05, 9.0, 4.6, 1.6
    depth, base_z = t - p, 24.0
    lower = base_z + plate
    upper = lower + gap + 2 * p
    pcb_offset = depth + h
    cap_top = upper + pcb_offset + pcb + 4.0 + 8.0
    result = dict(
        gap_mm=gap,
        stop_height_mm=upper - base_z,
        lower_wet_datum_z_mm=lower,
        lower_contact_z_mm=lower + p,
        lower_electrode_back_z_mm=lower + p - t,
        lower_pcb_pogo_face_z_mm=lower - pcb_offset,
        lower_pcb_other_face_z_mm=lower - pcb_offset - pcb,
        upper_wet_datum_z_mm=upper,
        upper_contact_z_mm=upper - p,
        upper_electrode_back_z_mm=upper - p + t,
        upper_pcb_pogo_face_z_mm=upper + pcb_offset,
        upper_pcb_other_face_z_mm=upper + pcb_offset + pcb,
        upper_carrier_dry_face_z_mm=upper + plate,
        cap_top_z_mm=cap_top,
        sleeve_top_z_mm=cap_top + 3,
        sleeve_bottom_z_mm=cap_top + 3 - 23,
        sleeve_to_beam_lower_collar_mm=74 - cap_top - 3,
        sleeve_to_base_collar_mm=cap_top + 3 - 23 - 24,
        cap_to_beam_mm=82 - cap_top,
        spindle_thread_start_z_mm=cap_top + 8.1,
        spindle_thread_end_z_mm=cap_top + 53.6,
        beam_nut_bottom_z_mm=83,
        beam_nut_top_z_mm=88,
        upper_carrier_screw_tip_z_mm=upper + 22,
        upper_carrier_nut_bottom_z_mm=cap_top - 5.5,
        upper_carrier_nut_top_z_mm=cap_top - 5.5 + 2.4,
        upper_screw_to_cap_top_mm=cap_top - upper - 22,
    )
    return {key: r(value) for key, value in result.items()}


def draw_image():
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('RGB', (1600, 1030), '#f6f8fb')
    draw = ImageDraw.Draw(image)
    font_path = Path('C:/Windows/Fonts/msyh.ttc')
    if not font_path.is_file():
        raise RuntimeError('Chinese font unavailable. Use --no-image for dimension calculation only.')
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1030" viewBox="0 0 1600 1030">',
           '<rect width="1600" height="1030" fill="#f6f8fb"/>',
           '<g font-family="Microsoft YaHei, sans-serif">']

    def rect(box, fill, stroke='#253b4b', width=2):
        draw.rectangle(box, fill=fill, outline=stroke, width=width)
        x1, y1, x2, y2 = box
        svg.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def line(points, fill='#253b4b', width=3):
        draw.line(points, fill=fill, width=width)
        svg.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in points)}" fill="none" stroke="{fill}" stroke-width="{width}"/>')

    def text(x, y, value, size=25, fill='#152f43'):
        draw.text((x, y), value, fill=fill, font=ImageFont.truetype(str(font_path), size))
        svg.append(f'<text x="{x}" y="{y+size}" font-size="{size}" fill="{fill}">{html.escape(value)}</text>')

    text(55, 28, '水凝胶多电极平台 · 5 mm电极机械架构', 40)
    text(55, 88, '定位槽坐实 · 侧胶防脱 · 周边封边 · 背面顶针连接', 26)
    text(55, 135, '架构示意，不按比例；本图不是已重建CAD或加工图。', 22, '#7a4a00')
    # Overview: 19 electrodes represented by schematic pads, not a dimensioned CAD projection.
    rect((125, 230, 148, 790), '#aab7c4')
    rect((820, 230, 843, 790), '#aab7c4')
    rect((100, 242, 870, 285), '#394f61')
    rect((450, 202, 520, 229), '#394f61')
    rect((478, 229, 492, 368), '#b3bfc9')
    rect((460, 368, 510, 388), '#8b9ba8')
    rect((170, 390, 800, 473), '#394f61')
    rect((270, 455, 700, 468), '#64ad88')
    for x in range(300, 691, 60):
        line([(x, 468), (x, 505)], '#b08b22', 5)
    rect((170, 505, 800, 555), '#32969a')
    for x in range(300, 691, 60):
        rect((x - 12, 526, x + 12, 561), '#d7b251')
        line([(x, 468), (x, 526)], '#b08b22', 5)
    rect((260, 565, 720, 620), '#c8ece6', '#5e9f97')
    rect((170, 632, 800, 682), '#32969a')
    for x in range(360, 601, 60):
        rect((x - 12, 626, x + 12, 661), '#d7b251')
        line([(x, 662), (x, 714)], '#b08b22', 5)
    rect((150, 710, 820, 800), '#394f61')
    rect((320, 711, 660, 724), '#64ad88')
    for x in (210, 760):
        rect((x - 17, 558, x + 17, 632), '#d99b42')
    text(175, 822, '三个限位在工作区外；图中仅示意两处', 22)
    text(175, 859, 'g = 电极工作面间距，默认6 mm，可配1–10 mm', 22)
    text(80, 916, '框架：中央M6＋双Ø8×120光轴；横梁比原V3上移6 mm', 24)
    # Right legend and single-electrode section.
    text(930, 208, '整机从上到下', 28)
    labels = ['① 横梁＋中央M6球头螺杆', '② 上承压壳（承受螺杆推力）',
              '③ 上被动PCB＋14顶针', '④ 上9 mm载板＋14电极',
              '⑤ 预制75×25 mm水凝胶', '⑥ 下9 mm载板＋5电极',
              '⑦ 下被动PCB＋5顶针＋底座']
    for i, value in enumerate(labels):
        text(930, 257 + i * 42, value, 23)
    text(930, 583, '单个电极：湿侧 → 干侧', 26)
    text(930, 628, '5×5工作面完整露出，名义凸出0.05', 22)
    text(930, 670, '电极厚5.00，定位槽深4.95', 22)
    text(930, 712, '9 mm载板保留4.05 mm槽底支承', 22)
    text(930, 754, '中央针孔Ø2.4；侧胶防顶出、封边防渗', 22)
    text(930, 796, 'PCB针面至电极背面：4.60 mm', 22)
    text(930, 838, '顶针不定位电极，不靠凝胶抵住弹力', 22)
    text(930, 902, '默认三限位：15.10 mm高 × 3', 23, '#805000')
    text(55, 980, 'T014 V1 · 工程方案；尺寸链已算术复核，CAD干涉、材料和实物精度待验证', 23, '#5c6872')
    svg.extend(['</g>', '</svg>'])
    image.save(HERE / 'mechanical_architecture.png')
    with (HERE / 'mechanical_architecture.svg').open('w', encoding='utf-8', newline='\n') as handle:
        handle.write('\n'.join(svg) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-image', action='store_true')
    args = parser.parse_args()
    original = json.loads((ROOT / 'design_parameters.json').read_text(encoding='utf-8'))
    assert original['electrode_mm'] == [5, 5, 2.0]
    assert original['PCB_pogo_face_to_wet_datum_mm'] == 6.55
    assert original['electrode_pocket_mm'] == [5.3, 5.3, 1.95]
    default = dimensions(6)
    rows = [dimensions(g) for g in list(range(1, 11)) + [14]]
    write_csv('dimension_chain.csv', rows)
    channels = []
    with (ROOT / 'electrode_channels.csv').open(encoding='utf-8-sig', newline='') as handle:
        for old in csv.DictReader(handle):
            top = old['side'] == 'TOP'
            prefix = 'upper' if top else 'lower'
            channels.append(dict(channel=old['channel'], x_world_mm=float(old['x_world_mm']),
                                 y_world_mm=float(old['y_world_mm']), side=old['side'],
                                 contact_z_gap6_mm=default[prefix + '_contact_z_mm'],
                                 electrode_back_z_mm=default[prefix + '_electrode_back_z_mm'],
                                 pcb_pogo_face_z_mm=default[prefix + '_pcb_pogo_face_z_mm'],
                                 PCB_pogo_face=old['PCB_pogo_face'],
                                 connector_logical_index=int(old['connector_signal_index']),
                                 pogo_height_mm=4.6))
    write_csv('electrode_channels.csv', channels)
    parts = [
        ('P01', '底座/下干腔', 1, '保留几何候选', '170×112×24；下PCB针面Z23.45'),
        ('P02', '下5电极载板', 1, '重建', '160×100×9；槽深4.95；前导流和样品边随湿面上移3'),
        ('P03', '上14电极载板', 1, '重建', '160×100×9；槽深4.95；全部贯通孔需适配9厚'),
        ('P04', '上承压壳', 1, '保留几何候选并上移6', '高14.15；g6顶Z62.25'),
        ('P05', '横梁', 1, '保留几何候选并上移6', '170×40×16；Z82–98'),
        ('P06', '左圆孔导向套', 1, '保留候选', 'Ø8.3打印孔，实物试配'),
        ('P07', '右X放松导向套', 1, '保留候选', '9.3×8.3打印长圆孔，实物试配'),
        ('P08', '同档等高限位', 3, '重建', 'H=g+9.10；g6为15.10'),
        ('P09', '中央M6旋钮', 1, '保留候选', '金属螺母传扭矩'),
        ('A02-5', '新版试配片', 1, '新制工具', '验证5 mm电极和9 mm载板尺寸链'),
        ('J01/J02', '上下点胶阵列治具', 2, '新制工具', '10 mm节距；不装入整机'),
        ('E', '电极块', 19, '外购/加工', '5×5×5；材料待核实；逐块测厚'),
        ('G', '精磨光轴', 2, '长度改变', 'Ø8×120；Z1–121'),
        ('C', '光轴轴环', 6, '保留接口/移位', 'Z16–24、74–82、98–106'),
        ('S', '球头螺杆和匹配压脚', 1, '保留接口', 'M6×50；组合包络约53.6'),
        ('PCB', '被动PCB', 2, '保留XY接口/重新出图', '1.6厚；下针面Z23.45，上针面g6Z48.65'),
        ('PIN', '背面顶针', 19, '保留型号候选', 'Harwin P70-2100045R；目标工作高4.60'),
        ('M3-C', '载板沉头螺钉', 8, '长度改变候选', 'M3×22；验证全螺母啮合和无顶出'),
    ]
    write_csv('parts_and_changes.csv', [dict(id=a, name=b, qty=c, change=d, interface=e) for a,b,c,d,e in parts])
    parameters = dict(
        status='工程架构方案值；非已重建CAD/制造尺寸', task='T014', version='v1',
        date='2026-10-25', timezone='Asia/Hong_Kong', base_commit=BASE,
        sample_mm=[75, 25], working_gap_range_mm=[1, 10], loading_gap_target_mm=14,
        default_gap_mm=6, electrode_mm=[5, 5, 5], electrode_pocket_mm=[5.3, 5.3, 4.95],
        carrier_mm=[160, 100, 9], remaining_seat_floor_mm=4.05,
        contact_proud_nominal_mm=.05, pogo_working_height_target_mm=4.6,
        pogo_project_acceptance_mm=[4.5, 4.7], PCB_thickness_mm=1.6,
        PCB_pogo_face_to_wet_datum_mm=9.55, base_mm=[170, 112, 24],
        upper_cap_height_mm=14.15, upper_cap_pressure_floor_mm=8,
        beam_mm=[170, 40, 16], beam_z_interval_mm=[82, 98],
        guide_shaft_mm=[8, 120], guide_shaft_z_interval_mm=[1, 121],
        guide_centres_mm=[[-70, 0], [70, 0]],
        guide_collar_intervals_mm=[[16, 24], [74, 82], [98, 106]],
        stops_centres_mm=[[-53, -32], [53, -32], [0, 40]], stop_diameter_mm=14,
        stop_height_formula='g + 9.10', default_stop_height_mm=15.1,
        carrier_screw_nominal_candidate='M3x22 countersunk, 8 pcs',
        connector_status='保留33.5×9×18包络；20/16位候选及实际料号/针号未统一',
        derived_default_gap6=default,
        no_new_individual_clamps=True, no_added_preload_springs=True,
        cad_regenerated=False, physical_verified=False,
    )
    write_json('architecture_parameters.json', parameters)
    checks = []

    def check(name, condition, evidence):
        checks.append(dict(name=name, passed=bool(condition), evidence=evidence))
        if not condition:
            raise AssertionError(name)

    eq = lambda a,b: math.isclose(a, b, abs_tol=1e-8)
    check('槽底材料厚度保留原V3', eq(9-4.95, 6-1.95), '两版均4.05 mm，中央针孔除外')
    check('默认下PCB针面保留原坐标', eq(default['lower_pcb_pogo_face_z_mm'], 30-6.55), 'Z23.45')
    check('上模块相对原版上移6 mm', eq(default['cap_top_z_mm'], 36.1+20.15+6), 'g6壳顶Z62.25')
    for d in rows:
        g = d['gap_mm']
        check(f'g{g}电极面距', eq(d['upper_contact_z_mm']-d['lower_contact_z_mm'], g), f'{g} mm')
        check(f'g{g}上下顶针各4.60', eq(d['lower_electrode_back_z_mm']-d['lower_pcb_pogo_face_z_mm'],4.6)
              and eq(d['upper_pcb_pogo_face_z_mm']-d['upper_electrode_back_z_mm'],4.6), '背面到针面，不含PCB厚度')
        check(f'g{g}三点限位建立上基准', eq(24+d['stop_height_mm'], d['upper_wet_datum_z_mm']), f'H={d["stop_height_mm"]}')
        check(f'g{g}导向套轴向余量', d['sleeve_to_beam_lower_collar_mm'] > 0 and d['sleeve_to_base_collar_mm'] > 0, '仅Z包络，未做3D干涉')
        check(f'g{g}M6螺纹覆盖横梁螺母', d['spindle_thread_start_z_mm'] <= 83 and d['spindle_thread_end_z_mm'] >= 88, '83–88 mm螺母；简化包络')
        check(f'g{g}上载板M3x22覆盖螺母且不顶出', d['upper_carrier_screw_tip_z_mm'] >= d['upper_carrier_nut_top_z_mm']
              and d['upper_screw_to_cap_top_mm'] > 0 and d['upper_wet_datum_z_mm'] < d['upper_carrier_nut_bottom_z_mm'], '2.4 mm螺母；壳顶余1.15')
    check('下板M3x22覆盖螺母且不出底座', 33-22 < 13.6 and 33 > 16 and 33-22 > 0, '端Z11，螺母13.6–16')
    check('120 mm杆完整包容全部轴环', 1 <= 16 and 121 >= 106, '最上轴环98–106；100 mm杆原端Z101不足')
    check('19个独立编号', len(channels)==19 and len({c['channel'] for c in channels})==19, '上14，下5，保留原CSV顺序')
    check('阵列位于75x25样品内', all(abs(c['x_world_mm'])+2.5 <= 37.5 and abs(c['y_world_mm'])+2.5 <= 12.5 for c in channels), '完整5×5工作面在样品XY边界内')
    check('未误把原STL当5mm版', original['electrode_mm'][2]==2.0 and parameters['cad_regenerated'] is False, '旧V3保留，另行出新版CAD')
    sources=[]
    for relative in ['README_先读.md','design_parameters.json','source/build_v3.py',
                     'electrode_channels.csv','首件验收.md','采购清单.csv',
                     'PCB_mechanical_only/interfaces.json','AGENTS.md']:
        data=(ROOT/relative).read_bytes()
        sources.append(dict(path=relative, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                            url=f'https://github.com/alexzandada/hydrogel-electrode-platform/blob/{BASE}/{relative}'))
    supplemental=[]
    t013_path='docs/handoffs/20261025-T013-v2-win-adjustable-voltage.md'
    content=subprocess.run(['git','-C',str(ROOT),'show',f'{T013}:{t013_path}'],capture_output=True,check=True).stdout
    supplemental.append(dict(commit=T013,path=t013_path,sha256=hashlib.sha256(content).hexdigest(),
                             use='仅记录电路外置与连接器20/16位待统一，不合并T013工作'))
    write_json('sources.json', dict(base_commit=BASE, sources=sources, supplemental=supplemental))
    report=dict(status='名义算术与一维包络核算通过', checks=checks,
                check_count=len(checks), date='2026-10-25',
                not_performed=['5 mm CAD重建','STL网格/单位检查','三维装配干涉和操作可达性',
                               '打印/机加工公差实测','受力/挠曲/蠕变','顶针完整力曲线和接触测试',
                               '胶及材料相容性','浸泡防渗与防推出','实物电化学实验'],
                note='通过仅针对列出的名义尺寸关系，不能作为制造或实物通过证据')
    write_json('validation_record.json', report)
    if not args.no_image:
        draw_image()
    print(f'PASS: {len(checks)} nominal arithmetic/1D envelope checks. CAD and physical checks NOT performed.')


if __name__ == '__main__':
    main()
