# 项目目录与文件归属

从[项目首页](../README.md)按机械、硬件或软件进入。每区的 README 说明当前版本、交付和验证状态。

| 分类 | 目录 | 放什么 |
|---|---|---|
| 机械 | [mechanical/](../mechanical/README.md) | 当前机械入口、装配图册、历史机械索引；可打印交付统一指向[发布输出](../outputs/README.md)。 |
| 硬件 | [electronics/](../electronics/README.md) | 嘉立创 EDA、原理图、电子 PCB、BOM、网表、引脚和通道映射、硬件交付。 |
| 软件 | [software/](../software/README.md) | 上位机、固件、测试、使用说明；前人参考代码保留在 [legacy/](../software/legacy/README.md)。 |
| 项目资料 | [docs/](./) | 操作规则、版本出处、导入记录和[跨设备交接](handoffs/)。 |
| 通用工具 | [scripts/](../scripts/) | 检查、校验和跨设备交接工具；被根目录启动脚本调用。 |
| 实验数据 | [data/](../data/README.md) | 数据索引及忽略目录说明。Git 不同步的原始数据继续放 data/local/。 |

## 各类文件放在什么位置

- **机械新版**：放 outputs/Txxx/版本/，保留 Blender、毫米 STL、参数、生成脚本、配图和校验，发布后由机械入口指向。PCB 板形、安装孔和净空归机械；PCB 电路和引脚权威数据归硬件。
- **硬件新版**：从 [硬件归档](../electronics/releases/README.md)进入。原生 EDA、导出、BOM 与验证报告一起归档。软件页链接硬件维护的引脚表，避免两份复制件分开更新。
- **软件新版**：在 software/ 下按子项目划分；同一项目可用 host/、firmware/、tests/ 及 README。仅分支上存在的内容要标注分支。旧参考代码与当前实现分开放。
- **记录**：跨区修改在 [PROJECT_STATE.md](../PROJECT_STATE.md)、[TASKS.md](../TASKS.md) 和 [交接目录](handoffs/) 标明来源提交与验证边界。

## 为什么根目录仍有 V3 文件

仓库从 V3 项目迁入。根目录的原始 Blender、[STL_mm/](../STL_mm/)、[source/](../source/) 和 [PCB_mechanical_only/](../PCB_mechanical_only/)参与[原始基线校验](BASELINE_SHA256.json)。它们保持原位置，详见 [V3 原始资料索引](ASSET_INDEX.md)。新工作从三个区的当前入口开始，避免把根目录 V3 与 V2.6 或当前 EDA 混用。已发布 V2.4、V2.6 同样保留原链接和校验清单。
