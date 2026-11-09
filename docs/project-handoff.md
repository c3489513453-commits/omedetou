# 日语语法卡学习 App 项目交接文档

更新时间：2026-09-28  
项目目录：`D:\02日语\おめでどう`  
当前主分支：`main`

## 1. 项目目标

本项目计划制作一个日语语法学习 App，主要流程如下：

1. 读取普通 PDF、扫描教材和 XMind；
2. 自动识别其中的日语语法知识；
3. 转换成统一 JSON；
4. 一张学习卡片对应一个语法点；
5. 将 JSON 提供给前端展示；
6. 后续支持用户上传 PDF 或图片并自动生成卡片；
7. 最终部署到云服务器并开源到 GitHub。

## 2. 已完成内容

### 2.1 MinerU 本地环境

- MinerU 版本：4.0.8；
- Python 版本：3.12；
- 本地模型已下载；
- 普通 PDF 解析通过；
- 扫描教材 OCR 解析通过；
- MinerU 本地 API 已验证；
- 9 项自动测试全部通过；
- MinerU 相关代码已合并到本地 `main` 分支。

MinerU 验证报告：

`docs/mineru-validation.md`

### 2.2 三类资料的处理路线

#### 普通 PDF

首批目录：

`D:\02日语\综合3`

当前已找到：

- 第三册第 10 课语法；
- 第三册第 11 课语法；
- 第三册第 12 课语法；
- 第三册第 14 课语法；
- 第三册第 15 课语法；
- 第三册第 16 课语法。

第 13 课尚未提供，不进入首批处理。

处理路线：

```text
普通 PDF → MinerU 文本解析 → AI 整理 → JSON
```

#### 扫描教材

文件：

`D:\02日语\复习资料\【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】.pdf`

处理路线：

```text
扫描 PDF → MinerU OCR → AI 校对整理 → JSON
```

扫描教材的来源必须包含：

- 书本实际印刷页码；
- `N1`、`N2`、`N3`、`N4`、`N5` 中的一个等级。

最终 JSON 不保存 PDF 文件内部页序号。

#### XMind

文件：

- `D:\02日语\综合1知识点.xmind`；
- `D:\02日语\综合2知识点.xmind`。

处理路线：

```text
XMind 原文件 → 直接读取内部树结构 → AI 整理 → JSON
```

XMind 不先导出 PDF。原始 XMind 能更准确地保留课程、语法点、说明和例句之间的层级关系。

## 3. JSON 1.0 规则

正式设计规范：

`docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md`

实施计划：

`docs/superpowers/plans/2026-09-28-grammar-card-json-foundation.md`

### 3.1 总体结构

一个资料文件输出一个 JSON 文件，内部通过 `cards` 数组保存多张语法卡。

每张卡片分为三部分：

- `content`：前端需要展示的学习内容；
- `source`：来源和溯源信息，默认不展示；
- `review`：识别质量和人工复核信息，默认不展示。

### 3.2 主要字段

- 语法名称：`grammar`；
- 变体：`variants`；
- 多个用法：`usages`；
- 含义：`meaning`；
- 接续：`connection`；
- 固定搭配：`collocations`；
- 日文例句：`example.ja`；
- 中文翻译：`example.zh`；
- 注意事项：`notes`；
- 来源：`source`；
- 复核信息：`review`。

### 3.3 内容规则

- 同一含义的多个形式放入 `variants`，保持为一张卡片；
- 同一语法的多个不同用法放入 `usages`，仍然只生成一张卡片；
- 每个用法只选择第一组日文例句和中文翻译；
- 日文例句和中文翻译分开保存；
- 没有的文字字段填写 `null`；
- 没有的列表填写 `[]`；
- AI 不得编造原资料没有的例句、接续、注意或固定搭配；
- OCR 无法确认时标记为 `needs_review`；
- 动词和形容词变形表、目录表格直接忽略；
- XMind 中无法可靠区分含义、接续、注意和固定搭配的内容，统一放入 `meaning`。

## 4. 当前主任务

当前主任务负责建立“JSON 数据基础”，暂时不安装 Dify，也不开发正式前端。

待实施内容：

1. 建立机器可校验的 JSON Schema；
2. 编写 JSON 自动校验器；
3. 实现稳定的卡片 ID；
4. 实现普通 PDF 和扫描 PDF 的 MinerU 中间数据转换；
5. 实现 XMind 直接解析；
6. 编写 Dify 使用的语法提取提示词；
7. 提供适合本地操作的简单命令；
8. 使用真实资料生成中间结果并验收；
9. JSON 基础通过后，再与 Dify 工作流对接。

建议执行方式：原生执行。上述步骤前后依赖明显，按顺序完成更稳定。

## 5. 并行任务划分

为了避免不同分支互相覆盖，建议使用三个独立 Git 分支或工作区。

### 5.1 分支 A：JSON 数据基础

负责：

- JSON Schema；
- JSON 校验器；
- MinerU 结果整理；
- XMind 解析；
- 稳定卡片 ID；
- AI 提取提示词；
- 测试样本和验收。

不负责：

- 安装 Dify；
- 配置 DeepSeek；
- 正式前端页面。

主要文件范围：

- `schemas/`；
- `src/omedetou_cards/`；
- `scripts/cards/`；
- `prompts/`；
- `tests/cards/`；
- JSON 相关说明文档。

