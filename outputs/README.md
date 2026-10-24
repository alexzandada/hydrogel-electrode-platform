# 新交付与生成结果

按 outputs/Txxx/版本/ 保存新交付，保留可追溯的源提交和验证结果。已有V3交付继续在工程根目录及STL_mm/，此目录不重复复制。

scripts/project.py context 生成可上传ChatGPT的当前状态快照，放在 outputs/handoffs/（Git忽略）。快照包括生成时间、分支、基准提交及未提交改动清单，不含完整模型、密钥或原始实验数据。每次上传新快照时标明旧附件过期。
