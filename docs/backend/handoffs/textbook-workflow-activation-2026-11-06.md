# 正式本机工作流启用与教材232恢复（2026-11-06）

用户明确要求将已验收的最新版Dify接到当前后台，并反馈同一PDF上传失败。本轮已启用，不再停留在独立测试环境。

## 启用结果

- 正式接续Dify应用保持 `299e5ab4-d448-4727-968e-8c451d05bc2b`，保留原API密钥，无需用户重新填写。
- 将前轮已通过真实材料验收的工作流图启用为该原应用的新版本。新旧版本均保留；没有替换、删除原应用。
- 旧发布版本 `d809ab50-1d72-43b4-9ab3-d94614e7f10f`；新发布版本 `41a9f798-ca26-4729-9492-f582422e2664`。
- 新图SHA256 `96e92e70a83b0b3850b884d87e66918b8e5569cbb7195a2b9386a6cb8b67a2fc`，与前轮通过验收的独立工作流图完全相同。
- 使用原密钥读取真实 `/parameters`，已确认包含 `example_reading`、`example_zh`、`grammar_meaning_zh` 等新版输入。
- 原语法Dify密钥与工作流保持不变，实际重新生成5张完整卡片通过校验，连接正常。
- 已重启当前8766后台，使上一轮的原生PDF文字提取、高亮裁剪与接续保存修复生效；原4173前端继续运行。后台健康检查及TTS健康检查正常，未替换用户登录会话。

## 用户本次失败的原因与恢复

教材 `232`（`d21eeae54f3e47689cee800cc6499236`），上传任务16。

本次失败发生在接续生成之前：旧后台进程使用修复前的解析和候选处理逻辑，漏掉“を通して”的例句，第一条例句还残留其它例句的高亮标记；导入5张卡时仅1张通过发布。与此同时正式接续Dify也确实还是旧约定。因此只更新密钥/工作流、不重载后台修复，不能解决这次失败。

恢复方式：读取用户指定的原PDF，核对SHA256后，用新版原生文字层与现有语法Dify重新生成候选，经过相同最终Schema/读音/高亮校验；按语法名一一匹配到原5张卡片，通过正常草稿保存、发布接口修复。保留原卡片ID、教材ID、来源、用户填写的名称/简介/颜色，不重新导入，不创建重复教材。保持原文未标等级，没有推测JLPT等级。

正常发布过程清除任务16失败状态，并在正式后台自动调度新版接续Dify和默认TTS。最终正式 `/api/textbooks` 状态为：

| 项目 | 结果 |
| --- | --- |
| 教材状态 | ready，可选择学习 |
| 知识卡 | 5张，原5个ID不变 |
| 接续题 | 5道，全部发布，读音/翻译/含义字段完整 |
| 音频 | 10段，全部发布，默认にせ/Normal（1937616896） |
| 上传任务16 | completed，error_summary为空 |

10段音频逐一通过真实HTTP下载、SHA256、非零时长、默认音色检查以及ffmpeg解码。当前用户需刷新页面读取从失败恢复后的状态，无需再次上传这份材料。

## 数据保护与验证

- 启用前使用SQLite在线备份API备份至 `.tmp/enable-workflow-20261106/before.sqlite3`，并保存原Dify导出（不含明文秘密）与版本指针。
- 全部其它25张知识卡逐行核对保持不变；`232`保留原5个ID，无重复导入。
- 以下10张学习状态表的行数和完整内容摘要与启用前完全一致：`comprehensive_rounds`、`practice_sessions`、`practice_session_items`、`learning_day_summaries`、`puzzle_rewards`、`user_wrong_answers`、`user_puzzle_progress`、`user_preferences`、`user_textbook_plans`、`user_textbook_selections`。
- 没有清空学习记录、重开轮次，未登录或替换用户的已有设备会话。
- 当前相关回归：`tests/cards/test_candidate.py tests/admin/test_source_adapters.py tests/admin/test_connection_api.py`，37通过。
- 本轮没有新增业务实现代码，没有提交、合并Git分支；本轮授权的正式本机服务与Dify配置启用已经完成。
- 真实证据：`.tmp/enable-workflow-20261106/activation-report.json`、`dify-activation.json`、`recovery-final.json`、`existing-private-cards-before.json`、`backend.log`，及逐段解码音频。密钥未输出到日志或本文。

前轮完整浏览器学习、教材切换、后台修改及独立账号隔离验收见 [真实材料验收](textbook-real-upload-acceptance-2026-11-06.md)。
