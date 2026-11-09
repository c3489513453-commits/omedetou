# Dify 日语语法提取：第一阶段操作指南

1. 确认 Docker Desktop 与本地 Dify 正在运行，打开 `http://localhost/apps`。
2. 打开“日语语法提取-第一阶段”。
3. 点击运行，上传 `output/cards/intermediate/` 中的普通 PDF 中间 JSON。Dify 1.17 不接受 `application/json` 上传时，可只把扩展名复制为 `.txt`，文件内容保持不变。
4. 工作流使用 `deepseek-flash` 输出候选 JSON；不要直接把候选 JSON 当作 App 正式数据。
5. 候选 JSON 必须经过本地服务的候选检查、稳定 ID、合并和最终 Schema 校验后才可导入 App。

本地服务开发启动：`.\scripts\workflow\start-api.ps1`。健康检查：`.\scripts\workflow\smoke.ps1`。

如果 DeepSeek 调用失败，先在“集成 → 模型供应商 → 深度求索”确认 API Key 与 `deepseek-flash` 可用。如果文件读取失败，确认上传的是 UTF-8 JSON，且文件来自本项目的中间 JSON 适配器。
