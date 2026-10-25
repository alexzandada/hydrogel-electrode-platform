# 机械工程入口

现有文件继续保留原位置：可编辑源 [V3.blend](../hydrogel_pogo_V3.blend)、[生成脚本](../source/build_v3.py)、[参数](../design_parameters.json)、[STL](../STL_mm/)、[首件验收](../首件验收.md)、[原说明](../README_先读.md)。

新增机械工作按任务放入本目录子目录；原模型重建写入新的 outputs/Txxx/版本/，不要把输出路径设为本仓库根目录。改动后保留源、参数、导出与检查报告对应关系。

Blender 5.x重建示例（输出目录需是本次新目录）：

```text
blender -b --python source/build_v3.py -- /absolute/new-output-directory
```

Windows使用新建本地目录的绝对路径，例如 `C:/Projects/hydrogel-rebuild/T005-v1`。具体检查命令和依赖应先阅读原 source 脚本；本次未执行建模或修改设计。

历史V1、V2及另一套STEP夹具已按来源保存在[archive/](archive/README.md)，原文件字节不变；不替换根目录当前V3。
