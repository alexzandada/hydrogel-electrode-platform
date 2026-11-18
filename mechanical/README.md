# 机械工程入口

- **2 mm 方电极 / 四脚杯，最新：** [V2.6 试装方案](../outputs/T022/four-post-v2-6/README_先读.md) · [预发布下载](https://github.com/alexzandada/hydrogel-electrode-platform/releases/tag/t022-four-post-v2.6)。四导柱、5.20 mm 深导向孔和 1.60 mm 薄承托面；V2.4 用户只需配对重打 P01、P04。
- **2 mm 方电极 / 四脚杯，原版：** [V2.4 试装交付](../outputs/T020/four-post-v2-4/README_先读.md)，M6 带胶脚杯、M3 PCB 直通孔、独立沉头座、XH 接口及薄水凝胶托片。[V2.4 预发布下载](https://github.com/alexzandada/hydrogel-electrode-platform/releases/tag/t020-four-post-v2.4)。
- **5 mm 方电极：** [T016 V4 暂用交付](https://github.com/alexzandada/hydrogel-electrode-platform/pull/8)，中央微调与双导向。模型、STL、安装孔位与 V2.4 分开使用。

现有文件继续保留原位置：可编辑源 [V3.blend](../hydrogel_pogo_V3.blend)、[生成脚本](../source/build_v3.py)、[参数](../design_parameters.json)、[STL](../STL_mm/)、[首件验收](../首件验收.md)、[原说明](../README_先读.md)。

新增机械工作按任务放入本目录子目录；原模型重建写入新的 outputs/Txxx/版本/，不要把输出路径设为本仓库根目录。改动后保留源、参数、导出与检查报告对应关系。

Blender 5.x重建示例（输出目录需是本次新目录）：

```text
blender -b --python source/build_v3.py -- /absolute/new-output-directory
```

Windows使用新建本地目录的绝对路径，例如 `C:/Projects/hydrogel-rebuild/T005-v1`。具体检查命令和依赖应先阅读原 source 脚本；本次未执行建模或修改设计。

历史V1、V2及另一套STEP夹具已按来源保存在[archive/](archive/README.md)，原文件字节不变；不替换根目录当前V3。
