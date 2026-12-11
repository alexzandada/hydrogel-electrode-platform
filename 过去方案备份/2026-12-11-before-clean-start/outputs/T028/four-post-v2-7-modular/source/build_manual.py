# -*- coding: utf-8 -*-
from pathlib import Path
import os,json,csv
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.colors import HexColor,white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
O=Path(__file__).resolve().parents[1]
font_path=os.environ.get('CJK_FONT_PATH','/System/Library/Fonts/STHeiti Light.ttc')
if Path(font_path).exists():pdfmetrics.registerFont(TTFont('CJK',font_path,subfontIndex=0))
else:
 from reportlab.pdfbase.cidfonts import UnicodeCIDFont
 pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'));font_path=None
F='CJK' if font_path else 'STSong-Light'
INK=HexColor('#18364b');MUTED=HexColor('#516878');BLUE=HexColor('#e9f1f6');LINE=HexColor('#ccd9e1')
def norm(s):return str(s).replace('×',' x ').replace('Ø','直径').replace('±','+/-').replace('³','3').replace('–','-').replace('—','-')
def lines(t,size,width):
 out=[]
 for p in norm(t).split('\n'):
  line=''
  for ch in p:
   if line and pdfmetrics.stringWidth(line+ch,F,size)>width:out.append(line);line=ch
   else:line+=ch
  out.append(line)
 return out
W,H=A4;M=42;c=canvas.Canvas(str(O/'装配与使用手册.pdf'),pagesize=A4);c.setTitle('水凝胶平台 V2.7 装配与使用手册');c.setAuthor('Hydrogel electrode platform')
def page(n,title,sub=''):
 c.setFillColor(INK);c.setFont(F,21);c.drawString(M,H-52,norm(title))
 c.setFont(F,9);c.setFillColor(MUTED);c.drawString(M,H-73,norm(sub))
 c.setStrokeColor(LINE);c.line(M,H-86,W-M,H-86)
 c.setFont(F,8);c.drawString(M,24,'V2.7 | 75x25 / 75x50 | '+norm('本地CAD试装交付'));c.drawRightString(W-M,24,f'{n} / 5')
 return H-110
def para(t,y,size=10.5,leading=17,color=INK):
 c.setFont(F,size);c.setFillColor(color)
 for line in lines(t,size,W-2*M):c.drawString(M,y,line);y-=leading
 return y-8
def heading(t,y):c.setFont(F,13);c.setFillColor(INK);c.drawString(M,y,norm(t));return y-24
def image_fit(path,x,y,w,h):
 im=ImageReader(str(path));iw,ih=im.getSize();k=min(w/iw,h/ih);ww,hh=iw*k,ih*k;c.drawImage(im,x+(w-ww)/2,y-hh,width=ww,height=hh,mask='auto');return y-hh

def table(rows,y,widths,size=9.5):
 for ri,row in enumerate(rows):
  ll=[lines(t,size,w-14) for t,w in zip(row,widths)];rh=max(len(q) for q in ll)*15+14
  assert y-rh>42,('table overflow',y,rh)
  x=M
  c.setFillColor(BLUE if ri==0 else (white if ri%2 else HexColor('#f6f8fa')));c.rect(M,y-rh,sum(widths),rh,fill=1,stroke=0)
  c.setFillColor(INK);c.setFont(F,size)
  for q,w in zip(ll,widths):
   for k,t in enumerate(q):c.drawString(x+7,y-18-k*15,t)
   x+=w
  c.setStrokeColor(LINE);c.line(M,y-rh,W-M,y-rh);y-=rh
 return y-18
