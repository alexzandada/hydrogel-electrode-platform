from pathlib import Path
import trimesh
O=Path(__file__).resolve().parents[1]
m=trimesh.load_mesh(O/'STL_mm/P04_gel_tray_deep_4guide_1p60_x1.stl')
s=['''<svg xmlns="http://www.w3.org/2000/svg" width="1350" height="880" viewBox="0 0 1350 880">
<defs><style>text{font-family:"PingFang SC",Arial,sans-serif;fill:#19354b}.t{font-size:31px;font-weight:650}.h{font-size:21px;font-weight:600}.p{font-size:17px}.s{font-size:15px}.line{fill:none;stroke:#42647b;stroke-width:1.4}.axis{fill:none;stroke:#668090;stroke-width:1;stroke-dasharray:4 4}</style><marker id="a" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto-start-reverse"><path d="M0 0L7 3.5L0 7Z" fill="#42647b"/></marker></defs>
<rect width="1350" height="880" fill="#f3f7fa"/>
<text class="t" x="44" y="59">V2.6 · 加深导向孔 / 1.60 mm 薄托片</text>
<text class="p" x="44" y="95">单位：mm　｜　XY 原点为 PCB 中心　｜　+Y 后侧出线，−Y 前侧取样</text>
<rect x="40" y="124" width="752" height="704" rx="13" fill="#fff" stroke="#ccdae3"/>
<rect x="810" y="124" width="500" height="704" rx="13" fill="#fff" stroke="#ccdae3"/>
<text class="h" x="65" y="166">俯视 · 薄承托面，厚耳座在 PCB 外侧</text>
<text class="h" x="836" y="166">单个窗口剖面 · 示意</text>''']
cx,cy,sc=415,416,5.25
def xy(x,y):return (cx+sc*x,cy-sc*y)
def rect(x,y,w,h,a):
    ax,ay=xy(x,y+h)
    s.append(f'<rect x="{ax:g}" y="{ay:g}" width="{w*sc:g}" height="{h*sc:g}" {a}/>')
def outline(z):
    segments=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z])
    graph={}
    for a,b in segments:
        a,b=tuple(round(v,6) for v in a[:2]),tuple(round(v,6) for v in b[:2])
        if a==b:continue
        graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
    assert all(len(v)==2 for v in graph.values())
    loops=[]
    while graph:
        start=next(iter(graph));last=start;pts=[start]
        while graph.get(last):
            other=graph[last].pop();graph[other].remove(last)
            if not graph[last]:del graph[last]
            last=other
            if last==start:
                if not graph[last]:del graph[last]
                break
            pts.append(last)
        assert last==start
        loops.append('M'+' L'.join(f'{a:.3f},{b:.3f}' for a,b in (xy(x,y) for x,y in pts))+' Z')
    return ' '.join(loops)

rect(-48,-35,96,70,'fill="#f0f7f2" stroke="#b4c8be" stroke-dasharray="6 4"')
s.append(f'<path d="{outline(1.52)}" fill="#c4d5e7" fill-rule="evenodd" stroke="#7693ad" stroke-width="1.4"/>')
s.append(f'<path d="{outline(1.76)}" fill="#819bbb" fill-rule="evenodd" stroke="#58718b" stroke-width="1.2"/>')
s.append(f'<path d="{outline(3.8)}" fill="#687eaa" fill-rule="evenodd" stroke="#4d6785" stroke-width="1.2"/>')
rect(-37.5,-12.5,75,25,'fill="#74d7cf" fill-opacity=".11" stroke="#278a86" stroke-dasharray="4 4"')
for x in range(-30,31,10):
    for y in [-7.5,7.5]:rect(x-1,y-1,2,2,'fill="none" stroke="#ad6637" stroke-width="1.4" stroke-dasharray="3 2"')
for x in range(-30,31,15):rect(x-1,-1,2,2,'fill="#d2a45f" stroke="#9f733a"')
s.extend(['<path d="M117 416H713 M415 195V636" class="axis" opacity=".5"/>',
          '<path d="M205 285v-24 M625 285v-24 M206 268H624" class="line"/>',
          '<text class="s" x="415" y="258" text-anchor="middle">80 承托主体宽 · 后排 Ø6.2 松配孔</text>',
          '<text class="s" x="415" y="365" text-anchor="middle">75×25 湿态样品轮廓</text>',
          '<path d="M415 481v46" class="line" marker-end="url(#a)"/>',
          '<text class="s" x="415" y="550" text-anchor="middle">宽 16 的取样缺口 · 向前抽出</text>',
          '<path d="M137 569v58 M693 569v58 M138 621H692" class="line"/>',
          '<text class="s" x="415" y="614" text-anchor="middle">导柱中心距 106×52，直段 Ø4.5</text>',
          '<text class="p" x="66" y="664">四耳孔深 4.60 → 5.20，只沿导柱方向加深</text>',
          '<text class="p" x="66" y="701">前左：Ø5.1 圆孔　｜　前右：6.9×5.1 长圆孔</text>',
          '<text class="p" x="66" y="737">两前肩及左后肩承托，右后肩低 0.20</text>',
          '<text class="p" x="66" y="773">挡边内空 76×26；虚线橙框为上方 14 个电极投影</text>',
          '<text class="s" x="66" y="804">四个 Ø7.6 螺钉让位口；换样先抬 7.0，再向前抽出</text>',
          '<text class="s" x="835" y="209">下电极工作面 2×2，凸出高度按 2 建模</text>',
          '<rect x="851" y="420" width="407" height="39" rx="2" fill="#62a18a"/>',
          '<text class="p" x="1055" y="446" text-anchor="middle" style="fill:white">下 PCB 顶面基准</text>',
          '<path d="M851 326H1007V380L985 420H851Z M1258 326H1103V380L1125 420H1258Z" fill="#c4d5e7" stroke="#7693ad" stroke-width="1.4"/>',
          '<rect x="1025" y="303" width="60" height="117" fill="#d2a45f" stroke="#9f733a"/>',
          '<rect x="860" y="257" width="385" height="46" rx="4" fill="#a4ded9" stroke="#3b938e"/>',
          '<text class="p" x="1055" y="287" text-anchor="middle">约 1 mm 水凝胶</text>',
          '<path d="M1007 341H1103 M985 412H1125" class="line" stroke-dasharray="4 3"/>',
          '<text class="p" x="835" y="517">窗口上口：3.2×3.2，露出金属工作面</text>',
          '<text class="p" x="835" y="554">底口：4.6×4.6；45° 收口高度 0.7</text>',
          '<text class="p" x="835" y="591">承托面离 PCB 1.60；挡边再高 0.35</text>',
          '<text class="p" x="835" y="628">标称承托面低于下电极 0.40</text>',
          '<text class="p" x="835" y="684">湿膜可能下垂，按实测厚度确认接触。</text>',
          '<text class="p" x="835" y="723">P04 外包络：118×62×5.20（含耳座）。</text>',
          '<text class="s" x="835" y="774">窗口剖面仅示名义位置，未模拟湿膜挠曲。</text></svg>'])
(O/'docs/托片布局.svg').write_text('\n'.join(s))
