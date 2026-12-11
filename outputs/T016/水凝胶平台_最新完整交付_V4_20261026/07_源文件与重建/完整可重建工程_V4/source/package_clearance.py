"""Chinese V4 engineering note, clearance illustration and manufacturing packs."""
from pathlib import Path
import json,hashlib,zipfile,re,csv
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
font=lambda s:ImageFont.truetype('/Library/Fonts/Arial Unicode.ttf',s)
ink='#183446';muted='#52697a';bg='#f1f5f8';orange='#ab5115'
audit=json.loads((ROOT/'QA_recheck/pcb_rear_clearance_audit.json').read_text())
geo=json.loads((ROOT/'QA_recheck/independent_geometry_qa_5mm.json').read_text())
access=json.loads((ROOT/'QA_recheck/independent_access_qa_5mm.json').read_text())
delivery=json.loads((ROOT/'QA_recheck/delivery_audit.json').read_text())
assert audit['status']=='PASS' and geo['status']=='PASS_GEOMETRY' and access['status']=='PASS_FINITE_SAMPLING' and delivery['status']=='PASS'
note=f'''# PCB背面焊点避空修改 / T016 V4

2026-10-26（Asia/Shanghai），用户指出PCB背面的焊点、残留引脚可能凸出，本轮已修改上下壳体并更新完整Blender和打印件。旧版V1/V2/V3保留，未提交或推送GitHub。

## 检查结论与修改

旧版不是PCB整面贴壳：已有空腔，但下方2条、上方3条支承筋的顶面直接接触PCB背面。原先要求这些条带禁布元件/焊点；一旦实际焊点或残留引脚进入条带，就可能顶住、使PCB坐歪或改变顶针预压。

新版保留每块PCB四个安装孔处的Ø10 mm支承柱，**将其他支承筋向壳底退让3.00 mm**。PCB平面、1.6 mm板厚、电极位置和顶针高度保持原值：PCB至电极背面名义4.60 mm。不是用垫片把整个PCB抬高。

| 项目 | 本轮设计值 | 解释 |
|---|---:|---|
| PCB背面到退让筋面的距离 | 3.00 mm | 安装柱区域除外 |
| 焊点、残留引脚及低矮元件的背面总突出上限 | 暂按2.00 mm | 设计假设，尚未测量实物；按最高点计，不是各自再加2 mm |
| 余留装配间隙 | 1.00 mm名义值 | 3.00−2.00；打印误差、板翘曲和加载挠度会消耗这部分余量 |
| 四个安装孔背面禁布直径 | Ø12 mm | 实际支承柱Ø10；此区域不得有凸出焊点、引脚、元件或裸铜 |
| PCB安装位置、顶针工作高度 | 不变 / 4.60 mm | 与电极座尺寸链一致，不新增垫高件 |

背面3 mm是避空空间，不能据此放3 mm高的元件。装配前量测焊后PCB最高突出，确认≤2 mm；若更高或板翘曲明显，应继续扩大局部避空并重查尺寸链。不要靠拧紧螺钉把焊点压平，也不要在现有安装柱上随意加垫片改变PCB位置。

本版只有四个安装孔处接触支承PCB，长条筋不再直接承托。1.6 mm FR4在顶针弹力下的挠度尚未实测，首件需检查加载后的工作高度、共面及19路接触；若挠度过大，应与PCB设计一起增设专用禁焊支承点或安装孔，不能让新增支承顶在焊点上。

## 打开与制作

- [完整机械总装_PCB焊点避空.blend](完整机械总装_PCB焊点避空.blend)：默认整机，新增场景05_PCB_REAR_CLEARANCE_背面避空。场景01第1/60帧为装配/分解；场景03保留样品框装拆。
- [PCB焊点避空示意.png](PCB焊点避空示意.png)：Blender分解观察＋名义截面尺寸。分解场景将PCB提起20 mm，只为看清背面，不代表装配间隙。
- **需要重新打印P01底座、P04上移动壳体，各1件**。其他18种STL（包括样品框、载板、限位与试配片）与上一轮V3字节一致。
- 打印总量仍为10种/12件主体，另建议A02试配片1件；采购五金数量不变，不新增垫柱、螺钉或垫片。
- 完整资料见[清单与使用说明.md](清单与使用说明.md)；更新后的PCB机械图与禁布信息在[PCB_mechanical_only/](PCB_mechanical_only/)，仍不含电路或Gerber。

## 本轮验证

- 完整背面3 mm体积包络：排除四个明确的Ø12安装禁布区后，上下壳均无超过0.003 mm³阈值的干涉。
- {audit['grid_sample_count']}个背面射线采样，最小PCB到筋面间隙3.00 mm，扣除假定2 mm突出后剩1.00 mm；32个安装柱接触采样保持原位。
- 19个假设焊点包络（背面突出2 mm）不与壳体相交；所有未修改的原总装网格及装配位置指纹一致。
- 1/6/10 mm工作间距及14 mm装料位置，共{sum(c['checks_count'] for c in geo['cases'].values())}组实体配对通过；{access['sample_count']}项可达性采样与{delivery['check_count']}项保存/STL读回通过。20个STL闭合、正体积、毫米单位、落床；独立打印Blender为13件网格。

证据：[背面避空专项](QA_recheck/pcb_rear_clearance_audit.json)、[整机几何](QA_recheck/independent_geometry_qa_5mm.json)、[保存与STL](QA_recheck/delivery_audit.json)。通过的是CAD名义检查，未完成实物打印、受力/蠕变、PCB挠曲、焊接工艺、防渗或电气验收。

型号依据：[Harwin P70-2100045R官方资料](https://www.harwin.com/products/P70-2100045R)列出2.00 mm定位尾长度。尾针实际超出板背的长度与板厚、焊接有关；本轮2 mm背面总突出是额外的装配设计假设，不把厂家尾长直接当作焊点高度。

## 可重建性

inputs/v3_complete_before_clearance.blend保留上一轮输入。Blender5.x运行source/build_pcb_clearance.py，随后运行source/audit_pcb_clearance.py、independent_geometry_qa_5mm.py、independent_access_qa_5mm.py和audit_delivery.py；Python3运行source/make_pcb_interfaces.py，最后用Python+Pillow运行source/package_clearance.py。各检查读取保存文件，不保存审计临时对象。
'''
(ROOT/'焊点避空修改说明.md').write_text(note)

