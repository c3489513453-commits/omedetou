# 资料上传工作域交接

## 负责范围

原始文件上传、类型和大小校验、SHA-256 内容存储、来源记录、批次关联，以及创建处理任务所需的动态表单参数。

## 不负责

不运行 MinerU，不解释 OCR 结果，不调用 Dify，不生成或审核知识卡片内容。

## 当前实现

主要代码为 `source_store.py`、来源 API、相关数据库模型和资料解析页的上传表单。相同内容只保存一份，同一大 PDF 可创建多个页码任务。

## 验证方式

运行来源存储、上传 API、文件类型、超限、上传中断和内容复用测试；确认浏览器 multipart 边界由请求库生成。

## 未完成事项

后续若增加新的资料类型，需要与资料解析工作域共同定义参数和适配器，再开放上传选项。

## 交接要求

说明接受的扩展名、大小限制、数据库字段、去重行为和对处理任务合同的修改；不得把解析逻辑塞入上传模块。

## 2026-10-04 资料看板与 XMind 课次上传交接

### 本次完成

- 在 `feat/local-admin-backend` 的未提交工作树中，为 XMind 上传增加课次发现和多选任务参数。管理员上传 XMind 后可勾选一个或多个有内容的课次，每个选中课次创建独立处理任务；任务保存 `xmind_lesson_path`，任务指纹包含课次路径，避免不同课次错误复用同一结果。
- XMind 课次列表按课程节点的直接有效子主题计数，并排除变形表分支；0 个有效主题的课次禁用，批量选择只选择有内容课次。真实文件 `D:\02日语\综合2知识点.xmind` 的当前磁盘版本中，第四课确实没有有效直接主题；用户截图中的第四课内容不在该已保存文件内，因此不能通过上传分支伪造节点数量。
- 资料来源管理页改为“文档看板”：相同标准化文件名和媒体类型的多个文件版本归入同一大标题，处理批次作为标题下的记录展示。PDF 页码范围、N 等级和 XMind 课次继续来自原处理参数。
- 失败任务、未形成导入批次的空任务以及没有任何有效批次的来源不出现在看板。删除某看板最后一个导入批次后，该看板随之消失；原始文件、SHA-256 来源记录和其他任务仍按既有安全合同保留，不做物理级联删除。

### 主要修改文件

- `src/omedetou_admin/api/source_management.py`：按逻辑文档聚合来源版本和批次，过滤失败、空任务及空看板。
- `src/omedetou_admin/static/components.js`：渲染文档看板、文件版本数、批次参数和状态。
- `frontend/tests/admin-ui.test.js`、`tests/admin/test_source_management.py`：覆盖聚合、失败隐藏和删除最后批次后看板消失。
- XMind 课次参数相关未提交修改还涉及 `src/omedetou_admin/api/processing.py`、`models.py`、`schemas.py`、`processing_service.py`、`source_adapters.py`、`static/app.js`、`src/omedetou_cards/xmind.py`、迁移 `alembic/versions/0004_xmind_lesson_jobs.py` 及对应测试。

### 数据、接口和页面行为

- `GET /api/source-management` 保留既有 `sources` 和 `unattached_batches`，新增派生字段 `documents`；这是兼容性新增，没有删除既有响应字段。
- 文档分组键为媒体类型和去扩展名后的标准化文件名；每块看板包含 `file_versions` 与仍有关联有效导入批次的 `records`。
- XMind 处理任务新增可空数据库字段 `xmind_lesson_path`；迁移编号为 `0004_xmind_lesson_jobs`。处理任务使用 Reading 管线版本 `1.1-reading-v1`，不得复用 1.0 任务。
- 没有修改 `docs/backend/contracts/processing-job.md` 和 `source-metadata.md` 的既有含义；新增的看板是管理页派生展示。后台总控整合时应决定是否另建“资料管理响应合同”，不要把派生展示字段误当最终卡片来源合同。

### 测试和真实验证

- `D:\02日语\おめでどう\.worktrees\local-admin-backend\.venv\Scripts\python.exe -m pytest tests/admin/test_source_management.py -q --basetemp D:\02日语\pytest-source-board-final -p no:cacheprovider`：`7 passed, 1 warning`。warning 为既有 Starlette/httpx TestClient 弃用提示。
- `node --test frontend/tests/admin-ui.test.js`：`22 passed, 0 failed`。
- `git diff --check`：退出码 0，仅有 Windows LF/CRLF 提示。
- 此前对该未提交工作树运行完整 Python 回归时为 `108 passed, 3 failed, 3 subtests passed`；3 项失败位于 Reading/处理管线环境或夹具，不属于资料看板定向测试，因此不能声称完整 Python 套件全绿。后台总控整合 Reading 与资料解析修改后必须重新跑完整回归。
- 真实运行数据库核验：普通 PDF `第三册第10课语法.pdf`，来源 SHA-256 `408ae8b6fcaf36cba4cb8f12503d4610b30312fa9962eee2917ec90445b75282`，任务 `3`，导入批次 `2`，生成卡片 `6`，问题／冲突 `0`。`GET /api/source-management` 实际只返回这一块看板。此次看板修复没有重新运行 MinerU、调用 Dify 或重新生成卡片，仅检查既有真实结果；未进行逐卡人工内容核验。既有产物位置由任务 3 的处理记录管理，本次没有新增产物。

### 尚未完成、风险与整合注意事项

- 尚未把未提交工作树拆分为独立提交，也尚未由后台总控合并；当前状态只能是 `ready_for_integration`，不得写为 `integrated`。
- 同名但内容不同的文件版本会按标题归组；如果未来允许管理员为完全不同的资料使用同名文件，需要增加显式逻辑资料 ID，避免仅靠文件名归组。
- 资料看板当前以“存在未删除导入批次”为可见条件，进行中的任务不会作为空看板提前展示。若产品以后需要实时任务监控，应由资料解析工作域在处理任务页展示，不应重新把空来源塞回资料看板。
- 后台总控应先保留并核对当前工作树内 Reading、资料解析等其他未提交修改，再迁移 `0004`、整合本看板改动，运行完整 Python、全部前端测试和一次真实浏览器删除最后批次的冒烟验证。

### 分支与提交状态

- 基线：`39af3c4`（与 `main` 的 merge-base）。
- 分支：`feat/local-admin-backend`。
- 当前 HEAD：`f333801`。
- 本次实现：**未提交工作树修改**，尚未进入后台总控。
