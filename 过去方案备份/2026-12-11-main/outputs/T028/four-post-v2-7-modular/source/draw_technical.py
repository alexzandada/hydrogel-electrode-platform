from pathlib import Path
import json,math,csv
import trimesh
O=Path(__file__).resolve().parents[1];P=json.loads((O/'design_parameters.json').read_text())
HEADER='<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="980" viewBox="0 0 1500 980"><defs><style>text{font-family:"PingFang SC","Heiti SC",Arial,sans-serif;fill:#17354a}.title{font-size:32px;font-weight:600}.sub{font-size:18px}.h{font-size:23px;font-weight:600}.p{font-size:19px}.s{font-size:16px}.dim{stroke:#46677d;stroke-width:1.5;fill:none}</style></defs><rect width="1500" height="980" fill="#f2f6f9"/>'
def text(x,y,t,cls='p',anchor='start'):
 t=t.replace('×',' x ').replace('Ø','直径').replace('±','+/-')
 return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{t}</text>'
def rect(x,y,w,h,fill,stroke='#72899b',extra=''):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" {extra}/>'
def circle(x,y,r,fill='white',stroke='#486b83'):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}"/>'
def loops(m,z):
 segs=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z]);g={}
 for a,b in segs:
  a,b=tuple(round(v,5) for v in a[:2]),tuple(round(v,5) for v in b[:2])
  if a==b:continue
  g.setdefault(a,set()).add(b);g.setdefault(b,set()).add(a)
 assert all(len(v)==2 for v in g.values())
 ans=[]
 while g:
  first=next(iter(g));last=first;line=[first]
  while g.get(last):
   nxt=g[last].pop();g[nxt].remove(last)
   if not g[last]:del g[last]
   last=nxt
   if last==first:
    if last in g and not g[last]:del g[last]
    break
   line.append(last)
  assert last==first;ans.append(line)
 return ans
def tray_sheet(profile):
 m=trimesh.load_mesh(O/'STL_mm'/profile['stl'],process=True);s=[HEADER,text(45,60,'V2.7 可换托片 '+profile['id'],'title'),text(45,98,'单位 mm | 沿用旧上14 / 下5电极板 | +Y 后侧出线，-Y 前侧取样','sub')]
 s +=[rect(35,130,860,790,'white','#d0dce5','rx="14"'),rect(920,130,545,790,'white','#d0dce5','rx="14"')]
 cx,cy,k=466,480,6.3
 def xy(x,y):return cx+k*x,cy-k*y
 def r(x,y,w,h,fill,stroke='#72899b',extra=''):
  xx,yy=xy(x,y+h);return rect(xx,yy,w*k,h*k,fill,stroke,extra)
 s.append(text(65,177,'实际 STL 水平剖面与电极投影','h'))
 s.append(r(-48,-35,96,70,'#f0f7f3','#b7cebe','stroke-dasharray="7 5"'))
 for z,color in [(1.52,'#c1d4e5'),(1.78,'#8cabc1'),(3.8,'#7188ad')]:
  paths=['M'+' L'.join(f'{a:.3f},{b:.3f}' for a,b in (xy(x,y) for x,y in line))+' Z' for line in loops(m,z)]
  s.append(f'<path d="{" ".join(paths)}" fill="{color}" fill-rule="evenodd" stroke="#56738d" stroke-width="1.2"/>')
 L,W,T=profile['sample_size'];s.append(r(-L/2,-W/2,L,W,'#a2e5df','#258e87','fill-opacity=".20" stroke-dasharray="5 4"'))
 for i,(x,y) in enumerate(P['electrodes']['upper_xy'],1):s.append(r(x-1,y-1,2,2,'none','#bb6b31','stroke-width="1.6"'))
 for i,(x,y) in enumerate(P['electrodes']['lower_xy'],1):s.append(r(x-1,y-1,2,2,'#d9ac62','#90632b'))
 s +=[text(cx,225,f'{L} × {W} 湿态样品','h','middle'),text(cx,760,'导柱中心距 106 × 52 | 外包络 118 × 62','p','middle'),text(cx,797,'橙色：上电极投影　金色：下电极露出','s','middle'),text(cx,838,'保持水平，直抬 7 后向前抽出 95','p','middle')]
 lines=['两种尺寸共用：','原 P01 / P02 / PCB / 五金','只更换 P04 整片托片','',f'定位内空 {profile["pocket"][0]} × {profile["pocket"][1]}','承托面厚 1.60，挡边高 0.35','耳座高 5.20；柱顶 Z34.20','左前 Ø5.1；右前 6.9 × 5.1','后两孔 Ø6.2；三点落座','',('新四角连桥：名义宽 4.0' if profile['id']=='75x50' else '本件与 V2.6 P04 字节相同'),('下螺钉让位 Ø8.0' if profile['id']=='75x50' else '下螺钉让位 Ø7.6'),'五孔上口 3.2，底口 4.6','窗口中心：X=-30,-15,0,15,30','Y=0；保持原电极位置','','托面比下电极低 0.40','湿态下垂和接触需首件实测']
 for i,t in enumerate(lines):s.append(text(948,185+i*37,t,'h' if i in [0,3] else 'p'))
 s.append('</svg>');(O/'docs'/('托片_'+profile['id']+'.svg')).write_text('\n'.join(s))
