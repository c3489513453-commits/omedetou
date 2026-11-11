# おめでどう

本项目用于把日语语法 PDF、扫描教材和思维导图整理成“一条语法一张卡片”的结构化数据。

当前已经提供本地管理后台，可把普通 PDF、扫描 PDF 和 XMind 自动经过本地解析、Dify 清洗、JSON 校验后导入 SQLite，并在知识卡片页面人工核验。

## 当前 App 功能

- 学习端支持教材切换、个人定制教材、多材料追加与等级归档，各教材分别保留学习进度与每日计划。
- 卡片、含义、接续和综合学习按实际开放的类型运行，包含语法列表、收藏、考试频次／出处展示以及学习日与拼图统计。
- 后台可上传 PDF、图片、Word 和 XMind，选择解析或一站式生成；可查看各环节状态，分别校验卡片、重试接续、试听或重新生成音频，并管理教材上架和语法发布。
- 账号支持最多 3 台设备同时登录。第 4 台替换最久未使用的登录；退出当前设备不会删除学习数据。

本机可运行 `scripts/start-omedetou.ps1` 启动项目，学习端默认地址为 `http://127.0.0.1:4173/`，后台为 `http://127.0.0.1:8766/`。前端操作见 [前端说明](frontend/README.md)，解析与服务配置见 [操作指南](docs/admin-source-processing-operator-guide.md)。

仓库保存源码、数据库迁移、应用资源与交接文档；本地账号数据库、上传材料、解析结果、音频运行数据、服务密钥和临时验证文件不随代码上传。新环境需安装依赖并配置自己的解析、Dify 与 TTS 服务。

## 本地管理后台

```powershell
cd "D:\02日语\おめでどう"
& "D:\02日语\おめでどう\.venv-admin\Scripts\python.exe" -m uvicorn "omedetou_admin.app:create_app" --factory --app-dir src --host 127.0.0.1 --port 8766
```

浏览器打开 `http://127.0.0.1:8766/`。详细操作、Dify 配置、扫描页码规则和失败重试说明见 [后台资料解析操作说明](docs/admin-source-processing-operator-guide.md)。

## 本地 MinerU 前置检查

在 PowerShell 中运行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/preflight.ps1
```

检查通过需要：

- Python 3.12；
- D 盘至少 25GB 可用空间；
- 本机端口 `127.0.0.1:8000` 未被占用。

运行数据、模型缓存和解析结果保存在项目目录内，但不会提交到 Git。

## 安装 MinerU

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/install.ps1
```

脚本会创建 `.venv`，安装兼容的 MinerU 4.x，并把 MinerU 状态保存在 `data/mineru-home`。脚本可以安全地重复执行；下载中断后重新运行即可继续。

## 启动本地 API

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/start-api.ps1
```

服务只监听本机地址：

- 健康检查：`http://127.0.0.1:8000/v1/health`
- 接口文档：`http://127.0.0.1:8000/docs`

另开一个 PowerShell 窗口可以运行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/check-api.ps1
```

在启动 API 的窗口按 `Ctrl+C` 可以停止服务。若端口 8000 已被使用，启动脚本会停止并保留现有服务。

## 本地目录

- Python：`runtime/python312`
- 虚拟环境：`.venv`
- MinerU 状态与模型缓存：`data/mineru-home`
- 临时上传：`data/mineru-uploads`
- 解析结果：`output/mineru`

这些目录均为本地运行数据，不进入公开 Git 仓库。

## 解析一份 PDF

普通可复制 PDF：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/parse-file.ps1 `
  -SourcePath "D:\资料\语法.pdf" `
  -SourceType ordinary_pdf
```

扫描教材：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/parse-file.ps1 `
  -SourcePath "D:\资料\扫描教材.pdf" `
  -SourceType scanned_pdf
```

默认解析整份文档。测试时可加 `-Pages "24-28"` 只处理指定页。结果写入 `output/mineru/<资料类型>/`。脚本默认从 ModelScope 获取免费模型，更适合当前网络环境；如有需要可加 `-ModelSource auto` 切换自动选择。

XMind 原文件不需要导出 PDF。项目已经确认可以直接读取 `.xmind` 内的树结构，后续会为它增加单独的转换工具，以更准确地保留课程、语法点、说明和例句的父子关系。

详细测试结果见 [MinerU 本地解析验证报告](docs/mineru-validation.md)。

## 语法卡 JSON 工具

命令行工具可单独把 MinerU Markdown 或 XMind 整理成中间 JSON，并按文档声明校验最终卡片 JSON 1.0 或 1.1；管理后台已经在此基础上接通本地 Dify 工作流和 SQLite 导入。新处理链路使用 Schema 1.1，为语法标题和每条日文例句生成用户可见的 `reading`。

```powershell
.\scripts\cards\cards.ps1 prepare-mineru ".\output\example.md" --title "第三册12课重点语法" --type ordinary_pdf --method mineru_text
.\scripts\cards\cards.ps1 prepare-xmind "D:\02日语\综合1知识点.xmind"
.\scripts\cards\cards.ps1 validate ".\output\cards\result.json"
```

不指定 `--output` 时，中间文件写入 `output/cards/intermediate/`。默认不覆盖已有文件；需要覆盖时加 `--force`。旧数据合同见 `schemas/grammar-card-v1.schema.json`，带 reading 的新合同见 `schemas/grammar-card-v1.1.schema.json`，Dify 提取指令见 `prompts/grammar-card-extraction-v1.md`。

## Dify 语法提取工作流服务

运行 Dify 工作流前，启动本地校验服务：

```powershell
.\scripts\workflow\start-api.ps1
```

完整操作步骤见 `docs/dify-grammar-workflow-operator-guide.md`。
