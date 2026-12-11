"""Section drawings, in mm before projection into diagram coordinates."""
from pathlib import Path

O=Path(__file__).resolve().parents[1]
parts=['''<svg xmlns="http://www.w3.org/2000/svg" width="1330" height="820" viewBox="0 0 1330 820">
<style>text{font-family:"PingFang SC",Arial,sans-serif;fill:#1d3748}.title{font-size:31px;font-weight:650}.h{font-size:22px;font-weight:600}.p{font-size:17px}.s{font-size:15px}.line{stroke:#718999;fill:none;stroke-width:1.2}.guide{stroke:#4c7c86;fill:none;stroke-width:1.4;stroke-dasharray:5 4}</style>
<rect width="1330" height="820" fill="#f2f6f8"/>
<text class="title" x="40" y="58">V2.6 · M6 脚杯立柱与 PCB 独立沉头座</text>
<text class="p" x="40" y="91">单位：mm　｜　左：四角同构　｜　右：下 PCB 一处剖面，上 PCB 的装配方向镜像</text>
<rect x="37" y="124" width="590" height="650" rx="14" fill="white" stroke="#c6d6de"/>
<rect x="649" y="124" width="644" height="650" rx="14" fill="white" stroke="#c6d6de"/>
<text class="h" x="66" y="164">脚杯直接作为立柱</text>
<text class="h" x="680" y="164">Ø3.2 直通孔穿过 PCB，锥口在 P06</text>
<text class="s" x="680" y="202">上板孔距 76×46，下板孔距 84×58；沉头座投影错开约 0.41</text>
''']

def rect(x,y,w,h,fill,stroke='none',rx=0):
    parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}" fill="{fill}" stroke="{stroke}"/>')

def txt(x,y,s,cls='p'):
    parts.append(f'<text x="{x}" y="{y}" class="{cls}">{s}</text>')

def leader(x,y,end_x,end_y):
    parts.append(f'<path d="M{x:g},{y:g}L{end_x-17:g},{end_y:g}H{end_x:g}" class="line"/>')

def shape(coords,fill,stroke):
    points=' '.join(f'{x:g},{y:g}' for x,y in coords)
    parts.append(f'<polygon points="{points}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')

def foot_y(z):return 557-z*4.45
def foot_part(d,z0,z1,color,edge='#668392'):
    rect(200-d*3,foot_y(z1),d*6,(z1-z0)*4.45,color,edge)

foot_part(6,-9,79,'#abbcc8')
for z in range(-8,79):
    y=foot_y(z)
    parts.append(f'<path d="M182 {y:g}l36 -2.1" stroke="#8197a4" stroke-width=".65"/>')
foot_part(35,-32.5,-29.5,'#364e5a')
foot_part(35,-29.5,-15.5,'#d2dfe6')
foot_part(13,-15.5,-9,'#a5bac6')
for z in [-.8,6,54.2,61]:foot_part(10,z,z+.8,'#aabcc6')
for z in [-5.8,6.8]:foot_part(10,z,z+5,'#a3b6c2')
foot_part(24,39.2,44.2,'#8aa2b1')
foot_part(12,44.2,54.2,'#a3b6c2')
foot_part(20,62.6,66.8,'#8aa2b1')
foot_part(10,61.8,62.6,'#a3b6c2')
for z,c in [(0,'#65849c'),(55,'#d39354')]:
    y=foot_y(z+6)
    rect(82,y,98.2,26.7,c,'#61788a')
    rect(219.8,y,102.2,26.7,c,'#61788a')

for x,z,y,label in [
    (217,79,207,'螺杆端；换样开口时余约 4.2'),
    (260,65,254,'Ø20 薄手拧螺母 · 上锁'),
    (316,57,302,'P02 · 四角 Ø6.6 直孔'),
    (267,41.7,370,'Ø24 高手拧螺母 · 调高度'),
    (230,9,468,'P01 上侧 M6 螺母与垫片'),
    (318,3,532,'P01 · 四角 Ø6.6 直孔'),
    (231,-3,584,'P01 下侧 M6 螺母与垫片'),
    (303,-23,658,'Ø35 脚杯自带胶垫')]:
    leader(x,foot_y(z),355,y-5)
    txt(363,y,label,'s')
txt(86,739,'四脚落地范围约 161×121；螺纹按订单图标称值建模。','s')

# Lower PCB joint: enlarged near the sample face, centerline x=850.
# The brass post depth is interrupted below the inset screw end.
cx=850
def pz(z):return 433-29*z
def profile(zr):
    return [(cx+36*r,pz(z)) for z,r in zr]

parts.append(f'<path d="M684 {pz(2):g}H1256" class="guide"/>')
txt(1002,340,'名义电极工作面 +2.00','s')
rect(684,pz(2),32,58,'#dab46b','#a87837')
shape(profile([(0,-4.3),(0,-1.6),(-2,-1.6),(-2,-4.3)]),'#71a78d','#4c8370')
shape(profile([(0,1.6),(0,4.3),(-2,4.3),(-2,1.6)]),'#71a78d','#4c8370')
for d in [-1,1]:
    shape(profile([(0,d*3.4),(1.7,d*3.4),(1.7,d*2.93),(.37,d*1.6),(0,d*1.6)]),'#f3dba8','#b18a50')
    shape(profile([(-2,d*2.35),(-2,d*1.55),(-8.65,d*1.55),(-8.65,d*2.35)]),'#cfaa61','#a88045')
shape(profile([(1.67,-2.6),(1.67,2.6),(1.37,2.6),(.27,1.5),(-8.33,1.5),
               (-8.33,-1.5),(.27,-1.5),(1.37,-2.6)]),'#bccad2','#657d8d')
parts.append('<path d="M850 360v332" class="guide" opacity=".45"/>')
for x,z,y,label in [
    (942,1.62,387,'M3×10 沉头，头顶约 +1.67'),
    (971,.85,428,'P06 高 1.70，平底贴 PCB'),
    (994,-.9,489,'PCB 厚 2.00，仅打 Ø3.2 通孔'),
    (934,-3.9,571,'M3×20 双通黄铜柱'),
    (901,-8.15,656,'螺钉约进入铜柱 6.3')]:
    leader(x,pz(z),1001,y-5)
    txt(1008,y,label,'s')
txt(680,718,'首件先干装，测量头和座的最高点；均应低于实际最低电极。','s')
txt(680,746,'2.00 为模型电极凸高假设，螺钉头形和印件高度需用实物复核。','s')
parts.append('</svg>')
(O/'docs/脚杯与沉头安装.svg').write_text('\n'.join(parts))
