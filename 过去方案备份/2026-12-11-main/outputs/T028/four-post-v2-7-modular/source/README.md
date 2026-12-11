# V2.7 重建说明

在独立复制的交付目录操作，避免覆盖已验收件。Blender 5.2.3 LTS、Python 3.9+；Python依赖见requirements.txt，CairoSVG另需系统Cairo。未安装Cairo时SVG/DXF仍会生成，PNG可用支持SVG的程序导出。

```sh
python -m venv .venv
.venv/bin/pip install -r source/requirements.txt
PLATFORM_V27_SKIP_RENDER=1 Blender --background --python source/build_blender.py
Blender --background --python source/render_images.py
Blender --background --python source/readback_blend.py
.venv/bin/python source/verify_delivery.py
.venv/bin/python source/draw_technical.py
.venv/bin/python source/build_manual.py
.venv/bin/python source/package_delivery.py
```

Windows将Blender替换为完整blender.exe路径；用PowerShell设置环境变量 `$env:PLATFORM_V27_SKIP_RENDER='1'`，Python改用`.venv/Scripts/python.exe`。

配置只交付并验证75×25与75×50两种预设。参数JSON控制旧电极坐标、接口与托片信息；未改变的V2.6机架几何常量仍在源代码内。不是任意尺寸免验证生成器。窄托片及复用件由reference中原始STL确保打印字节一致，可编辑总装和新宽托片由本源重建。

装配网格checks/assembly_meshes是世界坐标验证中间件，不可直接打印。只打印STL_mm内逐件文件。包内保留检查JSON而不打包全部临时装配网格；运行readback_blend可重新生成。
