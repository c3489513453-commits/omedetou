# 本地预制音频后台交接

- 状态：`integrated`
- 基线：`main@f904b55`
- 分支：`feat/audio-management`
- 功能提交范围：`9123b6d..2fd4e8d`；主分支合并提交：`cedefd2`
- 声音：AivisSpeech Engine 1.2.0；已试听通过“にせ / Normal”（style ID `1937616896`）、“fumifumi / Normal”（style ID `606865152`）和“TANAKA / Normal”（style ID `1628969216`）

## 功能边界

该功能属于本地后台音频资产管理。卡片发布后，后台按槽位建立待生成资产；服务启动时也会幂等回填升级前已经发布的卡片。标题读取 `content.reading`，例句读取 `example.ja`。标题仅在独立适配层移除或停顿化 `～`、`+`、`／` 等结构符号，不回写 Reading；例句正文与 reading 均不修改。

后台按状态展示整卡，待生成分类只包含确实处于 `pending` 的卡片。该分类支持逐卡勾选、全选、生成所选和一键生成全部待生成卡片；不再提供卡片 ID 或导入批次筛选。生成任务摘要固定放在页面右侧面板，不占用卡片列表。卡片内固定先显示语法标题，再显示各例句，不展示单行驳回、通过、发布或普通生成按钮。

后台从当前 AivisSpeech 已安装模型读取声音，但正式下拉框只暴露已经完成试听确认的 allowlist；2026-10-08 当前为“にせ / Normal” (`1937616896`)、“fumifumi / Normal” (`606865152`) 和“TANAKA / Normal” (`1628969216`)。整卡可换声音重新生成，也可编辑实际合成文本后重新生成。被替换的未发布资产、对应任务项和音频文件立即删除；替换已发布音频时，旧版本只保留到新版本成功发布，随后删除。因此页面不再出现“已过期”分类，也不提供历史回滚。只有整卡发布后的音频会进入学习 API；上传或发布卡片只建立 `pending` 资产，不会自动调用 TTS。

生成由串行后台任务执行，单项失败不会阻断同批其他项，可再次生成失败项。AivisSpeech 和 ffmpeg 均是外部运行依赖，不安装到项目虚拟环境。音频默认写入 `data/audio`，可用 `OMEDETOU_AUDIO_ROOT` 修改；引擎地址与 ffmpeg 路径分别由 `OMEDETOU_TTS_ENGINE_URL`、`OMEDETOU_FFMPEG_PATH` 配置。

## 数据与接口

- 合并时为避开接续练习已占用的 `0005`，音频迁移顺延为 `0006_audio_assets.py`，新增版本化资产、任务和任务项表。
- 管理接口位于 `/api/audio/assets`、`/api/audio/jobs`、`/api/audio/voices` 和 `/api/audio/cards/{card_id}/*`；整卡通过、发布会先校验本卡全部当前槽位，任一项状态不符时不会部分更新。预览仅供后台，公开媒体仅允许已发布版本；历史回滚接口已移除。
- 学习 API 以响应投影方式增加可选音频元数据，不修改卡片发布快照，也不给 Grammar Card Schema 增加 URL 字段。
- 公开音频 URL 是本地服务地址；正式部署时需保证手机可访问同一后台主机。

## 验证与未完成项

自动测试覆盖资产同步、旧发布卡启动回填、待生成状态隔离、勾选与批量生成、文本适配、重试与恢复、替换资产及文件清理、状态和版本冲突、学习端投影、媒体交付及完整端到端工作流。最终验证：Python `243 passed, 20 subtests passed`；前端 Node `137 passed`；Python 编译检查及 `git diff --check` 通过。

后台管理接口与未发布试听沿用项目“仅本机访问”的安全边界，没有新增账号鉴权；公开媒体端点仍只允许 `published` 资产。若未来把后台绑定到局域网或公网，必须先增加统一管理员认证，不应只依赖不可猜测 URL。

2026-10-08 已在隔离运行数据库接通真实 AivisSpeech Engine 1.2.0 和 FFmpeg 9.0.2，使用“にせ / Normal”完成 3 条真实音频生成，失败计数归零；尚未进行整批压力测试、逐卡发音审核和 iPhone Safari 同 Wi-Fi 验收。功能分支不得标为 `integrated`，需由后台总控合并、迁移、重启并在真实数据库冒烟。

## 用户验收（2026-10-08）

用户已在本机后台完成页面验收，确认待生成分类、卡片勾选／全选、生成所选、一键生成全部、右侧任务面板以及精简后的声音管理流程可以使用。验收时 AivisSpeech Engine 已连接，后台只暴露三项已确认声音；真实库中的旧 `stale`／`archived` 音频记录及对应文件已按新规则清理。用户随后明确授权将 `feat/audio-management` 合并到 `main`。

合并前功能提交为 `eacdef9`，验收记录提交为 `2fd4e8d`。功能分支完整回归为 Python `243 passed, 20 subtests passed`、前端 Node `137 passed`。2026-10-08 已由 `cedefd2` 合并到 `main`；整合时同时保留接续练习，并将音频迁移从冲突的 `0005` 顺延为 `0006`。合并态完整回归为 Python `314 passed, 20 subtests passed`、前端 Node `141 passed`。

正式主后台已从 `main` 重启在 `127.0.0.1:8766`。项目内置迁移将正式 SQLite 更新到 Alembic `0006`，确认存在 `audio_assets`、`audio_jobs`、`audio_job_items` 三张表；现场冒烟确认 AivisSpeech 可用、3 个审核声音可见、12 条已发布卡片音频进入待生成，同时接续练习接口继续可用。
