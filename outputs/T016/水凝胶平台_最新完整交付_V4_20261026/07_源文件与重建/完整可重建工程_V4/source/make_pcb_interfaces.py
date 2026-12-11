#!/usr/bin/env python3
"""V3 mechanical PCB handoff. No electrical design, footprints or fabrication data."""
from pathlib import Path
import csv, json, math, html, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'PCB_mechanical_only'
SPECS = json.loads((OUT / 'interfaces.json').read_text())
with (OUT.parent / 'electrode_channels.csv').open(encoding='utf-8-sig', newline='') as f:
    CHANNELS = list(csv.DictReader(f))
CONN = (33.5, 9.0)  # combined header / mated-plug envelope used by V3 CAD
BACK_KEEPOUT_D = 12.0
BACK_BOSS_D = 10.0  # verified against the two support-boss constructions in build_5mm.py
HEAD_D = 5.5


def inside(p, poly):
    x, y = p; hit = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > y) != (b[1] > y):
            if x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]: hit = not hit
    return hit


def seg_dist(p, a, b):
    vx, vy = b[0]-a[0], b[1]-a[1]
    q = max(0, min(1, ((p[0]-a[0])*vx+(p[1]-a[1])*vy)/(vx*vx+vy*vy)))
    return math.hypot(p[0]-a[0]-q*vx, p[1]-a[1]-q*vy)


def edge_clear(p, poly):
    return min(seg_dist(p, a, b) for a,b in zip(poly, poly[1:]+poly[:1]))


def rect_points(cx, cy, w, h):
    return [(cx-w/2,cy-h/2),(cx+w/2,cy-h/2),(cx+w/2,cy+h/2),(cx-w/2,cy+h/2)]


def verify(spec, ch):
    poly = spec['outline_mm']; top = spec['side']=='TOP'
    pts = [tuple(p) for p in spec['pogo_centres_mm']]
    assert len(ch)==(14 if top else 5)
    assert len(set(pts))==len(pts)
    assert [(float(r['x_world_mm']),float(r['y_world_mm'])) for r in ch]==pts
    assert all(r['PCB_pogo_face']==spec['pogo_face'] for r in ch)
    assert spec['pogo_face']==('BOTTOM' if top else 'TOP')
    expected = [(x,y) for y in (-5,5) for x in range(-30,31,10)] if top else [(x,0) for x in range(-20,21,10)]
    assert pts==expected, 'Channel coordinates or ordering changed'
    assert [int(r['connector_signal_index']) for r in ch]==list(range(1,len(ch)+1))
    assert len(spec['mount_holes_mm'])==4
    assert tuple(spec['slot_at_mm']) in map(tuple,spec['mount_holes_mm'])
    assert spec['slot_size_mm']==[4.2,3.2]
    for p in pts:
        assert inside(p,poly) and edge_clear(p,poly)>spec['pin_solder_pad_mm']/2
        assert all(inside(q,poly) for q in rect_points(*p,5,5))
    for p in spec['mount_holes_mm']:
        # The elongated hole adds 0.5 mm to each x end of a 3.2 mm diameter hole.
        rr = spec['round_hole_mm']/2
        if list(p)==spec['slot_at_mm']: rr += .5
        assert inside(p,poly) and edge_clear(p,poly)>rr
        assert edge_clear(p,poly)>=BACK_BOSS_D/2, 'Backing boss exceeds board edge'
    cx,cy=spec['connector_centre_mm']
    assert all(inside(p,poly) for p in rect_points(cx,cy,*CONN))
    rails=spec['recessed_ribs_reference']; x0,x1=rails['x_range_mm']; w=rails['strip_width_mm']
    for y in rails['centres_y_mm']:
        assert all(inside(p,poly) for p in rect_points((x0+x1)/2,y,x1-x0,w))
        # Pins and pad circles must not cross the support strips on the opposite face.
        assert all(abs(py-y)>w/2+spec['pin_solder_pad_mm']/2 for px,py in pts)
    xs,ys=zip(*pts)
    env=[max(xs)-min(xs)+5,max(ys)-min(ys)+5]
    assert env==([65,15] if top else [45,5])
    return {'side':spec['side'],'pogo_count':len(ch),'pogo_face':spec['pogo_face'],
        'electrode_contact_envelope_mm':env,'three_round_holes_plus_one_slot':True,
        'slot_mm':spec['slot_size_mm'],'minimum_pad_to_outline_clearance_mm':round(min(edge_clear(p,poly)-spec['pin_solder_pad_mm']/2 for p in pts),3),
        'connector_envelope_fits_outline':True,'support_lands_clear_pins_and_pads':True,
        'units':'mm','view':'world XY, looking down +Z to -Z; no coordinate mirroring',
        'not_electrical_fabrication_data':True}


