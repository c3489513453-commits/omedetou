# Unified Grammar Release Implementation Plan

> **For agentic workers:** Use parallel work for the independent audio reading fix, learning projection and admin interface; root implements release storage and orchestration. Preserve all existing uncommitted work. User has authorized direct completion and routine choices without further confirmation.

**Goal:** 审核通过即可后台生成，知识卡、含义、接续与音频完成后统一开放；reading修改按最新核验来源合成，旧完整学习版本在新版本准备期间保留。

**Architecture:** 新增0018仅创建grammar_releases，按card_id保存学习端live_snapshot和本次prepared_version。现有published_payload作为内部核验生产输入继续兼容生成器；对已加入统一管理的语法，只有live_snapshot可进入学习端。旧数据不回填、不重生，管理员显式审核/生成时接管。现有分项页面仍用于编辑，统一操作集中在教材的“语法管理与流程”，提供全部/问题/待发布/已发布筛选。

**Tech Stack:** FastAPI/SQLAlchemy/SQLite, native JS/CSS, pytest/node:test, real isolated Dify/TTS and Chromium.

**Spec:** 用户本聊天确定“卡片审核通过→后台生成接续和音频→三项全部就绪→整条语法发布给用户”，私人教材完整通过后仍自动开放。

## Global constraints
- 不操作正式教材/作答/轮次；不自动公开发布现有内容；只安全升级本机代码和结构，先隔离验收和备份。无提交/合并/外部部署。
- 普通公共教材审核即自动调度后续生产；准备期间不对用户开放新半成品；统一发布显式确认核对内容。私有教材按原授权全通过自动开放本人。
- 例句音频source保留ja、实际合成优先reading，标题读音也使用最新核验值；有未审核草稿时禁止静默用旧源重新生成。保留人工覆盖。
- 启动不批量换音频指纹、不回填历史release、不重新生成历史任务。
- 新修订准备中保留live card/exercise/audio快照，不因内部版本失效或文件清理删旧学习资源；显式下架/材料移除/删除仍生效。

## Shared interfaces
`GrammarRelease(card_id PK FK cascade, live_snapshot JSON nullable, prepared_version int nullable, auto_release bool, suspended bool, revision int, updated_at)`。
live_snapshot `{card:payload,card_version,connections:[exercise payload],audio:{slot:asset_id},released_at}`。
`grammar_release.released_payload(db,card)` -> live card payload or legacy published_payload; managed not live ->None。
`released_connections(db,card)` -> list exercise payload for managed record, None for unmanaged legacy。
`released_audio_assets(db,card)` -> dict slot:AudioAsset for current live/legacy published slots。
`audio_is_live(db,asset_id)` protects live file/row; `audio_is_released(db,asset)` validates media visibility incl archived live asset。
`ensure_release(db,card,auto_release=False,preserve_live=True)` captures old learning snapshot only once; never commits itself。
`try_auto_release(db,card)` only managed auto_release records; validates complete source/current exercises/files then replaces manifest atomically, no change to histories。
Workflow API GET extends `view=issues|all|pending_release|published` (default issues); row adds `release:{managed,status,message,can_publish,live_version,prepared_version}`, top-level `actions`.
POST actions add `prepare`/`publish_grammar`/`unpublish_grammar`; prepare = validate+internal source publish+target missing generation, never learner release. publish_grammar validates/approves all current resources then swaps live manifest, rejects incomplete/old version. Retain existing phase actions.

## Tasks
- [x] Audio RED→GREEN: reading-dependent audio, stale draft rejection, startup preservation, live asset protection and media guard. User clarified examples remain ja; only title reading controls synthesis.
- [x] Root storage/service RED→GREEN: additive migration, managed source approval, complete manifest release, private automatic completion hooks, no-op duplicate actions, old live snapshot retention, archive/material/input/version guards.
- [x] Learning RED→GREEN: cards/meaning/connection/audio/textbook scope/counts consistently use live versions; old drafts and stale internal pubs cannot leak, owner/removal enforced.
- [x] Admin RED→GREEN: grammar directory view/filter/global state/one action approve+generate and overall publish/unpublish; no misleading standalone public publish for managed grammar; readonly old public awaiting manual generation explicit.
- [x] Review/full tests; isolated real source reading change and full unpublished→generated→unified release→revision switch→owner learning; startup formal data comparison, idle backup local upgrade, docs/handoff.

Evidence: Python722+40subtests, Node601, final summary/learning/release targeted23; real PDF Dify1/connection5/TTS10 then title-onlyTTS1, no formal table changes. Local upgrade adds empty0018 grammar_releases, all old business table hashes unchanged; `.tmp/unified-grammar-enable-20261106/report.json`. Handoff `docs/backend/handoffs/unified-grammar-release-2026-11-06.md`.
