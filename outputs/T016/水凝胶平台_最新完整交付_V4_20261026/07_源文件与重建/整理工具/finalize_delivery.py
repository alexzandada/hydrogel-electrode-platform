"""Build a self-contained, classified V4 provisional delivery without CAD edits."""
from pathlib import Path
import json,csv,hashlib,shutil,re,os,zipfile
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'v4_pcb_clearance'
DEST=ROOT/'水凝胶平台_最新完整交付_V4_20261026'
def write(p,t):
    p=DEST/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t,encoding='utf-8')
def dims(p):return ' × '.join(f'{n:.2f}'.rstrip('0').rstrip('.') for n in p['bbox_mm'])
buy=json.loads((SOURCE/'采购清单.json').read_text())
parts=json.loads((SOURCE/'validation_report.json').read_text())['parts']
basic=sorted([p for p in parts if '/01_basic/' in p['file']],key=lambda p:p['file'])
assert len(basic)==10 and sum(p['qty'] for p in basic)==12 and len(buy)==16
print_table='\n'.join(f"| {Path(p['file']).name[:3]} | {p['role']} | {p['qty']} | {dims(p)} | [{Path(p['file']).name}](01_默认6mm_必打10种12件/{Path(p['file']).name}) |" for p in basic)
buy_table=lambda rows:'\n'.join(f"| {p['id']} | {p['name']} | {p['quantity']} | {p['spec']} | {p['status']}；{p['note']} |" for p in rows)
ready=[p for p in buy if p['status'] in ['尺寸已定','参考型号']]
pending=[p for p in buy if p not in ready]
write(Path('02_需要打印/打印清单.md'),f'''# V4暂用方案：需要打印的零件

默认电极接触间距6 mm。**主体10种、共12件；P08需3只，其余各1只。** STL单位mm，导入100%。图中颜色只用于辨认。

| 编号 | 零件 | 数量 | 外包络mm | 独立STL |
|---|---|---:|---|---|
{print_table}

![打印件示意](打印件示意图.png)

## 试配片与限位选配

- 建议先打印[试配片A02](02_试配片_建议先打1件/A02_5mm_fit_coupon.stl)1件，60×30×9 mm；不计入12件主体。核对真实5 mm电极、8 mm光轴与孔槽配合。
- [其他间距限位](03_其他间距限位_按需选一档/)有9种STL，仅按需选一档，每档打印3只并全部替换P08。高度H=g+9.10 mm；默认g6对应15.10 mm。不能混档、叠放或把9档全部算作必打印。
- [仅打印件_V4.blend](仅打印件_V4.blend)含12件主体＋1件试配片，共13个网格。目录摆位跨多个打印床，不能整场景一次切片。

V4包含P02定位槽、P10可拆框及P01/P04焊点避空。若已制作前一版T016 V3，只需重打P01/P04各1件。首次制作须按本清单完整配齐。P01导入切片后应为170×112×24 mm。

打印参数按实际设备/耗材校准。孔轴配合、共面、0.05 mm电极凸出、焊点突出及加载挠度仍需首件测量。采购件不打印，见[采购清单](../03_需要购买或定制/采购清单.md)。
''')
write(Path('03_需要购买或定制/采购清单.md'),f'''# V4暂用方案：需要购买或定制的零件

一台装配净用量，共16类；未计备品。型号/尺寸来自当前V4机械设计，替代件必须核对实际包络。

## 按规格核对选购

| 编号 | 名称 | 数量 | 规格/参考型号 | 状态及用途 |
|---|---|---|---|---|
{buy_table(ready)}

## 待确认后采购或定制

| 编号 | 名称 | 数量 | 规格/参考型号 | 待定内容及用途 |
|---|---|---|---|---|
{buy_table(pending)}

![采购件示意](采购件示意图.png)

PCB只有[机械接口图](../04_PCB机械接口_非制板文件/)，没有可下单的Gerber；连接器占位外形不是已选型号。电极材料、胶种仍待确认。B16数量与垫片厚度按首件确定，不在PCB安装柱上随意垫高改变顶针预压。

数量核对：M3螺钉8＋8＋4＝20颗，配M3螺母20颗；M6螺母3颗；电极和顶针各19件，上14/下5保持独立。

辅助准备（不计入B01–B16机械BOM）：收液容器/接液盘1件，按实验台及开放排液位置选配，当前未设计专用托盘；打印耗材、测量/装配/焊接工具按现有设备准备。

厂商型号核对记录及原V4完整资料保存在[工程资料区](../07_源文件与重建/完整可重建工程_V4/清单与使用说明.md)。
''')
write(Path('04_PCB机械接口_非制板文件/先读.md'),'''# PCB仅机械接口，不能直接下单制板

上下FR4板各1块、厚1.6 mm，上14路、下5路独立。DXF/SVG是板框、孔位和禁布参考，未包含原理图、布线、Gerber或已选连接器封装。

PCB背面除四安装孔处外，筋面退让3 mm；暂按焊点、残留引脚及低矮元件合计突出≤2 mm留1 mm名义余量。安装孔背面Ø12范围禁焊点、引脚、元件和裸铜（实际支承柱Ø10）。PCB安装平面不移动。

- [上14路机械图](PCB_upper14_mechanical_mm.svg)
- [下5路机械图](PCB_lower5_mechanical_mm.svg)
- [机械接口原说明](机械接口使用说明.txt)
- [机械参数](interfaces.json)

最终电气设计须核对板面、孔位、背面突出和连接器针表；首件检查板翘曲、受力挠度和顶针4.60 mm名义安装高度。
''')
write(Path('05_装配说明与示意/装配与首件检查.md'),'''# V4暂用方案：装配与首件检查

本版已整合可拆样品框和PCB背面焊点避空。先用实物验证，再制作整台。

1. 先打A02试配片，实测电极5×5×5 mm、光轴Ø8与实际打印孔槽。槽口名义5.3×5.3、深4.95，电极工作面名义凸出0.05 mm；不能仅靠打印层高认定共面合格。
2. 电极硬落座，按确定的材料/工艺做侧边结构粘接和连续封边；PCB应在胶固化与尺寸复测后安装。上14、下5各路保持独立。
3. PCB背面只在四个安装孔处接触支承。其余筋面已退3 mm；焊点/残留引脚总突出暂按≤2 mm，留1 mm名义余量。安装孔背面Ø12禁布；不要强拧螺钉把焊点压平，也不要用垫片随意改变PCB位置。必须检查焊后高度、板翘曲及顶针力下挠度。
4. 装上下PCB、载板、两根导杆、导向套、三点限位、横梁及M6螺杆/摆动压脚。默认P08三只均为15.10 mm，实测等高后成组使用，对应6 mm接触间距；只轻预紧至三点贴合。
5. P10样品框嵌入P02深1.2 mm定位槽；后右削角防反装，前缺口对排液通道。外框80×30×1.8、内口76×26，适配名义75×25样品。框为低边定位和换样辅助，不夹紧软材料全高。
6. 实测上下工作面间距/共面、19路接触及顶针工作高度。回退螺杆后手抬上模块，名义装料开口约14 mm；分解动画不是实际允许行程。检查渗漏、粘接保持和线束应力释放。

![PCB背面避空](PCB焊点避空示意.png)

![样品框装拆](样品框装拆展示.png)

CAD名义检查已通过，未替代实物打印、受力、焊接、防渗、材料相容性或电气验收。原始工程完整技术说明保存在[07工程资料区](../07_源文件与重建/完整可重建工程_V4/焊点避空修改说明.md)。
''')
write(Path('06_参数与验证/先读.md'),'''# V4参数与验证证据

本区保存原V4参数和检查报告，记录中的文件路径沿用原工程结构，可在07/完整可重建工程_V4下找到；当前按用途整理的制造文件在01/02。

- [设计参数](design_parameters.json)
- [制造网格报告](validation_report.json)
- [检查汇总](验证报告/summary.json)
- [PCB背面专项](验证报告/pcb_rear_clearance_audit.json)：214项、2228点射线采样。
- [整机干涉](验证报告/independent_geometry_qa_5mm.json)：6336组配对。
- [可达性](验证报告/independent_access_qa_5mm.json)：456项采样。
- [保存与STL读回](验证报告/delivery_audit.json)：131项。

本次整理没有改变制造几何。原始报告与来源校验一起保留；本次文件/数量/路径/哈希检查记录在文件夹根目录。
''')
write(Path('07_源文件与重建/先读.md'),'''# 可重建工程与来源

`完整可重建工程_V4/`保留V4全部103份原始交付文件及原相对目录，按原SHA256清单逐项校验。模型和STL在主目录01/02有相同字节的工作副本，便于直接打开/打印。

工程的inputs/含V3历史Blender输入，仅用于重建V4，不能作为最新制作文件。旧版外观参考及历史文本只保留在本工程资料区；最新总装/分解图在05。个别原文仍提到旧采购CSV名，当前采购以03/采购清单.md为准。

重建时进入本区`完整可重建工程_V4/`，按其`焊点避空修改说明.md`运行source/build_pcb_clearance.py及独立检查脚本，勿在分类后的主目录直接运行原源脚本。原脚本和输入未改，需Blender5.x；打包/图文脚本另需Python和Pillow。

整理工具源保存在本区`整理工具/`供追溯，依赖整理前工作区布局，不能直接在本区运行；机械模型重建使用上面的完整V4工程。本次只复制、分类和补清单，不重做机械几何。

原工程文档“未提交/未上传”的字样记录其生成时的历史状态；最新GitHub发布状态以文件夹最外层的暂用方案说明及对应PR为准。
''')
write(Path('00_先读与总清单.md'),'''# 水凝胶平台 V4：最新完整交付（暂用方案）

整理日期：2026-10-26。版本包含5 mm电极、可拆样品框、PCB背面焊点避空。本文件夹可单独复制使用；所有最新制造入口均在01/02，采购在03。

| 文件夹 | 内容 | 先打开 |
|---|---|---|
| 01_完整Blender模型 | 完整整机，5个场景 | [完整机械总装_V4.blend](01_完整Blender模型/完整机械总装_V4.blend) |
| 02_需要打印 | 主体10种12件、试配片1件、9档选配限位、独立打印Blender | [打印清单](02_需要打印/打印清单.md) |
| 03_需要购买或定制 | B01–B16数量、规格、采购状态、示意图 | [采购清单](03_需要购买或定制/采购清单.md) |
| 04_PCB机械接口_非制板文件 | 板框、孔位、背面禁布与机械参数 | [接口说明](04_PCB机械接口_非制板文件/先读.md) |
| 05_装配说明与示意 | 最新V4总装/分解、样品框、焊点避空 | [装配与首件检查](05_装配说明与示意/装配与首件检查.md) |
| 06_参数与验证 | 参数、制造网格、完整验证报告 | [验证入口](06_参数与验证/先读.md) |
| 07_源文件与重建 | 保留原目录的完整V4工程、源脚本、历史输入 | [重建说明](07_源文件与重建/先读.md) |

**需要打印：** P01–P10共10种、12件；P08限位块3只，其余各1只。建议另先打A02试配片1件。其他9档限位只按需选一档，每档3只替换P08，不必全部打印。STL单位mm，切片导入100%。

**需要购买或定制：** 光轴2根、轴环6只、M6球头螺杆和摆动压脚各1、M6螺母3；M3沉头22mm螺钉8、盘头10mm螺钉8、沉头10mm螺钉4、M3螺母20；电极19块、顶针19颗；上下PCB各1块、独立连接器与线束2套；结构胶/中性密封胶及扎带/垫片按需。完整规格见03。

**暂用方案的待定项：** 电极材料、PCB电气与Gerber、连接器型号/针表、胶种尚未定型，不能按占位外形直接下单。当前PCB只有机械接口。

**V4避空：** P01/P04背面支承筋退让3 mm，按焊点/引脚总突出暂定≤2 mm留1 mm名义余量；四安装孔背面Ø12禁焊区。PCB安装平面和顶针4.60 mm名义高度不变。若已打印T016 V3，仅需更新P01/P04各1件。

Blender场景01第1帧整机、第60帧分解；02打印件；03样品框第1/35/70帧；04采购件；05 PCB背面分解观察。分解用于展示，不是操作行程。

CAD通过未替代实物验收，尤其要实测焊点最高点、板翘曲和顶针加载后的挠度。来源、哈希与本次整理检查见根目录“文件索引与校验.json”“整理检查.json”。
''')