# Refresh the complete BOM entry, preserving quantities and existing part links.
guide=(ROOT/'清单与使用说明.md').read_text()
guide=guide.replace('完整机械模型、采购与打印清单 / T016 V3','完整机械模型、采购与打印清单 / T016 V4焊点避空')
guide=guide.replace('完整机械总装_含样品框.blend','完整机械总装_PCB焊点避空.blend')
guide=guide.replace('四个场景','五个场景')
if '| 05_PCB_REAR_CLEARANCE_' not in guide:
    guide=guide.replace('| 04_BUY_PARTS_采购件示意 | B01–B16采购示例，与下方清单对应；小件放大，非制造模型 |','| 04_BUY_PARTS_采购件示意 | B01–B16采购示例，与下方清单对应；小件放大，非制造模型 |\n| 05_PCB_REAR_CLEARANCE_背面避空 | 上下PCB背面分解检查；PCB提起20mm仅用于观察 |')
if '**本轮更新：' not in guide:
    guide=guide.replace('## 打开完整模型','**本轮更新：P01/P04背面支承筋退让3 mm，暂按突出物≤2 mm保留1 mm名义余量；四个安装孔背面Ø12禁焊区。详见[焊点避空修改说明](焊点避空修改说明.md)。PCB位置、顶针高度、五金数量和其他打印件保持。**\n\n## 打开完整模型',1)