R=json.loads((O/'checks/independent_checks.json').read_text())
y=page(1,'V2.7 最小改动版兼容旧电极板','75 x 25 x 1 mm 和 75 x 50 x 1 mm | 原V2.6机架与PCB优先复用')
y=para('保留原上14/下5电极阵列。切换尺寸只更换P04整片托片；已有V2.6整机且实物接口相符，新增打印75x50宽托片即可。',y)
y=image_fit(O/'images/01_assembly_75x50.png',M,y,W-2*M,340)-18
y=table([['样品','托片定位区','共用部分'],['75 x 25 x 1','76 x 26，原V2.6 P04','原上下PCB、P01/P02、P06、五金'],['75 x 50 x 1','76 x 51，新宽P04','同一套旧PCB，不需换电极板']],y,[105,155,W-2*M-260])
y=para('75x50仍使用中间62x17 mm阵列。螺孔未改：上76x46、下84x58；后续仍有改孔空间，孔位未冻结。两种板厚场景分开标注，先测实板再装配。',y,10)
assert y>42;c.showPage()
y=page(2,'打印选择与两种托片','STL单位mm，100%导入；只打印STL_mm内文件')
y=image_fit(O/'images/07_interchange_trays.png',M,y,W-2*M,270)-20
y=table([['对象','需要打印什么'],['已有完整V2.6、2.0 mm板','新P04_WIDE一片；原75x25 P04及其余零件沿用'],['PCB实测1.6 mm','另备8片实测0.40 mm绝缘垫片；模型P07为试配件'],['首次打印整机','P01、P02、P04_WIDE、P04_COMPACT各1，P06共8；P03/P05按需']],y,[140,W-2*M-140])
y=heading('打印与首件检查',y)
y=para('PETG。托板可从0.4喷嘴、0.20层高、5圈壁、6层顶底、35-45%填充开始；P04/P05/P06可从0.10层高、实心开始。P04不随意增厚，以免改变电极露高。',y)
y=para('检查平底翘曲、四肩落座、导向孔连续成壁、沉头座平整。新连桥名义宽4 mm，接耳处局部交叠约3 mm；前右长孔内侧约0.8 mm，必须首件核查。',y)
y=para('P07厚0.4的打印件不保证实际厚度。优先使用测厚一致的绝缘垫片，八处同厚；2.0 mm板不装。',y)
assert y>42;c.showPage()
y=page(3,'装配与切换步骤','先无胶、无电试装，再测湿样接触')
steps=[('1 测量旧件','量PCB板厚、电极焊后凸高、螺钉与P06最高点、铜柱长度和脚杯有效牙长。先确认选用2.0参考或1.6加垫片场景。'),('2 安装托板与铜柱','原P01/P02各安装4根M3x20铜柱，外侧用M3x10沉头螺钉。上孔距76x46、下孔距84x58，不互换。'),('3 安装脚杯','P01每杆上下各用平垫及普通M6螺母夹紧。先调四脚稳定；原模型有效牙约88，商品M6x100不是100 mm有效牙长。'),('4 安装PCB','样品侧P06锥口朝样品，平底贴板；M3x10穿入铜柱。1.6板的0.4垫片放PCB背面铜柱端，P06位置不变。'),('5 安装上托板','高型M6调节螺母宽端朝下，再平垫、P02、平垫、薄锁紧螺母。用多点量片/转移基准确认平行；气泡水平仪只粗调。'),('6 走线和落托片','三接头朝+Y，标明UP-5、UP-9、LOW-5。上板线留自由弯曲段。托片水平落在三肩，第四低0.20防顶起。'),('7 轻调湿样接触','确认五窗口不顶电极/焊角，所有座和螺钉低于最低电极面。按实测湿厚逐步轻调，逐排确认接触并记录形变。')]
for title,body in steps:y=heading(title,y);y=para(body,y,10.2,16)
y=heading('切换尺寸',y)
y=para('均匀开到约9 mm → 保持水平直抬7 mm → 向前(-Y)抽出95 mm → 换另一托片 → 逆向装回。四柱未脱离前不侧拉。每次重查接触，不能只记螺母圈数。',y,10.2,16)
assert y>42;c.showPage()
y=page(4,'板厚补偿与小余量检查','参考电极凸高2.0 mm；实际值变化必须重算')
y=table([['高度位置Z','2.0 mm PCB','1.6 mm PCB + 0.4垫片'],['下板','26-28','26.4-28；垫片26-26.4'],['下电极/样品','28-30 / 30-31','工作面高度保持一致'],['上电极/上板','31-33 / 33-35','31-33 / 33-34.6'],['上板背面垫片','不装','34.6-35；铜柱仍35-55']],y,[125,160,W-2*M-285])
y=heading('当前EDA安装主孔偏移',y)
y=para('原生工程的安装主孔相对元件原点Y+0.254。若实板一致，将PCB整体向-Y移0.254，使钻孔对齐原铜柱；电极和接头同步移动。模型06单独表示。窄托片窗口考虑偏移0.254与托片Y偏0.20后，名义余量约0.146，焊角仍须试套。',y)
y=heading('以下名义余量均小于或接近1 mm',y)
y=table([['位置','名义值','装配含义'],['旧上P06到宽样品顶部','0.30','检查实际座/头和电极共面，勿过压'],['托片释放 / 耳到上PCB','0.80 / 0.80','先水平抬7；倾斜会消耗净空'],['抬起样品到上电极','1.00','按1 mm湿厚；变厚须重算'],['托片外侧到M6杆','1.00','不扩大118 mm外包络'],['托面低于下电极','0.40','薄胶下垂可能导致上方接触不足']],y,[170,100,W-2*M-270])
y=para('118 mm全宽0.5度倾斜可产生约1 mm高差。孔、板、打印、垫片及手动姿态误差不能重复使用同一份裕量。',y,10)
assert y>42;c.showPage()
y=page(5,'验证结果与首件验收','CAD检查通过；实物刚度、湿态接触、压力和制造验收另行完成')
y=table([['核验','结果与范围'],['逐件STL',f'{len(R["print_files"])}种全部闭合、正体积、单连通、底面Z=0'],['复用件',f'{len(R["reused_files"])}种与V2.6原STL逐字节一致'],['静态装配',f'{len(R["static"])}个工况，间隙0.5-3每0.25及9；穿插阈值0.01 mm3'],['连续换样','4组：两托片 x 两PCB接口；7上抬+95前移扫掠通过'],['接头与定位','4组连接器预留及托片X/Y各+/-0.20检查通过']],y,[125,W-2*M-125])
y=heading('首件逐项记录',y)
for t in ['空载：四脚稳定、三肩落座、导柱不卡、五窗口不顶焊角。','高度：多点量上下工作面；P06及螺钉头低于最低电极面。','换样：两种托片反复水平取放，线束无拉扯，顶部螺纹足量。','湿样：记录充分湿态长宽厚、逐排接触、形变、回弹及换样重复性。','液体：材料同液浸泡、空白漏导、接液与PCB背面防液。']:
 y=para('□ '+t,y,10.2,16)
