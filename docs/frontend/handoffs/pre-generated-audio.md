# 学习端预制音频交接

- 状态：`ready_for_integration`
- 基线：`main@f904b55`
- 分支：`feat/audio-management`
- 提交范围：`9123b6d..HEAD`；交接完成时无计划内未提交修改

学习端现在优先播放后台已审核发布的 MP3。标题按钮消费学习 API 的 `card.audio.title.url`，其源字段是 `content.reading`；例句按钮消费 `usage.example.audio.url`，其源字段是 `example.ja`。页面不负责文本清洗或 TTS，也不朗读中文和 `example.reading`。

播放器封装在 `frontend/lib/audio-player.js`。同一时间只播放一段；点击另一处会停止上一段，再次点击当前按钮会停止；切卡、切换 usage 面板、离开页面会停止。播放完成、失败或 Promise 被拒绝均恢复按钮状态，不让异常破坏页面。没有已发布 URL 时按钮保持禁用并显示“暂无可用音频”。

这条播放链路与设备 Web Speech API、未来其他音频来源解耦。后续更换开源模型只需由后台生成并发布同样的媒体元数据，不需要重写卡片组件。

iPhone Safari 需要用户点击后才能播放；局域网测试必须让手机访问电脑的 LAN 地址，并保证后台公开媒体 URL 同源可达。前端 Node 全量回归为 `134 passed`。自动测试不能代替真机验收，目前尚未记录 iPhone 设备、Safari 版本、标题／例句播放、停止及切卡结果，也尚未交给前端总控合并。