guide=guide.replace('若已打印T016 V1：只需要替换P02，增加P10；其他8种基础STL相同。','若已打印T016 V3：本轮只替换P01/P04，各1件。若来自T016 V1，还需替换P02并增加P10。')
guide=guide.replace('其余主体零件和默认限位尺寸保留','其余主体零件和默认限位尺寸保留')
guide=re.sub(r'V3对完整总装的顶点.*?原49份旧V3保留。',f'本轮修改P01/P04内部支承筋，其余18种STL与V3相同，PCB及其余总装网格/位置指纹相同。重新完成背面避空{audit["check_count"]}项专项与{audit["grid_sample_count"]}个射线采样、6336组整机配对、456项可达性及131项保存/STL读回。检查证据见QA_recheck/。原49份旧V3保留。',guide,flags=re.S)
guide=guide.replace('## 文件来源与重建', '## V3来源与V4重建')
pos=guide.find('几何源自T014架构提交')
if pos!=-1:guide=guide[:pos]+'几何源自T014架构和T016 V3；本轮重建入口、保留输入及验证方法详见[焊点避空修改说明](焊点避空修改说明.md)。\n\n本轮文件仅在Mac本地生成，未提交、推送或创建PR。\n'
guide=guide.replace('完整总装与分解示意.png','完整总装与分解示意_V3外观参考.png')
(ROOT/'清单与使用说明.md').write_text(guide)
p=ROOT/'完整总装与分解示意.png'
if p.exists():p.rename(ROOT/'完整总装与分解示意_V3外观参考.png')
for filename in ['打印与装配说明.md','打印包_先读.md']:
    p=ROOT/filename;t=p.read_text()
    t=t.replace('hydrogel_5mm_frame_v2.blend','完整机械总装_PCB焊点避空.blend').replace('printable_parts_only_frame_v2.blend','仅打印件.blend').replace('sample_frame_showcase.blend','完整机械总装_PCB焊点避空.blend的场景03')
    t=t.replace('可拆样品框版 / T016 V2','可拆样品框与PCB避空版 / T016 V4')
    t=t.replace('如果已制作V1，本版需要**替换P02、增加P10**；其余主体零件和默认限位尺寸保留。V1文件未被覆盖。','如果已制作T016 V3，本轮只需替换P01/P04；来自T016 V1还需替换P02并增加P10。所有旧版保留。')
    t=t.replace('若已做T016 V1，只换P02、加P10','若已做T016 V3，只换P01/P04；若来自V1，还需换P02、加P10')
    if '## 文件重建' in t:t=t.split('## 文件重建')[0]+'## 文件重建\n\n本轮使用source/build_pcb_clearance.py及保留的V3输入，具体顺序见焊点避空修改说明.md；不运行历史V2重建脚本。\n'
    if not t.startswith('> V4'):t='> V4更新：P01/P04背面筋已退让3mm；按焊点/引脚总突出≤2mm留1mm名义余量。四个安装孔背面Ø12禁焊，PCB不垫高。应使用本目录新版P01/P04；首件量测板翘曲与加载挠度。\n\n'+t
    p.write_text(t)