for profile in P['tray_profiles']:tray_sheet(profile)
s=[HEADER,text(45,60,'V2.7 旧电极板共用接口','title'),text(45,98,'两种水凝胶使用同一套旧阵列；75×50不采用云端方案B展开布局','sub')]
for idx,side in enumerate(['upper','lower']):
 cx,cy,k=390+idx*720,430,5.6
 def xy(x,y):return cx+k*x,cy-k*y
 def r(x,y,w,h,fill,stroke,extra=''):
  xx,yy=xy(x,y+h);return rect(xx,yy,w*k,h*k,fill,stroke,extra)
 s +=[rect(35+idx*720,135,690,750,'white','#d0dce5','rx="14"'),text(cx,183,'上板 / 14电极' if side=='upper' else '下板 / 5电极','h','middle'),r(-48,-35,96,70,'#edf5ef','#3c7c65'),r(-37.5,-25,75,50,'none','#248f89','stroke-dasharray="6 4"'),r(-37.5,-12.5,75,25,'none','#6a72b8','stroke-dasharray="3 3"')]
 for x,y in P['pcb_holes'][side+'_centers']:
  a,b=xy(x,y);s +=[circle(a,b,4*k,'none','#98a4ad'),circle(a,b,1.6*k)]
 for i,(x,y) in enumerate(P['electrodes'][side+'_xy'],1):
  s.append(r(x-1,y-1,2,2,'#d6a765','#9e6d28'));a,b=xy(x,y);s.append(text(a,b-13,('T' if side=='upper' else 'B')+f'{i:02}','s','middle'))
 s +=[text(cx,683,'PCB 96 × 70；机械参考板厚 2.00','p','middle'),text(cx,720,'孔距 76 × 46' if side=='upper' else '孔距 84 × 58','p','middle'),text(cx,758,'青框 75×50；紫框 75×25','p','middle'),text(cx,796,'编号为空间标识，需对照原电气映射','s','middle')]
s +=[text(45,931,'当前EDA主孔有 +0.254 Y 偏移、叠层约1.6：采用移板与0.4垫片场景核对，不改电气文件。','p'),'</svg>'];(O/'docs/旧PCB共用与电极布局.svg').write_text('\n'.join(s))
# Portable, millimetre-based DXF interfaces. They are mechanical references only.
import ezdxf
for side in ['upper','lower']:
 d=ezdxf.new('R2010');d.units=4;ms=d.modelspace()
 for name,col in [('BOARD_OUTLINE',3),('MOUNT_HOLES',1),('ELECTRODE_REFERENCE',2),('KEEP_OUT_REFERENCE',8),('NOTE',7)]:d.layers.new(name,dxfattribs={'color':col})
 ms.add_lwpolyline([(-48,-35),(48,-35),(48,35),(-48,35)],close=True,dxfattribs={'layer':'BOARD_OUTLINE'})
 for x,y in P['pcb_holes'][side+'_centers']:
  ms.add_circle((x,y),1.6,dxfattribs={'layer':'MOUNT_HOLES'});ms.add_circle((x,y),4,dxfattribs={'layer':'KEEP_OUT_REFERENCE'})
 for x,y in P['electrodes'][side+'_xy']:ms.add_lwpolyline([(x-1,y-1),(x+1,y-1),(x+1,y+1),(x-1,y+1)],close=True,dxfattribs={'layer':'ELECTRODE_REFERENCE'})
 ms.add_text('NOMINAL LEGACY MECHANICAL REFERENCE ONLY - NOT GERBER',dxfattribs={'height':2,'insert':(-48,-42),'layer':'NOTE'})
 d.saveas(O/'PCB_mechanical_only'/(side+'_legacy_nominal_mm.dxf'))
rows=[]
for side in ['upper','lower']:
 for i,(x,y) in enumerate(P['electrodes'][side+'_xy'],1):rows.append([side,('T' if side=='upper' else 'B')+f'{i:02}',x,y,2,2,'spatial label only; verify electrical mapping'])
with (O/'PCB_mechanical_only/electrode_positions_mm.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['side','spatial_id','x_mm','y_mm','face_x_mm','face_y_mm','mapping_status']);w.writerows(rows)
# Optional rasterization; native SVG remains editable when Cairo is unavailable.
try:
 import cairosvg
 for f in (O/'docs').glob('*.svg'):cairosvg.svg2png(url=str(f),write_to=str(O/'images'/(f.stem+'.png')))
 print('SVG_PNG_DXF_COMPLETE')
except (ImportError,OSError) as e:print('SVG_DXF_COMPLETE; RASTER_PENDING',str(e))
