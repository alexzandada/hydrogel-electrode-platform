from pathlib import Path
import csv,json,html,shutil
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,PageBreak,Image,Flowable,Spacer
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage
O=Path(__file__).resolve().parent.parent
pdfmetrics.registerFont(TTFont('CN','/System/Library/Fonts/STHeiti Light.ttc',subfontIndex=0));pdfmetrics.registerFont(TTFont('CB','/System/Library/Fonts/STHeiti Medium.ttc',subfontIndex=0));pdfmetrics.registerFontFamily('CN',normal='CN',bold='CB')
W,H=A4;CW=W-80;INK=colors.HexColor('#17313B');TEAL=colors.HexColor('#217B7D');PALE=colors.HexColor('#EEF5F5');LINE=colors.HexColor('#CAD8DB')
S={k:ParagraphStyle(k,fontName=font,fontSize=sz,leading=lead,textColor=color,spaceAfter=space,wordWrap='CJK') for k,font,sz,lead,color,space in [('title','CB',23,30,INK,8),('sub','CN',11,17,TEAL,8),('h','CB',12,18,INK,6),('b','CN',9.3,14.4,INK,6),('small','CN',8,12,INK,5),('cell','CN',8.2,12.2,INK,0),('head','CB',8.5,13,colors.white,0)]}
def p(t,s='b'):return Paragraph(t,S[s])
def table(headers,rows,widths):
 t=Table([[p(html.escape(str(v)),'head') for v in headers]]+[[p(html.escape(str(v)),'cell') for v in r] for r in rows],colWidths=widths,repeatRows=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),INK),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('GRID',(0,0),(-1,-1),.35,LINE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE])]))
 return t
def img(fn,w,h):
 iw,ih=PILImage.open(O/fn).size;k=min(w/iw,h/ih);return Image(str(O/fn),iw*k,ih*k,hAlign='CENTER')
def footer(c,d):
 c.setStrokeColor(LINE);c.line(40,35,W-40,35);c.setFont('CN',8);c.setFillColor(TEAL);c.drawString(40,23,'水凝胶夹具 V3 | 最新结构 / 打印与装配');c.drawRightString(W-40,23,str(d.page))
