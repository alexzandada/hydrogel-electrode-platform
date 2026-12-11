from pathlib import Path
import json
O=Path(__file__).resolve().parents[1]
p=json.loads((O/'design_parameters.json').read_text())
svg=['''<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="890" viewBox="0 0 1320 890">
<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0L8,4L0,8Z" fill="#225a75"/></marker></defs>
<style>text{font-family:"PingFang SC","Arial",sans-serif;fill:#16354b} .p{font-size:17px}.label{font-weight:600;font-size:20px}.s{font-size:15px}.hdr{font-size:29px;font-weight:bold}.dim{stroke:#225a75;stroke-width:1.5;fill:none}.axis{stroke:#657988;stroke-width:1;stroke-dasharray:5 5;fill:none}</style>
<rect width="1320" height="890" fill="#f5f8fa"/><rect x="36" y="124" width="620" height="663" rx="16" fill="#fff" stroke="#cfdae1"/><rect x="676" y="124" width="608" height="663" rx="16" fill="#fff" stroke="#cfdae1"/>
<text class="hdr" x="38" y="57">四螺杆平台 V2.6 · XH 弯插接口布局</text><text class="p" x="40" y="91">单位：mm　｜　整机坐标，+Y 为后侧，PCB 后缘 Y=35　｜　电极面之间名义间隙 1</text>
<text class="label" x="64" y="163">俯视 · PCB / 托板共用坐标</text><text class="label" x="704" y="163">侧视 · 后开口中心剖示意</text>
''']
S=3.4;cx=345;cy=458
def xy(x,y):return (cx+S*x,cy-S*y)
def poly(pts,attr):
 svg.append('<polygon points="'+' '.join(f'{a:g},{b:g}' for a,b in (xy(x,y) for x,y in pts))+'" '+attr+'/>')
def rect(x,y,w,h,attr):
 a,b=xy(x,y+h);svg.append(f'<rect x="{a:g}" y="{b:g}" width="{w*S:g}" height="{h*S:g}" {attr}/>')
poly([(-75,-55),(75,-55),(75,55),(36,55),(36,25),(-36,25),(-36,55),(-75,55)],'fill="#dde8ee" stroke="#7596a8" stroke-width="2"')
rect(-41,-16,82,32,'rx="6" fill="white" stroke="#90a8b4" stroke-dasharray="4 4"')
rect(-48,-35,96,70,'fill="#c7e0d1" fill-opacity=".7" stroke="#418267" stroke-width="2"')
for x,y in p['rod_xy']:
 a,b=xy(x,y);svg.append(f'<circle cx="{a:g}" cy="{b:g}" r="11.22" fill="white" stroke="#395f74" stroke-width="2"/>')
for key,color in [('upper_centers','#b65f2d'),('lower_centers','#286997')]:
 for x,y in p['pcb_holes'][key]:
  a,b=xy(x,y);svg.append(f'<circle cx="{a:g}" cy="{b:g}" r="5.44" fill="white" stroke="{color}" stroke-width="2"/>')
for x,y in p['slots']['centers']:rect(x-4,y-1.6,8,3.2,'rx="2" fill="#7498ab"')
svg.append(f'<path d="M{cx-170},{cy}h340 M{cx},{cy-164}v328" class="axis"/>')
for x,w,c,l,d in [(-20,18,'#276ab3','A · 上5P',0),(13,28,'#b45724','B · 上9P',0),(0,18,'#8050a1','C · 下5P',1)]:
 rect(x-w/2,24,w,20,f'fill="{c}" fill-opacity="{.09 if d else .25}" stroke="{c}" stroke-width="2" '+('stroke-dasharray="5 3"' if d else ''))
 a,b=xy(x,29.25);svg.append(f'<circle cx="{a:g}" cy="{b:g}" r="3.5" fill="{c}"/>')
 yy=220 if d else 206
 svg.append(f'<text class="s" x="{a:g}" y="{yy}" text-anchor="middle" style="fill:{c}">{l}</text><path d="M{a:g},{yy+8}V{xy(x,45)[1]:g}" stroke="{c}" fill="none"/>')
svg.extend(['<text x="90" y="690" class="p">针脚行中心：A(-20,29.25)　B(13,29.25)　C(0,29.25)</text>','<text x="90" y="724" class="p">U 口 72 宽，从 Y=25 起；两耳各 2 个绑带槽</text>','<text x="90" y="758" class="p">固定孔：橙色为上板，蓝色为下板；紫虚线为下接口</text>'])
def side_rect(y,z,w,h,attr):
 a=748+(y+20)*4.4;b=555-(z+h)*5.2;svg.append(f'<rect x="{a:g}" y="{b:g}" width="{w*4.4:g}" height="{h*5.2:g}" {attr}/>')
def side_arrow(y0,z,y1):
 a=748+(y0+20)*4.4;b=555-z*5.2;c=748+(y1+20)*4.4
 svg.append(f'<path d="M{a:g},{b:g}H{c:g}" class="dim" marker-end="url(#arr)"/>')
for z in [0,55]:side_rect(-20,z,45,6,'fill="#a8c0cd" stroke="#7596a8"')
for z in [26,33]:side_rect(-20,z,55,2,'fill="#68a98d" stroke="#418267"')
for z in [28,31]:side_rect(-9,z,5,2,'fill="#d1a557"')
side_rect(-11,30,13,1,'fill="#6dcbd6"')
side_rect(24,35,20,7,'fill="#f3eddc" stroke="#977f54"')
side_rect(24,19,20,7,'fill="#f3eddc" stroke="#977f54"')
for z in [38.5,22.5]:side_arrow(44,z,69)
svg.extend(['<path d="M990,220v344" class="axis"/>','<text x="983" y="568" class="s">Y=35</text>','<text x="1072" y="349" class="p">沿 +Y 拔出</text>','<text x="1072" y="431" class="p">沿 +Y 拔出</text>','<text x="704" y="617" class="p">上下 PCB 背面净高各 20，由 M3 铜柱确定</text>','<text x="704" y="651" class="p">壳体按外高 10 留位；下板插座在 PCB 下方</text>','<text x="704" y="685" class="p">PCB 电极侧焊脚＋锡凸高 ≤1.8</text>','<text x="704" y="719" class="p">换样开到约 9；上板绑带必须随托板升降</text>','<text x="704" y="753" class="p">机身后缘建议再留约 50 的布线、插拔空间</text>','<text x="38" y="840" class="p">此图用于机械布置，不是焊盘图。接口焊孔、定位柱、Pin 1 和卡扣位置以实物及厂家封装图为准。</text>','</svg>'])
(O/'docs/接口布置.svg').write_text('\n'.join(svg))
