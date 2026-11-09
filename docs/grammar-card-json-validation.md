# 语法卡 JSON 基础层验证报告

日期：2026-09-28
分支：`feat/grammar-card-json`

## 本次完成内容

- 建立 JSON 1.0 Schema，严格约束固定字段、枚举、空值和数组类型。
- 扫描教材必须包含 `N1`–`N5` 等级和大于等于 1 的书本印刷页码。
- `needs_review` 必须附带至少一条具体问题。
- 建立稳定卡片 ID：变体顺序和重复项不影响 ID，不同来源保持不同 ID。
- 建立 MinerU Markdown 与 XMind 直读的统一中间数据层。
- MinerU 清理会去掉 Base64 图片和 Markdown 表格，保留标题、正文和多条例句供后续模型选取；表格后有可疑说明时生成复核警告。
- XMind 保留节点顺序和完整路径，保守忽略明确的“变形表/活用表”分支。
- 建立版本化的 Dify/语言模型提取指令和本地 CLI。

## 自动测试结果

- 卡片 JSON 与适配器：21 项 Python 测试全部通过。
- 原有 MinerU 安装、预检、页码、清理、文件校验和 API 契约：9 份 PowerShell 测试全部通过。
- `git diff --check`：通过。
- 源 PDF、XMind 和生成结果均未进入 Git。

## 真实资料只读试跑

| 输入 | 中间块数 | 警告数 | 结果 |
| --- | ---: | ---: | --- |
| 普通 PDF 的 MinerU Markdown 样本 | 3 | 0 | 成功 |
| 扫描教材的 MinerU Markdown 样本 | 15 | 0 | 成功 |
| `综合1知识点.xmind` | 521 | 14 | 成功，无标题节点已记录警告 |
| `综合2知识点.xmind` | 60 | 0 | 成功 |

试跑输出位于已忽略的 `output/cards/intermediate/`，仅用于本地检查。

## 用法

```powershell
.\scripts\cards\cards.ps1 prepare-mineru ".\output\example.md" --title "第三册12课重点语法" --type ordinary_pdf --method mineru_text
.\scripts\cards\cards.ps1 prepare-xmind "D:\02日语\综合1知识点.xmind"
.\scripts\cards\cards.ps1 validate ".\output\cards\result.json"
```

## 与 Dify 对接时使用的输入与输出

1. 本地适配器输出中间 JSON。
2. Dify 将该 JSON 作为模型上下文，使用 `prompts/grammar-card-extraction-v1.md`。
3. 模型只输出最终 JSON。
4. 后端或 Dify 调用 `validate` 进行 Schema 校验；不合格内容不进入前端。

## 边界与下一步

本里程碑到此为止只完成本地数据合同、资料预处理和校验，没有安装 Dify、调用 DeepSeek，也没有批量生成正式卡片。下一阶段应在 Dify 中建立“中间 JSON → 模型提取 → Schema 校验 → 待复核/已就绪”工作流。
