# Grammar Workflow Workbench Implementation Plan

> **For agentic workers:** Use parallel agents for independent semantic update and frontend work; execute backend service inline. Preserve all existing WIP.

**Goal:** 修复中文含义／翻译／例句读音修改后的接续同步缺口，在教材管理内提供逐语法诊断与分阶段修复路径，并说明实际卡片校验标准。

**Architecture:** 稳定语法/用法ID保留，接续额外上下文变更仅在实际重新发布时失效相关题与旧任务，不因启动自动重做全库。新增按需读取的教材流程投影和带卡片版本校验的阶段操作，教材目录折叠加载逐条状态，已有编辑页带返回流程上下文。所有操作只补未完成项，知识卡不自动重提整个PDF。

**Tech Stack:** FastAPI/SQLAlchemy, native JS/CSS, pytest/node:test/Chromium.

**Spec:** 本聊天用户最新请求；`docs/backend/handoffs/input-check-and-recovery-2026-11-06.md` 为当前链路。

## Global constraints

- 不清理工作区、不自动提交/合并/对外发布；测试隔离库/账号，不自动修补正式卡片或重跑正式任务。
- 无DB迁移；已有发布内容、人工音频、用户历史及轮次保留。
- 卡片校验是本地Schema/读音/高亮/来源等发布门禁，Dify负责提取与前置输入检查，不误称能保证语义全对。
- 分阶段进度显示完成/待审核/失败/排队/生成中/阻塞，不编造耗时或百分比。
- 未产生卡片的材料故障单独显示，不能伪造语法名；已删除批次/已移除材料不提供重试。

## Shared API contract

GET `/api/textbooks/{book_id}/workflow-issues?page=1&page_size=10` => `{book_id,items,total,page,pages,page_size,has_running,material_issues}`.
Each item `{card_id,grammar,version_number,source_label,has_problem,completed_stages,total_stages:3,stages:[{key:'card'|'connection'|'audio',label,status,message,errors:[],actions:[],items:[]}]}`.
Status `ready,failed,waiting_review,pending,processing,blocked`.
Action `{key:'publish_card'|'retry_connection'|'publish_connection'|'retry_audio'|'resume',label,link?}`; navigation links for exact card/exercise/audio built by frontend with return_to context.
Stage children for connection `{usage_index,exercise_id?,candidate_id?,status,message}` and audio `{asset_id?,kind,usage_index?,status,message}`.
material_issues `{job_id,filename,status,message,link}` only before card creation or independent unresolvable source failures.
POST `/api/textbooks/{book_id}/cards/{card_id}/workflow-action` body `{action,expected_version}` returns `{message,item}` (fresh grammar projection).

## Tasks

- [x] Semantic update regression: meaning/translation/example reading invalidates related exercises only; unchanged audio reused; unchanged publication reuses; stale in-flight work cannot overwrite current source; startup no bulk mutation.
- [x] Backend grammar workflow projection, precise per-stage causes and stage-specific versioned actions; private ownership/removal/archive/input gate respected; missing audio slots recovered without replacing successful/manual assets.
- [x] Textbook UI expandable problem workflow before metadata, segmented stage progress and exact edit/retry actions, lazy pagination/refresh preserving drafts and late-response safety; exact editors return to prior workbench.
- [x] Targeted/full tests and isolated browser/action verification; startup dry-run and backup comparisons protect formal records; update local service if idle and safe; handoff/standards explanation.

Final evidence: Python688 +40subtests; Node593; isolated real TTS and Dify targeted recovery `.tmp/grammar-workflow-live2/report.json`; local activation and read-only UI `.tmp/grammar-workflow-enable-20261106/report.json` (40 tables unchanged). Handoff `docs/backend/handoffs/grammar-workflow-workbench-2026-11-06.md`.