# Existing CSVs are local working copies: replace stale STL paths after classification.
folders={'01_basic':'01_默认6mm_必打10种12件','03_optional':'02_试配片_建议先打1件','02_choose_one_stop_height':'03_其他间距限位_按需选一档'}
for name in ['只打印这些_默认6mm.csv','先打试配片.csv','其他间距限位_每档三只.csv']:
    with (SOURCE/name).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))
    for row in rows:
        for i,cell in enumerate(row):
            for old,new in folders.items():cell=cell.replace('STL_mm/'+old+'/',new+'/')
            row[i]=cell
    with (DEST/'02_需要打印'/name).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)

# Copy organizer sources for provenance; the original V4 engineering snapshot is unmodified.
for p in Path(__file__).parent.glob('*.py'):
    shutil.copy2(p,DEST/'07_源文件与重建/整理工具'/p.name)

# Audit exact manufacturing/purchase provenance and every main Markdown link.
checks=[]
def check(name,condition):
    checks.append({'name':name,'passed':bool(condition)})
    assert condition,name
original=json.loads((SOURCE/'SHA256SUMS.json').read_text())
snapshot=DEST/'07_源文件与重建/完整可重建工程_V4'
for name,h in original.items():check('Original V4 snapshot '+name,hashlib.sha256((snapshot/name).read_bytes()).hexdigest()==h)
check('Complete native identical to V4', (DEST/'01_完整Blender模型/完整机械总装_V4.blend').read_bytes()==(SOURCE/'完整机械总装_PCB焊点避空.blend').read_bytes())
check('Print-only native identical to V4',(DEST/'02_需要打印/仅打印件_V4.blend').read_bytes()==(SOURCE/'仅打印件.blend').read_bytes())
for old,new in folders.items():
    for p in (SOURCE/'STL_mm'/old).glob('*.stl'):check('Current STL '+p.name,(DEST/'02_需要打印'/new/p.name).read_bytes()==p.read_bytes())
