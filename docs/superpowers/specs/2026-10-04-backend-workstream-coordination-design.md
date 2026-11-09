# 后台总控与功能分支协作设计

日期：2026-10-04

## 1. 目标

当前后台分支已经同时承担卡片审核、资料上传、资料解析、Dify 调用、reading、数据库和学习端发布等职责。后续继续把所有后台需求交给同一分支，会让交接文档、代码评审和功能边界越来越难理解。

本设计把现有后台分支定位为“后台总控与整合分支”。具体功能由职责清晰的功能分支实现，完成后再由后台总控统一整合和验证。

用户仍通过一个后台管理页面操作，不会因为开发分支拆分而看到多个后台或多个窗口。分支拆分只用于开发协作。

## 2. 两层交接文档

### 2.1 全项目总交接

保留现有文件：

`docs/project-complete-handoff-2026-09-29.md`

该文件继续作为全项目入口，供前端、移动端、Dify、后台及新分支阅读。不得删除，也不把已有历史记录拆走。

今后后台功能完成时，只在总交接中追加简短里程碑，包括：

- 完成了什么；
- 对前端或公共 JSON 合同有什么影响；
- 对应后台详细交接文档的位置；
- 分支、提交和整合状态。

后台内部的实现细节、逐步修复记录和操作说明不再全部堆入总交接。

### 2.2 后台内部共享文档

新增 `docs/backend/`，只服务后台相关工作流：

```text
docs/backend/
  README.md
  integration-status.md
  contracts/
    card-data.md
    processing-job.md
    review-publish.md
    source-metadata.md
  handoffs/
    admin-control.md
    card-review.md
    source-upload.md
    source-processing.md
    dify-integration.md
    reading-review.md
    learning-api.md
```

`README.md` 是后台分支统一入口，说明阅读顺序和更新规则。

`integration-status.md` 是唯一的后台整合看板，记录每个功能分支的状态、基线、待合并提交、依赖和阻塞项。

`contracts/` 只记录分支之间必须共同遵守的稳定接口，不记录每天的开发流水账。

`handoffs/` 每个文件只负责一个工作域的当前实现、测试、未完成事项和交接信息。

## 3. 推荐的后台工作域

### 3.1 后台总控 `admin-control`

负责：

- 后台应用入口、导航和模块装配；
- 公共配置与数据库启动；
- 汇总各功能模块；
- 合并后的完整测试；
- 发布一个可以实际运行的后台版本；
- 维护 `docs/backend/integration-status.md`。

不负责在同一个任务中继续实现所有业务功能。

### 3.2 卡片审核 `card-review`

负责：

- 卡片列表、搜索、分类和分页；
- 卡片详情编辑；
- 多用法卡片；
- 问题提示、审核队列、归档、发布；
- 单卡删除和批次卡片查看。

### 3.3 资料上传 `source-upload`

负责：

- 原始文件上传；
- 文件类型和大小校验；
- SHA-256 去重存储；
- 上传记录和来源批次；
- 创建处理任务前的表单参数。

不负责 MinerU、Dify 或 reading 的内容生成。

### 3.4 资料解析 `source-processing`

负责：

- 普通 PDF、扫描 PDF 和 XMind 适配；
- MinerU 调用；
- PDF 页码范围与教材印刷页码识别；
- ExtractionEnvelope；
- 任务阶段、失败重试和产物管理。

### 3.5 Dify 对接 `dify-integration`

负责：

- Dify 工作流合同、提示词和连接；
- `candidate_json` 的取得与清理；
- Dify 工作流版本和重复工作流管理；
- Dify 相关离线调试工具。

Dify 不生成 reading，不直接写 SQLite。

### 3.6 Reading 审核 `reading-review`

负责：

- Schema 1.1 reading 字段；
- 本地 reading 生成；
- reading 问题识别；
- 后台 reading 编辑和发布阻断；
- reading 的测试样例。

### 3.7 学习端接口 `learning-api`

负责：

- 从已发布数据库记录生成 App 数据；
- Schema 版本过滤；
- 多用法展开为 App 独立卡；
- 与移动端约定稳定响应合同。

## 4. 代码共享边界

不新增一个包含所有代码的“共享文件夹”。共享代码继续按照现有职责存放：

- `schemas/`：JSON Schema；
- `src/omedetou_cards/`：与管理页面无关的卡片、解析、reading 和最终化能力；
- `src/omedetou_admin/`：后台服务、数据库和模块装配；
- `src/omedetou_admin/static/`：后台管理页面；
- `dify/` 与 `prompts/`：Dify 工作流和提示词。

功能分支可以修改这些目录中属于自己职责的文件，但修改共享合同前必须先更新 `docs/backend/contracts/`，并在 `integration-status.md` 标记对其他分支的影响。

## 5. 分支协作流程

1. 后台总控从已验证的整合基线创建功能分支。
2. 功能分支开始前阅读 `docs/backend/README.md`、相关合同和自己的 handoff。
3. 功能分支只修改本工作域及必要的公共合同。
4. 完成后更新自己的 handoff，并在 `integration-status.md` 写入测试结果、提交和整合注意事项。
5. 后台总控合并功能分支，解决公共合同和数据库迁移冲突。
6. 后台总控运行完整 Python、前端、PowerShell 合同及真实链路冒烟测试。
7. 只有对全项目或前端有影响的结果，才摘要写入全项目总交接。

Git 分支之间的文件不会自动实时同步。共享文档更新后必须提交；其他分支需要合并或变基到新的后台总控基线后才能看到更新。

## 6. 任务分配规则

用户提出后台需求时，先按主要责任选择一个功能分支：

- “审核页面增加字段或按钮”进入 `card-review`；
- “上传文件、来源批次或去重”进入 `source-upload`；
- “PDF、XMind、MinerU、页码识别错误”进入 `source-processing`；
- “模型没有提取对、Dify 工作流或密钥问题”进入 `dify-integration`；
- “假名、reading 或读音复核”进入 `reading-review`；
- “App 读取不到发布卡片”进入 `learning-api`；
- 跨两个以上工作域的需求由 `admin-control` 先拆任务，再分别实现和整合。

如果一个任务修改了另一个工作域的核心逻辑，应停止扩张范围，在 `integration-status.md` 记录依赖，并交给对应功能分支完成。

## 7. 首次拆分原则

本次只拆分文档和建立协作规则，不立即移动生产代码，也不删除超长总交接。这样不会破坏当前可运行后台，也不会因为机械移动文件制造大量导入路径和合并冲突。

历史章节保留原样。首次整理时从总交接提取“当前有效状态”写入各后台 handoff，并用链接指向历史章节，而不是复制全部历史流水账。

## 8. 验收标准

- 全项目总交接仍存在，前端分支可继续从中获得跨模块信息；
- 后台开发者能从 `docs/backend/README.md` 找到唯一阅读入口；
- 每个后台工作域有且只有一个主要 handoff；
- 公共 JSON、任务、审核、来源合同有明确归属；
- `integration-status.md` 能说明各分支是否可合并、依赖谁以及验证状态；
- 不移动生产代码，不改变当前后台运行结果；
- 后续后台需求可以按责任直接分配到对应功能分支。