printrows=[('P01','底座及下PCB干腔','1','170×112×24'),('P02','下5电极载板','1','160×100×6.6'),('P03','上14电极载板','1','160×100×6'),('P04','上移动干腔及承压板','1','170×112×14.25'),('P05','中央M6固定横梁','1','170×40×16'),('P06','圆孔导向套，装左侧','1','18×30×23'),('P07','X向放松导向套，装右侧','1','18×30×23'),('P08','默认6mm间隙限位块','3','Ø14×12.10'),('P09','M6手拧旋钮','1','约32×28.92×13')]
bom=[('精磨光轴 Ø8×100 mm','2','两根导向杆；不使用螺纹杆导向'),('Ø8顶丝式定位轴环','6','外径≤16、高8；顶丝朝外窗；每杆3只'),('M6×50球头螺杆＋摆动压脚','1套','GN632.1-M6-50 + GN631-15-4,5；或尺寸一致经核验替代'),('M6六角金属螺母','3','横梁1；旋钮内2颗直接并紧；厚5、对边10'),('M3×20沉头螺钉','8','上下电极板各4；配M3螺母8颗'),('M3×10盘头螺钉','8','上下PCB各4；配M3螺母8颗'),('M3×10沉头螺钉','4','两导向套各2；配M3螺母4颗'),('5×5×2 mm电极块','19','上14、下5；材料依实验；实际厚度先测'),('Harwin P70-2100045R 顶针','19','上14、下5；参考型号不可任意换高度'),('自制1.6 mm FR4 PCB','2','上、下独立；本包只有机械接口图，电路仍需设计'),('20位连接器＋配套线束','2套','上14路/下5路独立；33.5×9×18内包络，型号未定'),('结构胶＋非腐蚀中性RTV','少量','结构胶防顶出，RTV封边；先做基材/凝胶相容性试验'),('小扎带、绝缘垫片/薄垫片','按需','线束应力释放及校准；不能让拉力传到顶针/PCB')]
with (O/'采购清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['采购件','数量','接口与要求']);w.writerows(bom)
with (O/'只打印这些_默认6mm.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['文件前缀','打印物品','数量','包围尺寸mm']);w.writerows(printrows)
class Map(Flowable):
 def __init__(self):super().__init__();self.width=CW;self.height=125
 def draw(self):
  c=self.canv
  for title,cx,top in [('上板 2×7 = 14路',125,True),('下板 1×5 = 5路',387,False)]:
   c.setFillColor(INK);c.setFont('CB',10);c.drawCentredString(cx,109,title)
   c.setFillColor(PALE);c.setStrokeColor(LINE);c.roundRect(cx-112,28,224,67,3,fill=1,stroke=1)
   xy=[(x,y) for y in (-5,5) for x in range(-30,31,10)] if top else [(x,0) for x in range(-20,21,10)]
   for i,(x,y) in enumerate(xy,1):
    xx=cx+x*2.8;yy=61+y*3;c.setFillColor(TEAL);c.rect(xx-6,yy-6,12,12,fill=1,stroke=0);c.setFillColor(INK);c.setFont('CN',6.5);c.drawCentredString(xx,yy-16,('T' if top else 'B')+f'{i:02d}')
   c.setFont('CN',7.5);c.setFillColor(TEAL);c.drawCentredString(cx,12,'统一为装配俯视坐标，下方 FRONT / Y−')
class Stops(Flowable):
 def __init__(self):super().__init__();self.width=CW;self.height=115
 def draw(self):
  c=self.canv;cx=125;cy=51;s=1
  pts=[(cx-53,cy-32),(cx+53,cy-32),(cx,cy+40)];c.setFillColor(PALE);c.setStrokeColor(TEAL);pa=c.beginPath();pa.moveTo(*pts[0]);pa.lineTo(*pts[1]);pa.lineTo(*pts[2]);pa.close();c.drawPath(pa,fill=1,stroke=1)
  c.setFillColor(TEAL)
  for x,y in pts:c.circle(x,y,6,fill=1,stroke=0)
  c.setFillColor(INK);c.circle(cx,cy,3,fill=1,stroke=0);c.setFont('CN',8);c.drawCentredString(cx,101,'三点限位围住中央施力点')
  c.setFont('CN',9);c.drawString(255,91,'限位块高度 H = g + 6.10 mm');c.drawString(255,71,'上、下电极各凸出 0.05 mm');c.drawString(255,51,'下限位基座低于下湿面 6.00 mm');c.drawString(255,31,'g=6 → 三块 H=12.10 mm');c.drawString(255,11,'最终间隙以电极接触面实测为准')
# Page1
story=[p('水凝胶夹具 · V3','title'),p('双导向柱 + 中央 M6 摆动压脚 + 三点等高限位','sub'),p('依据你补充的最后定稿重新建模。上14、下5电极通过各自背面的顶针PCB引出；电极接触面由硬槽底定位，顶针只承担电连接。')]
story += [img('preview_V3_assembly.png',CW,330),p('主体170×112 mm；默认接触间隙6 mm。图中文字、金属、PCB、线束及胶体都是参考物，不在打印STL里。','small')]
story += [table(['最新要求','模型中的实现'],[('避免四角分别调节','1颗中央M6螺杆，配可摆动压脚，隔离旋转扭矩'),('上下移动与定位','Ø8双光轴；左圆孔套、右X向放松套，降低装配卡滞'),('最终平行与间距','工作区外3只限位块；中央施力点在支承三角形内部'),('电极与接线','上2×7、下1×5；2块独立PCB、19只背面顶针')],[130,CW-130]),p('交付范围','h'),p('这是可制作和校准的机械首件。已提供Blender装配、分件STL及PCB机械接口；没有完成驱动/采集电路与制板Gerber，也没有实际打印和湿态实验验证。不能称为打印后直接上电的成品。')]
# Page2
story += [PageBreak(),p('到底打印哪些','title'),p('默认6 mm间隙：基础文件夹9种STL，共11件。P08打印3只，其余各1只。','sub'),table(['编号','打印件','数量','尺寸 mm'],printrows,[40,230,40,CW-310]),p('按需要选厚度','h'),p('要换成g=1–10 mm，选择“02_choose_one_stop_height”里相应规格，打印3只并替换全部P08。6 mm规格已放在基础文件夹。不能混用高度，也不要叠限位块。限位块物理高度是g+6.10 mm，不等于胶体厚度。'),p('选配件','h'),p('A02试配片建议先打印，用来试电极座、顶针过孔、导向孔及限位孔；不等于顶针预压验收。A01主控板扎带托板可选，放在夹具后方≥50 mm且离开溢液路径；只示意65×40 mm板，不适配所有板卡。'),p('切片与摆放','h'),p('STL单位为mm，已经摆正，按文件原方向平放。P01/P04腔体朝上；P02/P03电极槽朝上；P05螺母口朝上；P06/P07法兰贴床；P09封闭面贴床。装配时P03、P04及导向套翻面。不要把Blender总装整体导出打印。'),p('建议PETG，层高0.20 mm，6圈壁、至少6层顶底；主体≥70%填充，载板/承压板/横梁≥80%，孔柱及螺母座局部实心。三只限位同一批打印，层高0.10 mm、100%填充。按当前方向不需要外部支撑；横向小开口需检查切片桥接。'),p('打印尺寸不能直接当作实验精度。必须消除翘曲，测量电极凸出量与三只限位高度；如达不到要求，研磨或在独立接触面使用实测绝缘薄垫片校准。','small')]
# Page3
story += [PageBreak(),p('需要购买的零件','title'),p('统一使用M3紧固件；中央M6、光轴和轴环是非打印承力件。','sub'),table(['采购件','数量','规格 / 用途'],bom,[151,35,CW-186]),p('已核对的标准接口','h'),p('顶针：<link href="https://www.harwin.com/products/P70-2100045R" color="#217B7D">Harwin P70-2100045R</link>；<link href="https://content.harwin.com/asset/b01de6db-fc49-44cc-a1c6-da4fa66d21c9/DRG-02623-Technical-Drawing-Datasheet-P70-210-pdf.pdf" color="#217B7D">官方尺寸图</link>。螺杆：<link href="https://www.ganternorm.com/de/produkte/3.2-Befestigen-Positionieren-Nivellieren-mit-Halteseilen-Schraub-Klemm-und-Auflageelementen/Druckstuecke/GN-632.1-Gewindestifte-Stahl-mit-Kugelzapfen-fuer-Druckstuecke" color="#217B7D">GN632.1</link>，配<link href="https://www.ganternorm.com/en/products/3.2-Mounting-Positioning-Leveling-with-Retaining-Cables-Screws-Clamping-and-Supporting-Elements/Thrust-pads/GN-631-Thrust-Pads-Plastic-for-Standard-Parts-with-Ball-Point" color="#217B7D">GN631压脚</link>。替代件必须逐项核尺寸；不能任换长80 mm螺杆或普通调平脚。','small')]
# Page4
story += [PageBreak(),p('电极、顶针与PCB','title'),p('阵列尺寸已按5 mm电极、5 mm边缘间隔重新核算。上阵列65×15 mm，下阵列45×5 mm。','sub'),Map(),p('1  电极高度由刚性座控制','h'),p('当前设计5×5×2.00 mm电极，槽5.30×5.30、深1.95 mm，接触面名义凸出0.05 mm。先测每枚实际厚度；不能把2.10 mm深槽当作齐平。电极背面外圈直接靠槽底，槽底不堆胶。上14枚、下5枚分别校到同一平面。'),p('采用周边结构粘接防止顶针把电极推出，再用非腐蚀中性RTV封边。槽角设胶键储胶位；不得堵住中央Ø2.4 mm顶针通道，或污染电极接触面/背面接点。PCB移开后完成粘接及固化。此处不是无胶卡扣，更换单电极要去胶重封；可直接更换整块载板。'),p('2  顶针装配高度必须测量','h'),p('PCB针安装面到电极背面的名义距离4.60 mm，验收控制在4.50–4.70 mm。厂家允许工作高度4.20–4.70 mm；4.50 mm时弹力0.68±0.24 N，不能把0.92 N当作所有压缩位置的最大力。更换型号必须重算尺寸和力。'),p('PCB针面到载板湿面6.55 mm，PCB厚1.60 mm。针定位尾从针面向背面延伸2.00 mm，因此穿过1.60 mm板后约露0.40 mm；背腔保留4 mm空间。PCB背面有实心支柱和支承条，顶针弹力由这些支承传递，不能靠悬空薄板承受。','small'),p('3  独立PCB与后方线束','h'),p('上PCB后左伸出连接翼，下PCB后右伸出；互相避让，最小1 mm间隙时也不让连接器撞到对侧PCB。接口包络33.5×9×18 mm包含插头；尚未选具体连接器焊盘。PCB安装孔先试配，不可强扳FR4；必要时只修非基准孔并复核针位。两束线从后方分别引出并留服务余量、应力释放，不能夹在限位或压板之间。'),p('PCB_mechanical_only包含外形、孔位、支承禁布区、针位和机械DXF/SVG；全部统一用装配俯视XY坐标。上板针面是BOTTOM，下板是TOP，不能直接把上板图当作焊接侧镜像。四个背面支柱Ø10、上三条/下两条支承带均须无器件/焊点；针面M3盘头包络Ø5.5须避让。'),p('每块20位连接器只先规定逻辑信号序号：上1–14为T01–T14，下1–5为B01–B05；其余NC。物理针号/朝向由最终PCB定义；下5路不自动并地。本包无原理图、驱动/采集板或Gerber。','small')]
# Page5
story += [PageBreak(),p('装配、校准与使用','title'),p('三点限位负责最终高度；双导向负责运动，中央螺杆只轻压到位。','sub'),Stops()]
steps=[('1  先做电极模块','试配片通过后，粘接19枚电极并校共面；完全固化再装顶针PCB。先由干侧外开孔放入PCB固定螺母（临时胶带留住），再装M3×10盘头螺钉，实测每针4.50–4.70 mm工作高度，必要时在PCB支承处用等厚绝缘垫片校准。'),('2  固定底座和导向杆','从底座顶面放入两只底轴环，插入Ø8×100杆至底部盲孔。轴环位于Z16–24，侧窗锁紧；下载板随后封住轴环上方。装下PCB与下载板，M3×20沉头螺钉固定。'),('3  装上移动模块与横梁','将两只导向套装到上承压壳，左圆孔右放松孔；装上PCB及上载板。沿两杆装入整个上模块，再装横梁下轴环、横梁、上轴环。横梁底Z76、顶Z92；每根杆两侧轴环夹紧横梁。'),('4  安装中央调节件','横梁固定前由底部装M6螺母，座位Z77–82；先穿入M6×50球头螺杆并卡合配套压脚。顶端两颗M6螺母直接并紧后收入打印旋钮；少量胶只防旋钮轴向脱落，不承受压紧力。'),('5  换限位并检查间距','三只限位穿过下载板Ø14.4孔，底面落在底座承压柱上。三只必须同规格、实测等高；不放胶体，检查工作区多点电极面间距及共面度。校准垫块不能被定位边挡住或压在RTV上。'),('6  日常开合','回退螺杆后手动抬起上模块，最大装料接触间隙约14 mm；压脚不会自动拉起上板。放胶体后缓慢旋下，三点全部接触即停，仅轻微预紧。第60帧分解图超出了允许行程，只是装配示意。')]
for a,b in steps:story += [p(a,'h'),p(b)]
story += [p('首件验收，不用肉眼代替测量','h'),p('工作区共面/平行初始目标0.05–0.10 mm；1 mm薄胶可能需要更严。确认三点同时接触、板件不明显挠曲。实测单针最大作用力并验粘接推出裕量（首件建议≥2倍，非厂家保证），再做覆盖实验时长的浸泡/防渗及19路导通稳定性检查。完整清单见“首件验收.md”。没有实物验证，不能给出可靠性或受压力的实测保证。','small')]
doc=SimpleDocTemplate(str(O/'V3_打印采购装配指南.pdf'),pagesize=A4,leftMargin=40,rightMargin=40,topMargin=34,bottomMargin=44,title='水凝胶夹具V3 打印采购装配指南',author='Hydrogel fixture')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print('GUIDE_CREATED')