y=heading('文件与追溯',y)
y=para('可编辑Blender、8种STL、参数、源代码、BOM、3张SVG与2份DXF、PDF和独立JSON报告随包。完整云端原建议保留在reference；最终兼容取舍见差异说明。',y)
y=para('未修改电气网络、EDA或固件，未执行新DRC/ERC；空间编号不替代电气映射。用户已授权归档上传，合并另行确认。螺孔未改，后续仍有联动上PCB及P02优化的空间。',y,9.6,15)
assert y>42;c.save()
# Three technical sheets use landscape pages so all callouts stay legible.
LW,LH=landscape(A4);d=canvas.Canvas(str(O/'尺寸图册.pdf'),pagesize=(LW,LH));d.setTitle('水凝胶平台 V2.7 尺寸图册')
for i,(file,title) in enumerate([('托片_75x50.png','75x50宽托片'),('托片_75x25.png','75x25复用托片'),('旧PCB共用与电极布局.png','旧PCB共用与电极布局')],1):
 d.setFont(F,13);d.setFillColor(INK);d.drawString(28,LH-26,norm('V2.7 '+title));im=ImageReader(str(O/'images'/file));iw,ih=im.getSize();k=min((LW-36)/iw,(LH-66)/ih);w,h=iw*k,ih*k;d.drawImage(im,(LW-w)/2,32,width=w,height=h,mask='auto');d.setFont(F,8);d.drawString(28,16,'mm | '+norm('名义尺寸，实际接口先试配'));d.drawRightString(LW-28,16,f'{i}/3');d.showPage()
d.save();print('PDF_COMPLETE')
