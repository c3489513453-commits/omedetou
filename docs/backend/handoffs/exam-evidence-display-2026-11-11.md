# 考试字段已保存但后台未展示

用户反馈新解析语法在后台看不到 `source.exam_frequency`。只读核对最新资料解析任务22「33」：共33条语法，33条草稿均保存了考试次数，例如 `{"count":3}`。本轮问题位于显示层，并非Dify没有提取或入库丢失。出处未提取时不补造 `sources`，示例 `count:4` / `N5-2017.7真题` 不是所有语法的默认值。

## 修复

- 知识卡片详情 → 完整字段检查 → 来源信息下，增加只读「考试信息」，分别展示考过次数和考试出处。
- 教材管理 → 每条语法 → 展开知识卡片，同样展示；流程只读投影增加 `exam_frequency`，取当前已保存草稿来源字段。
- 共用渲染函数。次数0正常显示；只有出处时次数为「未提供」，只有次数时出处为「未提供」，两项都没有时不显示空面板。来源文本经过HTML转义。
- 不恢复此前已移除的考试统计填写表单，不新增起止年份，不修改JSON或在线Dify，不重解析已有资料，不切换任何学习快照。

## 验证

新增前后端回归先复现显示/投影缺失，再修复通过。完整前端648项，相关后端45项通过，覆盖count-only、sources-only、0、缺省和HTML转义及原自动导入保留字段。

实际任务22中的一条语法通过真实后台详情页只读验收，真实流程API返回同一考试信息，知识卡片面板正确展示；页面错误0、写请求0。证据 `.tmp/exam-field-display-browser.json`、`.tmp/exam-field-display-card.png`、`.tmp/exam-field-display-workflow.png`；测试日志 `.tmp/exam-field-display-final-front.txt`、`.tmp/exam-field-display-final-back.txt`。

空闲后备份并重启本机后台，版本 `20261111-exam-evidence-display`。42张表重启前后摘要一致，无迁移、无正式数据变更，报告 `.tmp/exam-field-display-enable-20261111/report.json`。保留工作区已有改动，未提交、推送、合并或对外发布。