# Render-composite and dimensioned, generic local section (not an actual solder shape).
im=Image.new('RGB',(2200,1900),bg);d=ImageDraw.Draw(im)
d.text((55,30),'PCB背面焊点避空 · 已修改上下壳体',font=font(56),fill=ink)
d.text((60,110),'PCB位置保持；支承筋退让3 mm ＝ 暂定突出物2 mm ＋ 名义装配余量1 mm',font=font(31),fill=muted)
render=Image.open(ROOT/'PCB背面避空_Blender.png').convert('RGBA');render.thumbnail((2070,910),Image.Resampling.LANCZOS)
im.paste(render,((2200-render.width)//2,175),render)
d.text((65,1040),'左上：下PCB与底座；右下：上PCB与翻面上壳。PCB提起20 mm只为观察，非实际装配间隙。',font=font(28),fill=muted)
def arrow(x,y0,y1,label,side='right',color=muted):
    d.line((x,y0,x,y1),fill=color,width=3)
    d.polygon([(x,y0),(x-7,y0+12),(x+7,y0+12)],fill=color);d.polygon([(x,y1),(x-7,y1-12),(x+7,y1-12)],fill=color)
    textx=x+16 if side=='right' else x-115
    d.text((textx,(y0+y1)/2-17),label,font=font(28),fill=color)
for i in range(2):
    x=55+i*1075
    d.rounded_rectangle((x,1110,x+1020,1720),radius=20,fill='white')
    title='原：焊点若进入贴板筋区域，可能顶住' if i==0 else '新：筋面后退，给焊点留出空间'
    d.text((x+28,1140),title,font=font(34),fill=ink)
    d.rectangle((x+50,1260,x+910,1340),fill='#74b39d')
    d.text((x+62,1273),'PCB（平面位置不变）',font=font(30),fill='#143c31')
    rib_y=1340 if i==0 else 1505
    d.rectangle((x+300,rib_y,x+610,1635),fill='#788c98')
    d.rectangle((x+50,1560,x+910,1635),fill='#788c98')
    d.polygon([(x+405,1340),(x+505,1340),(x+485,1450),(x+425,1450)],fill='#e48b78',outline='#b44a35')
    d.text((x+70,1662),'局部截面示意，安装柱不在本截面内',font=font(27),fill=muted)
    if i==0:
        d.text((x+65,1380),'焊点/引脚',font=font(29),fill='#b44a35');d.line((x+220,1410,x+412,1410),fill='#b44a35',width=3)
        d.text((x+640,1430),'贴板支承筋',font=font(29),fill=muted)
    else:
        arrow(x+660,1340,1505,'3 mm')
        arrow(x+290,1340,1450,'2 mm','left',orange)
        arrow(x+840,1450,1505,'1 mm',color='#1d765d')
        d.line((x+510,1450,x+840,1450),fill='#1d765d',width=2)
        d.text((x+640,1530),'退让后的筋面',font=font(25),fill='white')
d.text((65,1760),'只有四个安装孔处仍支承PCB；背面Ø12 mm范围禁焊点、引脚、元件和裸铜。',font=font(31),fill=ink)
d.text((65,1815),'2 mm为待实测的设计上限；还需检查焊后最高点、板翘曲和顶针加载后的挠度。',font=font(29),fill=muted)
im.save(ROOT/'PCB焊点避空示意.png')

# Refresh print sheet using the two new actual mesh thumbnails.
parts=json.loads((ROOT/'validation_report.json').read_text())['parts']
basic=sorted((p for p in parts if '/01_basic/' in p['file']),key=lambda p:p['file']);coupon=next(p for p in parts if 'A02' in p['file'])
def dims(p):return ' × '.join(f'{v:.2f}'.rstrip('0').rstrip('.') for v in p['bbox_mm'])
im=Image.new('RGB',(2100,2520),bg);d=ImageDraw.Draw(im)
d.text((60,35),'V4焊点避空版 · 3D打印件',font=font(54),fill=ink)
d.text((65,110),'主体10种，共12件；本轮只更新P01/P04，其余零件与V3相同',font=font(29),fill=muted)
for i,p in enumerate(basic+[coupon]):
    x=50+i%3*675;y=180+i//3*550;code=Path(p['file']).name[:3]
    d.rounded_rectangle((x,y,x+650,y+525),radius=18,fill='white')
    thumb=Image.open(ROOT/'part_previews'/Path(p['file']).with_suffix('.png').name).convert('RGBA');thumb.thumbnail((630,375),Image.Resampling.LANCZOS);im.paste(thumb,(x+(650-thumb.width)//2,y+5+(375-thumb.height)//2),thumb)
    title=code+'  '+p['role'];d.text((x+22,y+386),title,font=font(26 if len(title)>23 else 29),fill=ink)
    d.text((x+22,y+435),f"打印 {p['qty']} 件  |  {dims(p)} mm",font=font(25),fill=muted)
    if code in ['P01','P04']:d.text((x+22,y+480),'本轮更新：背面筋退让3 mm',font=font(24),fill=orange)
    if code=='P08':d.text((x+22,y+480),'三只实测等高，成组使用',font=font(24),fill=orange)
x=1400;y=1830;d.rounded_rectangle((x,y,x+650,y+525),radius=18,fill='#e2edf2')
d.text((x+28,y+38),'已打印上一版？',font=font(38),fill=ink)
for j,t in enumerate(['只需重打P01、P04各1件','不新增垫高件或五金','PCB与顶针高度保持原值','其他间距限位：仅选一档','每档3只，全部替换P08','STL单位mm，导入100%']):d.text((x+28,y+124+j*55),t,font=font(28),fill=muted)
d.text((65,2415),'另建议先打印A02试配片1件；孔轴配合、共面及背面突出高度需首件量测。',font=font(28),fill=muted)
d.text((65,2465),'本包为CAD试制文件，未完成受力、湿态或电气验收。',font=font(27),fill=muted)
im.save(ROOT/'打印件示意图.png')

# Inventory quantities unchanged; update machine-readable print notes.
with (ROOT/'print_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['file','role','quantity','bbox_mm','notes'])
    for p in parts:w.writerow([p['file'],p['role'],p['qty'],dims(p),p['notes']])
summary={'status':'PASS','rear_checks':audit['check_count'],'rear_ray_samples':audit['grid_sample_count'],'pair_checks':sum(c['checks_count'] for c in geo['cases'].values()),'access_samples':access['sample_count'],'delivery_checks':delivery['check_count'],'physical_verified':False}
(ROOT/'QA_recheck/summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
(ROOT/'验证摘要.md').write_text('# V4验证摘要\n\n'+json.dumps(summary,ensure_ascii=False,indent=2)+'\n\n详见焊点避空修改说明.md及QA_recheck/。CAD通过未替代PCB受力/挠曲、材料/胶接、密封或电气验收。\n')
# Verify eighteen untouched STL files against the retained previous delivery.
baseline=json.loads((ROOT/'inputs/v3_stl_sha256.json').read_text());changed=[]
for p in (ROOT/'STL_mm').rglob('*.stl'):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=baseline[str(p.relative_to(ROOT))]:changed.append(p.name)
assert set(changed)=={'P01_base_lower_dry_housing.stl','P04_upper_moving_dry_housing.stl'},changed
(ROOT/'QA_recheck/stl_changes.json').write_text(json.dumps({'changed':changed,'unchanged_count':18},indent=2))
def eligible(p):return p.is_file() and p.suffix not in ['.zip','.blend1','.log'] and p.name!='SHA256SUMS.json' and '__pycache__' not in p.parts
files=sorted(p for p in ROOT.rglob('*') if eligible(p))
h={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};(ROOT/'SHA256SUMS.json').write_text(json.dumps(h,ensure_ascii=False,indent=2))
with zipfile.ZipFile(ROOT/'完整模型与清单_V4焊点避空.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in files+[ROOT/'SHA256SUMS.json']:z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(ROOT/'仅3D打印_V4焊点避空.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in (ROOT/'STL_mm').rglob('*.stl'):z.write(p,p.relative_to(ROOT))
    for name in ['打印包_先读.md','焊点避空修改说明.md','打印件示意图.png','PCB焊点避空示意.png','只打印这些_默认6mm.csv','先打试配片.csv','其他间距限位_每档三只.csv']:z.write(ROOT/name,name)
with zipfile.ZipFile(ROOT/'只需重打_P01和P04.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in ['P01_base_lower_dry_housing.stl','P04_upper_moving_dry_housing.stl']:z.write(ROOT/'STL_mm/01_basic'/name,name)
    for name in ['焊点避空修改说明.md','PCB焊点避空示意.png']:z.write(ROOT/name,name)
for p in ROOT.glob('*.zip'):
    with zipfile.ZipFile(p) as z:assert z.testzip() is None
print('V4_PACKAGED',summary,'hashed files',len(h),flush=True)
