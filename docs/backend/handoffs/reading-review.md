# Reading 审核工作域交接

## 负责范围

Schema 1.1 reading 字段、本地 Sudachi 生成、可疑读音问题、后台编辑、版本记录和审核发布阻断。

## 不负责

不负责音频或 TTS，不决定 Dify 提取内容，不修改扫描等级和页码，不设计全部卡片审核功能。

## 当前实现

Reading 独立实现位于 `feat/grammar-reading@09354bc`，另有任务指纹版本修复仍是未提交工作树修改。正式合同为 `schemas/grammar-card-v1.1.schema.json`，旧 1.0 仅保留兼容导入。该功能分支已经完成自身实现和验证，但尚未由后台总控整合，因此不能标记为 `integrated`。

2026-10-04 对齐检查时，本机没有后台进程监听 `8766`、`8000` 等项目端口，因此不能把用户看到的页面反查到某个运行进程。源码对比确认 `feat/local-admin-backend` 仍使用 Schema 1.0 页面和 API，只有任务版本提前改成了 `1.1-reading-v1`；这正是 Reading 尚未经过后台总控整合的表现，不应由 Reading 工作域直接把实现叠加到资料解析工作树。

已接入：

- `feat/grammar-reading` 中的 `omedetou_cards/reading.py` 与 `SudachiPy + sudachidict_core` 本地生成；
- 普通 PDF、扫描 PDF、XMind 共用的 finalize/enrichment 边界；
- 详情页 `content.reading` 和每个 `example.reading` 的展示、编辑与完整字段检查；
- 草稿保存和 `draft` 版本历史；
- 缺失或非法 reading 的审核完成、发布阻断；
- 学习端仅返回通过 Schema 1.1 校验的 `published_payload`；
- 任务管线版本 `1.1-reading-v1`，避免复用旧无 reading 成功任务。

Dify 仍只负责提取 `grammar`、`example.ja` 等原始内容，不生成 reading；后台总控整合后，处理链应在 Dify 返回后统一调用本地 Reading 模块。

## 本次完成与主要文件

- `schemas/grammar-card-v1.1.schema.json`：要求 `content.reading`；有日文例句时要求非空 `example.reading`，无日文例句时要求 `reading: null`。
- `src/omedetou_cards/reading.py`：使用本地 Sudachi 生成候选，并对残留汉字、未登录词、多音字、古典表达、OCR 异常、异常拉丁文字等生成阻断问题。
- `src/omedetou_cards/finalize.py`、`src/omedetou_admin/processing_pipeline.py`：在 Dify 确定正文后统一 enrichment，不建立第二套 Dify reading。
- `src/omedetou_admin/card_service.py`、`api/cards.py`、`api/learning.py`：保存草稿和版本历史；缺少 reading 时以 409 阻止审核完成，发布前执行 Schema 1.1 校验；学习端过滤旧无 reading 发布数据。
- `src/omedetou_admin/static/app.js`、`components.js`、`styles.css`：详情、编辑器和完整字段检查展示语法标题 reading 与每条例句 reading。
- `src/omedetou_admin/processing_service.py`、`tests/admin/test_processing_api.py`：未提交修改将任务指纹升级为 `1.1-reading-v1`，避免复用旧无 reading 成功任务。
- `tests/cards/`、`tests/admin/`、`frontend/tests/admin-ui.test.js`：覆盖生成、Schema、三资料 finalize、保存、版本历史、审核发布阻断和页面字段。

## 数据与页面行为

- 新正式数据声明 `schema_version: "1.1"`；旧 1.0 数据可以导入后台，但会形成 reading 阻断问题，不能作为 1.1 发布。
- 管理员修改 reading 后，数据写入 `draft_payload` 并新增 `draft` 版本；已发布卡继续保持原 `published_payload`，直到再次发布。
- 详情页和“完整字段检查”同时展示 `content.reading` 与每个用法的 `example.reading`。
- Reading 问题只自动解决对应 reading 缺失或关系错误；其他模型警告不被顺带清除。

## 验证方式

运行 reading、Schema、finalize、三资料处理、卡片 API 和前端 reading 字段测试；用真实资料逐卡人工确认多音字、古典表达和 OCR 异常。

`feat/grammar-reading@09354bc` 的交付验证记录：

- 完整 Python：`104 passed, 1 warning, 3 subtests passed`；
- 后台前端 Node：`22 passed, 0 failed`；
- 唯一 warning 为既有 Starlette/httpx TestClient 弃用提示；
- 已覆盖 Reading、Schema 1.1、finalize、卡片 API、版本历史、发布阻断和后台字段。

实际执行命令：

```powershell
.venv\Scripts\python.exe -m pytest -q
node --test frontend/tests/*.test.js
git diff --check
```

## 真实资料验证

本 Reading 分支没有重新调用真实 Dify、MinerU，也没有重新处理普通 PDF、XMind 或扫描 PDF 批次，因此没有新的任务编号、卡片数量、问题数、冲突数或产物路径可记录。现有验证全部使用自动化合成样本。真实三资料 reading 的逐卡人工语言核验尚未完成，不能描述为已验收。

## 风险

- 多音字和古典表达的保守规则不是完整语言学词典，未命中的上下文读音仍需人工确认。
- 合法产品名或缩写含拉丁字母时也会保守进入复核。
- `feat/local-admin-backend` 已有资料解析、XMind 课程拆分和页面改动，与 Reading 修改存在同文件冲突，必须由后台总控按合同整合。
- 后台总控整合前，当前实际后台页面仍可能运行 Schema 1.0 代码，不能据功能分支测试宣称总后台已经具备 Reading。

## 分支与提交状态

- 创建基线：`feat/local-admin-backend@f333801`。
- 功能分支：`feat/grammar-reading`。
- 已提交实现：`09354bc`（此前提交包括 `276ff61`、`3e28aca`）。
- 未提交工作树修改：`src/omedetou_admin/processing_service.py`、`tests/admin/test_processing_api.py`，内容为 `PIPELINE_VERSION = "1.1-reading-v1"` 及回归断言。
- 当前状态：`ready_for_integration`，等待后台总控整合；不是 `integrated`。

## 未完成事项

等待后台总控以 `feat/grammar-reading@09354bc` 为独立输入完成整合，并与资料解析、Dify、卡片审核和学习端接口一起运行整体验证；完成真实普通 PDF、XMind 和扫描 PDF 的逐卡语言验收；后续音频另开独立任务。

## 交接要求

记录 Schema 版本、词典依赖、保守问题规则、真实样本结果和对发布接口的影响；不能把 reading 生成交给 Dify 重复实现。

## 后台总控整合注意事项

- 待整合输入为 `feat/grammar-reading@09354bc` 加该分支明确列出的两处未提交任务版本修改；后台总控应先固化提交，再进行整合，不要从其他工作树摘取 Reading 文件。
- 与 `feat/local-admin-backend` 的资料处理改动存在 `processing_pipeline.py`、后台静态页面和测试文件重叠，总控需按合同合并并解决冲突。
- 整合后重新运行完整后台回归和真实上传到发布冒烟测试；只有后台总控可以把状态改为 `integrated`。
