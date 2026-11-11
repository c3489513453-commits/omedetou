# 标题音频 reading 的旧说明文字清理

标题音频来源为 content.reading；例句音频仍使用 example.ja。本轮补充 TTS 标题适配清理，不批量改写现有卡片 reading，也不重生成已发布音频。

新卡片原有 enrich_card_readings 已先对原 grammar 去除明确词性接续说明与注释，再生成读音。旧 reading 可能仍有「めい词＋」「惯用く」等杂项。新增 clean_title_reading：借助原 grammar 中明确的接续标签，去除旧读音中对应的 + 前缀；对原标题明确说明注释及有限的旧误读形式移除注释，保留手工修正的核心假名及可选音。没有可靠说明的任意文本不作猜测删除。

音频 source_text 继续保留原 reading 供追踪，adapted_text 使用清洗后的文本，再沿用可选音与结构符号适配。只有生成/更新任务才会采用新输入；不影响例句音频及管理员显式音频文本 override。

截图用例：grammar「名词+になくてはならないものである（惯用句）」、reading「めい词+になくてはならないものである（惯用く）」→ TTS 输入「になくてはならないものである」。隔离 FakeEngine 测试确认实际收到该文本，卡片原 published_payload 不变。

reading、audio reading policy、assets、jobs 共 44 项测试通过。已备份并重启本地后台启用，无迁移；42 张表启用前后不变，报告 `.tmp/title-reading-enable-20261110/report.json`，健康检查正常。未进行正式音频生成、卡片编辑或发布。