### 5.2 分支 B：Dify 与 DeepSeek

负责：

1. 检查 Windows、Docker Desktop 和 WSL2 环境；
2. 在本机安装并启动 Dify；
3. 配置用户已有的 DeepSeek API 账户；
4. 使用简单文本完成一次模型调用测试；
5. 验证 Dify 容器访问 Windows 本机 MinerU 的方式；
6. 输出安装说明、启动停止方法和验证结果。

开始前应阅读：

- `docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md`；
- `docs/superpowers/plans/2026-09-28-grammar-card-json-foundation.md`；
- `docs/mineru-validation.md`。

约束：

- 暂时不要修改 JSON Schema；
- 暂时不要实现最终语法提取工作流；
- 可以使用模拟 JSON 验证 Dify；
- DeepSeek API Key 只能保存在本地环境变量或 Dify 密钥配置中；
- API Key、`.env`、密码等不得提交到 Git；
- 不得把 Dify 或 MinerU 暴露到公网；
- 不修改前端代码；
- 运行数据、上传文件、模型和日志必须排除在 Git 之外；
- Dify 在 Docker 中访问 Windows 本机 MinerU 时，需要重点验证 `host.docker.internal:8000`，不能默认使用 `127.0.0.1:8000`。

可直接交给该分支的任务说明：

```text
请在项目 D:\02日语\おめでどう 的独立 Git 分支或独立工作区中，负责本地 Dify 安装和 DeepSeek API 接入。

先阅读：
- docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md
- docs/superpowers/plans/2026-09-28-grammar-card-json-foundation.md
- docs/mineru-validation.md

完成本地 Dify 安装、DeepSeek 模型连通性测试，以及 Dify 容器访问 Windows 本机 MinerU 的网络验证。不要修改 JSON Schema，不要实现最终语法提取工作流，不要将任何 API Key、密码或 .env 文件提交到 Git，也不要把服务暴露到公网。
```

### 5.3 分支 C：前端页面设计

负责：

1. 语法卡列表页；
2. 单张语法卡详情；
3. 多个 `usages` 的展示方式；
4. 语法名称、变体、含义、接续、固定搭配、第一条例句和注意事项；
5. 默认隐藏来源，通过“查看来源”展开；
6. `needs_review` 状态的轻量提示；
7. 手机优先的碎片化学习体验；
8. 上传 PDF、图片或 XMind 的入口原型，但暂时不实现真实上传。

开始前应阅读：

`docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md`

约束：

- 使用符合 JSON 1.0 的模拟数据，不等待后端；
- 前端只把 `content` 作为主要学习内容；
- `source` 默认不展示；
- `review` 仅用于状态提示；
- 不得自行修改 JSON 字段及字段含义；
- 暂时不接入真实 API；
- 暂时不实现账号、支付、社区和云同步；
- 页面代码必须位于独立分支或工作区；
- 不修改 MinerU、Dify 和 JSON 转换工具。

可直接交给该分支的任务说明：

```text
请在项目 D:\02日语\おめでどう 的独立 Git 分支或独立工作区中，负责日语语法卡 App 的前端页面设计。

先阅读 docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md。

使用符合 JSON 1.0 规范的模拟数据，优先设计手机端语法卡列表、卡片详情、多用法展示、来源展开、待复核提示和上传入口原型。暂时不接真实 API，不实现账号、支付、社区或云同步，也不要修改 JSON Schema、MinerU 或 Dify 配置。
```

## 6. 后续汇合方式

三个方向可以并行推进：

- JSON 分支实现真实数据合同和转换工具；
- Dify 分支完成本地安装与 DeepSeek 连通性验证；
- 前端分支根据 JSON 1.0 使用模拟数据完成页面设计。

完成后按以下流程汇合：

```text
MinerU / XMind
    ↓
统一中间数据
    ↓
Dify / DeepSeek
    ↓
JSON 1.0
    ↓
前端语法卡
```

汇合时需要验证：

1. Dify 的输出能通过 JSON Schema 校验；
2. 前端能直接读取 `cards` 数组；
3. 普通 PDF、扫描教材和 XMind 均能进入同一数据结构；
4. 来源和待复核信息不会误显示为主要学习内容；
5. API Key、原始资料、模型、上传文件和生成结果没有进入 Git。

### 6.1 学习前端的数据边界

移动端知识卡的最新字段要求见 `docs/backend-grammar-card-contract.md`。后端需要特别注意：

- `review` 和 OCR 质检信息只进入管理端，不展示在学习卡片中；
- 缺失值使用 `null` 或 `[]`，不得用“资料未提供完整例句”等占位文案代替学习内容；
- `notes` 只保存面向学习者的注意点；
- 日中例句都缺失时，前端保留该用法的含义、接续和常用形，但不渲染例文面板。
- 来源字段保留给右上角分类/筛选功能使用，不在当前知识卡底部展示。

## 7. 当前建议的下一步

1. 主任务开始实施 JSON 基础计划；
2. Dify 分支并行安装 Dify 并接入 DeepSeek；
3. 前端分支使用 JSON 1.0 模拟数据设计页面；
4. 三个分支分别完成测试和审阅；
5. 合并前检查共享文件冲突；
6. JSON 基础、Dify 和前端全部验证通过后，再实现完整自动化工作流。
