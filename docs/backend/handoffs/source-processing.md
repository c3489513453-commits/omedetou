# 资料解析工作域交接

## 负责范围

普通 PDF、扫描 PDF、XMind 适配器，MinerU 调用，ExtractionEnvelope，教材页码检测，任务阶段、断点重试和产物管理。

## 不负责

不设计后台审核页面，不维护 Dify 模型提示词，不决定 reading，不直接发布学习端卡片。

## 当前实现

主要代码为 `source_adapters.py`、`processing_pipeline.py`、`job_runner.py` 及 `omedetou_cards` 中 Envelope、扫描页码和 XMind 模块。三种资料已能进入统一处理链。

## 验证方式

运行资料适配器、页码检测、任务恢复、三资料端到端和 `tests/parse-file-pages.ps1`；真实扫描资料需核对 PDF 页序号与教材页码。

## 未完成事项

继续扩大真实教材样本；处理所有历史候选中的审核专用字段边界；与 Dify 对接共同验收候选合同。

## 2026-10-04 普通 PDF 启动依赖修复

### 完成内容与原因

- 截图中的普通 PDF 任务 2、3 均在本地解析开始前报 `[WinError 2] 系统找不到指定的文件`，且 `last_safe_stage` 和 `artifact_paths` 为空。上传原件实际存在；在移除 `pdfinfo` 的环境中可稳定复现相同异常，根因为 `_pdf_page_count` 依赖启动进程 `PATH` 中的外部 `pdfinfo.exe`。
- `feat/local-admin-backend` 中的 PDF 页数检查已改用项目 Python 依赖 `pypdf`，不再依赖全局 Poppler。启动方式不同不会再导致页数预检直接崩溃；损坏或不可读 PDF 会得到“无法读取 PDF 页数：<文件名>”的业务错误。
- 使用测试先行：先加入缺少外部 `pdfinfo` 的回归用例并确认出现预期失败，再修改实现使其通过。
- 未修改 Envelope、任务阶段、页码含义、数据库或接口合同，也未修改 Dify、Reading、审核页面或发布逻辑。

### 主要修改

- `pyproject.toml`：新增运行依赖 `pypdf>=6,<7`。
- `src/omedetou_admin/source_adapters.py`：使用 `PdfReader` 确定 PDF 页数并统一不可读错误。
- `tests/admin/test_source_adapters.py`：新增不依赖 `pdfinfo.exe` 的回归测试。

### 页面与任务行为

- 原 `[WinError 2]` 不再出现；任务可以进入 MinerU，并在成功落盘后把 `last_safe_stage` 更新为 `parsed`。
- 后台已在 8766 端口重启并加载修改，健康检查返回 `ok`。
- 页面重试后若下游失败，会显示实际的下游错误，而不再被本地 PDF 页数工具缺失掩盖。

### 测试和真实资料验证

- 完整 Python：`94 passed, 3 subtests passed in 13.31s`。
- 页码脚本合同：`tests/parse-file-pages.ps1` 返回 `PASS`。
- `git diff --check`：退出码 0，仅有 Windows LF/CRLF 提示。
- MinerU 实测版本 4.0.8，Python 3.12.10；运行参数为普通 PDF、全部页、`basic`、`auto` OCR、禁用图片分析、ModelScope。
- 真实资料类型：普通 PDF；资料标题“第三册第10课语法”；文件共 2 个 PDF 页；任务编号 3。
- 本地结果：MinerU 成功，生成 Envelope 1.1、`mineru_text`、6 个块；产物为 `output/admin/generated/jobs/3/intermediate.json`。
- 卡片数量、问题数量和冲突数量：尚未产生。任务随后进入 Dify 模型调用，但工作流未输出 `candidate_json`，因此未进入最终化、数据库导入和卡片统计阶段。
- 人工核验：仅核验原始文件存在、PDF 页数为 2、任务已到达 `parsed` 且中间产物可读取；未进行语法内容人工校对。

### 尚未完成、风险与整合注意事项

- Dify 未输出 `candidate_json` 属于 Dify 对接工作域；资料解析分支没有修改工作流或提示词。该依赖必须由 Dify 对接继续处理。
- 后台总控整合时需要重新安装项目依赖，使实际运行环境包含 `pypdf`，再重启后台；当前 `dify-local` Python 环境已手动安装 6.19.0，仅代表本机验证环境。
- `feat/local-admin-backend` 当前同时包含其他工作流的未提交修改。总控不得整体搬运整个脏工作树，应只整合上述三个文件中属于本修复的差异，或等待各工作域分别提交后再合并。
- 当前基线/HEAD 为 `feat/local-admin-backend@f333801`；本修复是未提交工作树修改，尚未进入后台总控。

## 交接要求

记录 MinerU 版本、参数、页码基准、产物路径和失败恢复点；改变 Envelope 或任务阶段时必须更新公共合同。