check('Print10 unique /12 pieces',len(basic)==10 and sum(p['qty'] for p in basic)==12)
check('20 STL files total',len(list((DEST/'02_需要打印').rglob('*.stl')))==20)
check('Purchase16 groups',len(buy)==16)
for p in DEST.rglob('*.md'):
    if snapshot in p.parents:continue
    for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',p.read_text()):
        if target.startswith(('http:','https:','#')):continue
        check('Link '+str(p.relative_to(DEST))+' -> '+target,(p.parent/target.split('#')[0]).exists())
for name in ['整机总装_V4.png','整机分解_V4.png']:check('Latest V4 render '+name,(DEST/'05_装配说明与示意'/name).exists())
write(Path('整理检查.json'),json.dumps({'status':'PASS','source_version':'T016 V4 PCB rear clearance','geometry_changed':False,'snapshot_original_files_verified':len(original),'check_count':len(checks),'checks':checks,'provisional':True},ensure_ascii=False,indent=2))
def deliverable(p):return p.is_file() and p.name not in ['.DS_Store','Thumbs.db','Desktop.ini'] and '__pycache__' not in p.parts
files=sorted(p for p in DEST.rglob('*') if deliverable(p) and p.name!='文件索引与校验.json')
write(Path('文件索引与校验.json'),json.dumps({'version':'T016 V4 / 暂用方案','file_count_excluding_this_index':len(files),'files':[{'path':str(p.relative_to(DEST)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]},ensure_ascii=False,indent=2))
archive=DEST.with_suffix('.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in DEST.rglob('*'):
        if deliverable(p):z.write(p,Path(DEST.name)/p.relative_to(DEST))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('DELIVERY_READY',DEST.resolve(),'checks',len(checks),'files',len(files)+1,'zipMB',round(archive.stat().st_size/1024/1024,2),flush=True)
