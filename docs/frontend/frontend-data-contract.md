# 前端数据合同

2026-11-05 私有教材生产流程：教材投影增加audio_total/audio_failures，audio_status按实际需合成的标题／日文例句槽位计算；私有教材status仅在解析、接续、音频全部就绪时为ready。上传网络失败由客户端尽力向POST /api/learning/textbooks/upload-failures报告文件元数据，报告成功不等于原文件已接收；完全离线不保证报告。管理端GET /api/textbook-uploads按用户／状态分页，POST /api/textbooks/{id}/retry只恢复未完成任务。详细合同见[一站式交接](../backend/handoffs/textbook-one-stop-2026-11-05.md)。

2026-11-05 教材选择：前端从正式已发布 `GET /api/learning/cards` 按 `source.book_title.trim()` 聚合教材，旧卡才回退 `source.display.trim()`；辅助过滤使用同一解析。当前教材通过本机 `omedetou.learning.current-book` 按账号 ID 记忆，没有新增服务端教材注册表。选择列表卡数按父卡去重；首页轮次和完成数仅从当前教材 `POST /api/learning/comprehensive/start` 恢复，切换不传 `restart`。卡片、含义、接续使用当前教材与本教材等级；综合使用当前教材全部等级。

2026-11-05 拼图综合日期统计：综合state JSON新增study_dates按上海日期记录真正完成的unit IDs，restart保留；API /api/learning/puzzles/{month}新增calendar[].grammar_completed（当天去重）、month_grammar_completed（本月去重）、grammar_statistics_complete。只统计综合双阶段通过，不汇总辅助题数。旧记录无日期时返回null，前端显示“—”；study_dates_unknown_through标记历史缺口截至日期，后续月份不沿用未知日期假数据。学习天数继续复用learning_days_total，奖励规则不变。详见项目总交接2026-11-05拼图日期统计条目。

2026-11-05 个人中心摘要新增：GET /api/me/summary在cumulative_learning_days、puzzle_reward_count之外增加整数memorized_grammar_count。按当前用户综合学习中含义与接续均通过的card_id::usage_index去重，跨教材／轮次不重复计数；综合restart在原state JSON的learned_units保留已完成标识，无新增表。辅助学习不纳入，清空综合记录后归零。旧轮次未保存的历史不推测恢复。前端字段缺失显示“—”，不回退假0。

2026-11-06 辅助学习范围：学习卡和接续题仍从原正式API读取；前端共用 `filterAuxiliaryDeck` 按当前教材及多选等级筛选，任意等级选择都包含该教材的未归档内容，空等级列表是整本。含义／接续开始会话向原 `/api/learning/practice/sessions` 额外传 `book_title`、`levels`，服务端校验归属并恢复进度、补入新进入范围的题。`learning-scope.js` 保存每本教材等级圈选择；综合仍使用整本。私人材料等级、版本化修改与移除合同见 [教材合同](../backend/contracts/textbooks.md)。

更新时间：2026-10-08

正式最高事实来源是仓库 JSON Schema。学习端当前只接受 Grammar Card Schema `1.2`，只请求相对路径 `GET /api/learning/cards`，只消费后台已发布卡片。

## 消费规则

- `content.reading`：显示标题读音；缺失时隐藏相应内容与音频入口。
- `example.reading`：标准化层保留，当前卡片不显示。
- `content.usages[]`：读取层展开为独立展示卡，不改写底层 JSON。
- 展示卡保留 `parent_id`、从 0 开始的 `usage_index` 和稳定展示 ID。
- `example.highlights[]`：按 UTF-16 半开区间验证并展示；无效时整条例句退回普通文本，不猜测。
- `source.level`：当前用于 N1–N5 客户端筛选；`source` 不显示在卡片正文。
- `review`：可在标准化对象中保留，但不得显示在正式学习页。
- 可选空字符串、`null` 和空数组不生成空标题或占位块。
- `card.audio.title` 与 `usage.example.audio`：只消费后台投影的已发布 `url`、`sha256`、`mime_type`；前端不生成 TTS，也不朗读中文或 `example.reading`。

## 接续练习

- 正式接口：`GET /api/learning/connection-exercises`，仅接受 Connection Exercise Schema `1.0` 的已发布快照。
- 正确答案只由 `correct_option_id` 判断，不依赖四个选项的数组位置。
- 首期显示题干 `sentence_before`／`sentence_after`、四个选项、中文翻译和正式解析；审核、生成和形态分析字段不进入学习页面。
- Schema 1.0 当前没有 JLPT 等级。前端使用 `source.card_id` 关联已加载卡片的稳定 `parent_id`，再按卡片 `source.level` 过滤；无法关联的练习不进入任何等级。
- 若后台以后正式投影等级或支持 `?level=`，必须先更新合同和兼容测试，不能静默切换字段来源。

前端不得读取 SQLite、MinerU、XMind、Dify 中间 JSON、草稿管理接口或本地快照作为产品回退。接口错误、非法 JSON、非 1.2 文档和空结果必须分别进入明确状态。

当前后台没有正式的 `?level=` 或稳定教材来源筛选合同；功能分支不得把未知查询参数或 `source.display` 当成正式 ID。旧 Schema 仅可用于工具或迁移，不属于产品运行时兼容范围。

## 练习进度与拼图奖励

- `POST /api/learning/practice/sessions`：提交 `practice_type`、共享 `level` 和正式题目 ID，返回冻结轮次及每题状态；同类型同等级未完成轮次跨天续做。
- 题目完成与整轮完成端点必须幂等。整轮完成响应的 `reward.status` 只接受 `awarded`、`already_claimed_today`、`month_completed`、`month_unavailable`。
- `GET /api/learning/puzzles/current`、`/{YYYY-MM}`、`/months`：只投影已发布完整版本；不得暴露文件路径、草稿或后台审核字段。
- 当前月 `pieces[]` 消费 `piece_id`、行列、`edges`、`image_url`、`acquired`；历史月使用同一数据但按规则方格显示。
- `calendar[].mark`：`thin` 为达到学习日规则，`solid` 为当日获得拼图且已包含学习日含义。
- `learning_days_total` 只统计当前请求月份，不是全部月份累计值。
- 拼图日历、完成数、奖励日和获得块均按当前有效登录账号隔离；不接受查询参数指定其他用户。个人中心摘要仍使用服务端累计值。
- `calendar[]` 同时投影上海自然日 `date`、两类练习完成数 `meaning_completed`／`connection_completed` 和当天获得的 `piece_id`；有练习但未达到学习日规则时 `mark` 为 `null`。
- `pieces[].acquired_date` 使用上海自然日 `YYYY-MM-DD`；未获得块为 `null`。日期与拼图块的联动只使用该正式映射，不根据数组位置猜测。
- 未发布月份返回 `status: unavailable` 和明确提示；未来月份不可访问。前端不使用本地模拟数据补位。
