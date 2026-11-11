# 表格型资料预处理与空结果恢复

## 实际故障

用户批次 17 / 任务 21，上传一页图片包装 PDF（文件有 29 行语法和中文含义，无可用文字层）。原 OCR Markdown 完整包含表格，但 prepare_mineru_markdown 的旧规则删除所有管道表格行，中间 JSON 仅剩中文标题。管理员允许输入后 Dify 返回 cards:[]，旧流程创建空批次并标记 COMPLETED，导致知识卡片页所有计数为 0。

## 修复

- Markdown 预处理保留表格行及单元格，不再把表格当噪音删除；仍过滤内嵌 data:image。
- Dify 正式卡和复核候选均为空时，在创建批次前失败，提示未提取到可导入语法，不再空成功。
- 旧 COMPLETED 且 summary 明确 imported=0/card_count=0/conflicts=0 的空任务在记录页显示异常和重试入口。重试前再查询实际批次卡片，若已存在卡片则拒绝按空任务重跑。
- 重试将旧空 intermediate/candidate/final/review artifacts 复制归档，再从识别整理阶段恢复，避免继续复用被删表格的中间 JSON。不覆盖已有有效卡片、不重新发布内容。
- 空任务只提供重试，不误导进入教材后续接续/音频恢复。

## 验证

- 原 OCR 29 行在修复后中间 JSON 中全部保留。
- 使用原始表格前两行，当前 Dify API 隔离调用成功提取 2 张候选，通过 Schema，未编造材料不存在的例句；未导入正式数据库。报告 `.tmp/table-upload-check/report.json`。
- cards/workflow/processing/records/source adapters 165 项及 40 子测试通过，含空输出不建批次、旧空任务可恢复、归档及只读异常投影。
- 本地后台已备份并重启启用；42 张数据库表无改变，报告 `.tmp/table-upload-enable-20261110/report.json`。真实记录只读核对 job 21 返回 failed/card_count 0/can_retry true/can_resume false。

现有任务未自动重跑；在「资料解析 → 任务与导入记录」对应任务点「从失败步骤重试」即可。材料只有语法与含义，缺接续/例句仍需按原文缺失处理，不能承诺自动补齐成全就绪发布。