LAYERS = [('BOARD_OUTLINE',7),('MOUNT_DRILL',1),('POGO_DRILL',1),('POGO_PAD_REF',3),
          ('BACK_COMPONENT_KEEPOUT',6),('RECESSED_RIB_REFERENCE',8),('FRONT_SCREW_HEAD_REF',6),('CONNECTOR_ENVELOPE',5),
          ('CONTACT_FACE_REF',8),('CHANNEL_LABEL',2),('NOTES',7)]


class DXF:
    def __init__(self): self.ent=[]
    def add(self,typ,layer,*codes):
        sub={'LWPOLYLINE':'AcDbPolyline','LINE':'AcDbLine','CIRCLE':'AcDbCircle','ARC':'AcDbCircle','TEXT':'AcDbText'}[typ]
        self.ent += [(0,typ),(100,'AcDbEntity'),(8,layer),(100,sub)]
        if typ=='ARC':
            self.ent += list(codes[:-2])+[(100,'AcDbArc')]+list(codes[-2:])
        else:
            self.ent += list(codes)
        if typ=='TEXT': self.ent += [(100,'AcDbText')]
    def poly(self,layer,pts):
        self.add('LWPOLYLINE',layer,(90,len(pts)),(70,1),*[(c,v) for x,y in pts for c,v in [(10,x),(20,y)]])
    def line(self,layer,a,b): self.add('LINE',layer,(10,a[0]),(20,a[1]),(30,0),(11,b[0]),(21,b[1]),(31,0))
    def circle(self,layer,p,d): self.add('CIRCLE',layer,(10,p[0]),(20,p[1]),(30,0),(40,d/2))
    def arc(self,layer,p,r,a,b): self.add('ARC',layer,(10,p[0]),(20,p[1]),(30,0),(40,r),(50,a),(51,b))
    def text(self,layer,p,s,h=1.7): self.add('TEXT',layer,(10,p[0]),(20,p[1]),(30,0),(40,h),(1,s))
    def write(self,path):
        h=[(0,'SECTION'),(2,'HEADER'),(9,'$ACADVER'),(1,'AC1015'),(9,'$INSUNITS'),(70,4),(9,'$MEASUREMENT'),(70,1),(0,'ENDSEC'),(0,'SECTION'),(2,'TABLES'),(0,'TABLE'),(2,'LAYER'),(5,'1'),(330,'0'),(100,'AcDbSymbolTable'),(70,len(LAYERS))]
        for idx,(name,col) in enumerate(LAYERS,2): h += [(0,'LAYER'),(5,format(idx,'X')),(330,'1'),(100,'AcDbSymbolTableRecord'),(100,'AcDbLayerTableRecord'),(2,name),(70,0),(62,col),(6,'CONTINUOUS')]
        h += [(0,'ENDTAB'),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES')]
        h += self.ent+[(0,'ENDSEC'),(0,'EOF')]
        path.write_text(''.join(f'{c}\n{v}\n' for c,v in h),encoding='ascii')


def make_dxf(spec,ch,path):
    d=DXF(); d.poly('BOARD_OUTLINE',spec['outline_mm'])
    for p in spec['mount_holes_mm']:
        if p==spec['slot_at_mm']:
            x,y=p; w,h=spec['slot_size_mm']; r=h/2; q=(w-h)/2
            d.line('MOUNT_DRILL',(x-q,y+r),(x+q,y+r));d.line('MOUNT_DRILL',(x-q,y-r),(x+q,y-r))
            d.arc('MOUNT_DRILL',(x+q,y),r,270,90); d.arc('MOUNT_DRILL',(x-q,y),r,90,270)
        else: d.circle('MOUNT_DRILL',p,spec['round_hole_mm'])
        d.circle('BACK_COMPONENT_KEEPOUT',p,BACK_KEEPOUT_D); d.circle('FRONT_SCREW_HEAD_REF',p,HEAD_D)
    for p,r in zip(spec['pogo_centres_mm'],ch):
        d.circle('POGO_DRILL',p,spec['pin_hole_mm']); d.circle('POGO_PAD_REF',p,spec['pin_solder_pad_mm'])
        d.poly('CONTACT_FACE_REF',rect_points(*p,5,5)); d.text('CHANNEL_LABEL',(p[0]-2,p[1]+3.4),r['channel'],1.4)
    k=spec['recessed_ribs_reference']; a,b=k['x_range_mm']
    for y in k['centres_y_mm']: d.poly('RECESSED_RIB_REFERENCE',rect_points((a+b)/2,y,b-a,k['strip_width_mm']))
    d.poly('CONNECTOR_ENVELOPE',rect_points(*spec['connector_centre_mm'],*CONN))
    notes=[f"T016 V4 / 5mm {spec['side']} PCB - MECHANICAL INTERFACE ONLY",'UNITS: mm; PCB thickness 1.60',
      'World XY viewed from above. +Y = fixture rear.',f"POGO face: {spec['pogo_face']}; support keepouts on opposite face.",
      'Pogo reference: Harwin P70-2100045R', 'Pogo hole diameter 1.00 +/-0.05; pad diameter 2.64.',
      '3x diameter 3.20 holes + 1x 4.20 x 3.20 obround.',
      'Connector rectangle = 33.50 x 9.00 combined plug envelope.', 'Connector combined projection from pogo face <=18 mm.',
      'Connector type and physical pin numbering NOT selected.', 'Signal indices in CSV are logical channels, not assigned connector pins.',
      'Only4 mounting-hole lands contact PCB. All ribs recessed3.00 from back face.', 'Mount boss diameter10.0; back-face solder/component/exposed-copper keepout diameter12.0.',
      'Rear solder/residual lead/component envelope <=2.00; minimum spare gap1.00.',
      'NOT Gerbers. No routing, schematic, drill file or manufacturing release.',
      'Do not mirror coordinates manually when assigning the upper pogo bottom layer.']
    for i,s in enumerate(notes): d.text('NOTES',(-45,-30-i*3),s,1.5)
    d.write(path)


def make_svg(spec,ch,path):
    S=8; ox,oy=680,590
    def p(x,y): return ox+x*S,oy-y*S
    def text(x,y,s,size=19,fill='#172534',anchor='start',weight=400):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{html.escape(s)}</text>'
    v=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1280" viewBox="0 0 1400 1280">',
       '<rect width="1400" height="1280" fill="#f8fafc"/>',
       '<g font-family="Arial, Helvetica, sans-serif">',text(60,60,f"HYDROGEL T016 V4 / 5mm / {spec['side']} PCB",32,weight=700),
       text(60,96,'MECHANICAL INTERFACE ONLY — NOT A PCB FABRICATION RELEASE',22,fill='#b23c34',weight=700),
       text(60,133,f"All dimensions mm · FR4 1.60 · Pogo mounted on {spec['pogo_face']} face · World XY / top view",20),
       '<path d="M60 158 H1340" stroke="#c8d2df"/>']
    pts=' '.join(f'{p(x,y)[0]},{p(x,y)[1]}' for x,y in spec['outline_mm'])
    v.append(f'<polygon points="{pts}" fill="#e8eef4" stroke="#1f3d57" stroke-width="3"/>')
    def circle(x,y,d,fill,stroke,width=1.5,dash=''):
        a,b=p(x,y); v.append(f'<circle cx="{a}" cy="{b}" r="{d*S/2}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    def rect(cx,cy,w,h,fill,stroke,dash='',radius=0):
        a,b=p(cx-w/2,cy+h/2);v.append(f'<rect x="{a}" y="{b}" width="{w*S}" height="{h*S}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1.6" stroke-dasharray="{dash}"/>')
    k=spec['recessed_ribs_reference'];a,b=k['x_range_mm']
    for y in k['centres_y_mm']:rect((a+b)/2,y,b-a,k['strip_width_mm'],'#e3e8eb','#80919a','5 4')
    for x,y in spec['mount_holes_mm']:
        circle(x,y,BACK_KEEPOUT_D,'#ead6e5','#a45397',1.5,'5 4');circle(x,y,HEAD_D,'none','#b96e8c',1.1,'2 3')
        if [x,y]==spec['slot_at_mm']:rect(x,y,4.2,3.2,'#fff','#b23c34',radius=1.6*S)
        else:circle(x,y,3.2,'#fff','#b23c34',1.8)
    for (x,y),r in zip(spec['pogo_centres_mm'],ch):
        rect(x,y,5,5,'none','#94a5b4','3 3');circle(x,y,2.64,'#e9c76d','#907022',1.6);circle(x,y,1,'#fff','#94613c',1.3)
        a,b=p(x,y+3.6);v.append(text(a,b,r['channel'],15,anchor='middle',weight=700))
    cx,cy=spec['connector_centre_mm'];rect(cx,cy,*CONN,'#d8eaf8','#2e77a0','6 4')
    a,b=p(cx,cy);v.append(text(a,b-3,'CONNECTOR',16,anchor='middle',weight=700));v.append(text(a,b+18,'ENVELOPE ONLY',13,anchor='middle'))
    # Explicit origin, orientation and datum dimensions.
    a,b=p(0,0);v.append(f'<path d="M{a-10} {b}h20 M{a} {b-10}v20" stroke="#263f53"/>')
    v.append(text(a+12,b+25,'(0,0)',15))
    def line_mm(x1,y1,x2,y2,color='#64788b'):
        a,b=p(x1,y1);c,d=p(x2,y2);v.append(f'<path d="M{a} {b}L{c} {d}" fill="none" stroke="{color}" stroke-width="1.3"/>')
    for x in (-45,45):line_mm(x,42,x,48)
    line_mm(-45,47,45,47)
    for x in (-45,45):line_mm(x-.7,46.3,x+.7,47.7)
    a,b=p(0,47.8);v.append(text(a,b,'90.00',18,anchor='middle',weight=700))
    line_mm(45,-22,51,-22);line_mm(45,42,51,42);line_mm(50,-22,50,42)
    for y in (-22,42):line_mm(49.3,y-.7,50.7,y+.7)
    a,b=p(51,26);v.append(text(a,b,'64.00',18,weight=700))
    for i,s in enumerate(['+Y = REAR','PCB wing: 35 × 16','Main body: 90 × 48','Outer extents:','X = -45 … +45','Y = -22 … +42']):v.append(text(65,270+i*29,s,19))
    for i,s in enumerate(['3 × Ø3.20', '1 × 4.20 × 3.20', 'Slot axis along X', 'Centres: X = ±40', 'Y = -17 and +20', 'Slot at (+40,-17)']):v.append(text(65,500+i*29,s,19))
    v.append('<path d="M145 764 H235 M145 764 V674" stroke="#263f53" stroke-width="2"/>')
    v.append(text(240,772,'+X',18));v.append(text(126,663,'+Y',18))
    for i,s in enumerate(['Pogo hole Ø1.00 ±0.05','Pogo pad Ø2.64 ref.','Contact square 5 × 5 ref.','Centres on 10 mm pitch']):v.append(text(1088,500+i*28,s,17))
    env='65 × 15 (14 contacts)' if spec['side']=='TOP' else '45 × 5 (5 contacts)'
    v.append(text(680,812,f'CONTACT ARRAY ENVELOPE: {env}',20,anchor='middle',weight=700))
    v.append('<path d="M60 840 H1340" stroke="#c8d2df"/>')
    notes=[('MAGENTA','Only4 mount lands touch PCB. No solder, components or exposed copper in these zones.'),
      ('','Magenta: mount keepout circles Ø12.00. Grey strips: ribs recessed3.00, not contact lands.'),
      ('','M3 pan-head envelope Ø5.50 is shown on pogo face; maintain clearance.'),
      ('BLUE','33.50 × 9.00 connector + mated plug projection envelope; height ≤18.00 from pogo face.'),
      ('','Connector part, footprint and physical pin numbering are not selected.'),
      ('COORDINATES','Both boards use the same world XY view. Upper pogo face is BOTTOM; lower is TOP.'),
      ('','Assign copper / parts to the correct face. Do not mirror the supplied XY coordinates manually.'),
      ('HANDOFF','CSV signal index is a logical channel ID, not a physical connector pin assignment.'),
      ('','Rear protrusion ≤2.00 including solder/leads;3.00 clearance leaves1.00 nominal spare gap.'),
      ('RELEASE','No circuit, tracks, Gerber, plated-hole process or connector footprint is supplied.'),
      ('','PCB design, manufacturing review and first-article dimensional / continuity checks are required.')]
    for i,(key,s) in enumerate(notes):
        yy=878+i*31;v.append(text(60,yy,key,16,fill='#415b70',weight=700));v.append(text(235,yy,s,18))
    v.append(text(60,1243,'Reference pogo: Harwin P70-2100045R · Ref. installed height 4.60 · acceptance 4.50–4.70 after measurement',17))
    v += ['</g>','</svg>'];path.write_text('\n'.join(v),encoding='utf-8');ET.parse(path)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    # Check the additional support geometry used for the mechanical contact keepouts.
    assert all(sp['mount_support_boss_diameter_mm']==10 and sp['mount_back_keepout_diameter_mm']==12 and sp['rear_clearance_mm']==3 for sp in SPECS)
    reports=[]; all_rows=[]
    for spec in SPECS:
        side=spec['side']; ch=[r for r in CHANNELS if r['side']==side]
        reports.append(verify(spec,ch))
        name=f"PCB_{'upper14' if side=='TOP' else 'lower5'}_mechanical_mm"
        make_dxf(spec,ch,OUT/(name+'.dxf'));make_svg(spec,ch,OUT/(name+'.svg'))
        for r in ch:
            all_rows.append({'PCB':side,'feature':r['channel'],'x_world_mm':r['x_world_mm'],'y_world_mm':r['y_world_mm'],
                'hole_diameter_mm':1.0,'slot_length_mm':'','slot_width_mm':'','reference_pad_diameter_mm':2.64,
                'pogo_face':spec['pogo_face'],'logical_signal_index':r['connector_signal_index'],
                'physical_connector_pin':'UNASSIGNED'})
        for i,(x,y) in enumerate(spec['mount_holes_mm'],1):
            slot=[x,y]==spec['slot_at_mm']
            all_rows.append({'PCB':side,'feature':'MOUNT'+str(i),'x_world_mm':x,'y_world_mm':y,
                'hole_diameter_mm':'' if slot else 3.2,'slot_length_mm':4.2 if slot else '',
                'slot_width_mm':3.2 if slot else '','reference_pad_diameter_mm':'','pogo_face':'',
                'logical_signal_index':'','physical_connector_pin':''})
    assert len(all_rows)==27 and sum(r['feature'].startswith(('T','B')) for r in all_rows)==19
    with (OUT/'mechanical_holes_and_channels.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(all_rows[0]));w.writeheader();w.writerows(all_rows)
    report={'checks_passed':True,'boards':reports,'total_electrodes':19,'total_mount_features':8,
        'supplemental_keepout_basis':{'mounting_support_boss_diameter_mm':BACK_BOSS_D,'mount_back_keepout_diameter_mm':BACK_KEEPOUT_D,'rib_setback_mm':3,'max_rear_protrusion_assumption_mm':2,'nominal_spare_gap_mm':1,'pogo_face_pan_head_diameter_mm':HEAD_D,
        'source':'build_pcb_clearance.py and independent saved-file clearance audit'},
        'scope':'Mechanical only. Not ready to order PCB fabrication. Physical connector pins unassigned.'}
    (OUT/'mechanical_interface_checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (OUT/'机械接口使用说明.txt').write_text('''T016 V4 / 5mm 上下独立 PCB：仅机械接口，不能直接下单制板

文件：
PCB_upper14_mechanical_mm.dxf / .svg：上方 14 通道板。
PCB_lower5_mechanical_mm.dxf / .svg：下方 5 通道板。
mechanical_holes_and_channels.csv：19 个顶针中心和 8 个板安装特征。
mechanical_interface_checks.json：程序检查结果。
interfaces.json：与 Blender 模型共用的机械参数。

1. 坐标及板面
两板均使用装配世界坐标 XY，从上往下看；+X 向右，+Y 为夹具后方。
上板 TOP 指其处于上方，不是顶针的安装铜层：上板顶针在 BOTTOM 面；下板顶针在 TOP 面。
导入布板软件时保持这些 XY 中心坐标，将顶针放在正确铜层。切换底面视图由软件处理，不要再次手动镜像坐标。

2. 图层含义
BOARD_OUTLINE：唯一 PCB 切割外形；单位 mm，板厚 1.60。
MOUNT_DRILL：3 个 Ø3.20 圆孔，1 个沿 X 的 4.20×3.20 长圆槽。槽中心 (+40,-17)。
POGO_DRILL：定位孔 Ø1.00，厂家尺寸公差 ±0.05；是否金属化以及工艺由最终 PCB 设计确认。
POGO_PAD_REF：厂家参考焊盘 Ø2.64，不能当作已完成的器件封装。
CONTACT_FACE_REF：5×5 电极面的参考投影，不是铜层、开窗或钻孔。
BACK_COMPONENT_KEEPOUT：四个安装孔背面Ø12禁布区（实际支承柱Ø10）；禁元件、焊点、残留引脚和裸铜。
RECESSED_RIB_REFERENCE：已退让3.00的筋，仅几何参考，不再与PCB接触。
其余背面突出物（焊点、残留引脚及元件合并）暂按≤2.00，保留1.00名义装配余量。实际更高或板翘曲需重算。
FRONT_SCREW_HEAD_REF：顶针所在一面的 M3 盘头参考包络 Ø5.50。
CONNECTOR_ENVELOPE：接头及配合插头合计 33.50×9.00 的平面包络，向顶针面伸出不超过 18.00。
它不是已选连接器的引脚、焊盘或外壳图。上板在后左、下板在后右。
CHANNEL_LABEL / NOTES：说明文字，不能导入制造层。

3. 电路交付边界
DXF 是几何交接图，包含互相重叠的参考图层。只把 BOARD_OUTLINE 用作板外形。
未提供原理图、走线、过孔、电气规则、连接器封装、制造钻孔文件或 Gerber。
CSV 的 logical_signal_index 是逻辑通道序号，不是已确定的排针针脚；接头实物方向和引脚编号需在电路设计中分配。
上板 14 路、下板 5 路；任何未使用触点不能未经电路设计擅自并地。
PCB 设计完成后仍须检查孔、焊盘、支承禁布、接头配合方向和线束净空，先做首件装配及通断验收。

4. 顶针参考
Harwin P70-2100045R，仅为本模型的机械接口参考。
名义安装工作高度 4.60；装配实测验收范围 4.50–4.70，需量测、调垫及首件验证。
厂家图：https://content.harwin.com/asset/b01de6db-fc49-44cc-a1c6-da4fa66d21c9/DRG-02623-Technical-Drawing-Datasheet-P70-210-pdf.pdf
厂家产品：https://www.harwin.com/products/P70-2100045R
''',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
