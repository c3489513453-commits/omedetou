# 例句语法高亮前端接入交接

更新时间：2026-10-05
来源分支：`feat/example-grammar-highlights`

## 接入对象

本交接提供给前端总控和移动端语法卡片分支。后台学习接口 `GET /api/learning/cards` 的正式响应已升级为 Grammar Card Schema 1.2，每个 `content.usages[].example` 增加 `highlights`。

前端只消费后台发布的范围，不得根据语法标题、`～` 占位符或正文内容自行匹配。

## 正式字段

```json
{
  "ja": "😀これしか方法がない",
  "reading": "これしかほうほうがない",
  "zh": "只有这个办法",
  "highlights": [
    {"kind": "grammar", "group": 0, "start": 4, "end": 6, "surface": "しか"},
    {"kind": "grammar", "group": 0, "start": 9, "end": 11, "surface": "ない"}
  ]
}
```

- `start` 包含，`end` 不包含。
- 偏移单位是 **UTF-16 code unit**，不是 Unicode code point，也不是 UTF-8 byte。
- JavaScript 可直接按 `String.prototype.slice(start, end)` 切分。
- iOS 应按 Swift `String.UTF16View`／`NSString` 的 UTF-16 范围转换后渲染，不能把数值直接当作 Swift `String.Index`。
- `surface` 必须等于相应范围切出的正文；前端可做防御性校验，失败时显示未高亮正文并记录错误，不得改用标题猜测。
- 同一个 `group` 表示一次语法匹配中的连续或不连续片段；同一例句内的重复出现使用不同 group。
- `ja` 为 `null` 时 `highlights` 必定是空数组。

## 前端总控需要调整

1. 学习数据版本门槛从 Schema 1.1 更新为 1.2。
2. 数据标准化层保留 `example.highlights`，多 usage 展开时不得丢失。
3. 例句渲染组件按 UTF-16 半开区间切分正文，并对同一 group 的多个片段使用相同语法强调样式。
4. 保持现有粉红色和下划线视觉，不在本次合同接入中重新设计样式。
5. 增加连续、`しか……ない`、重复出现、emoji／罕见汉字和无高亮数据的前端测试。
6. 更新移动端工作树的 `docs/frontend/features/card-learning.md`：其中“Unicode code point”只是旧候选建议，必须替换为本合同的 UTF-16 code unit；Schema 1.1 说明也必须升级为 1.2。

## 验收边界

- 后台管理端负责人工查看、修正和发布范围。
- 学习端接口只返回已发布且通过 Schema 1.2 与高亮语义校验的卡片。
- 前端验收应使用包含 emoji、分离语法和重复语法的真实 1.2 响应，确认范围没有跨端偏移。
- 正式 Dify 工作流未部署、卡片尚未重新发布时，学习端可能暂时没有可展示的 1.2 卡片；这不是前端回退到标题匹配的理由。
