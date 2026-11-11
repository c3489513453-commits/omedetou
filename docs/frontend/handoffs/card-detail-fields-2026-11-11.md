# 各学习入口统一收藏、读音与来源信息

## 最新调整：接续、变形标签对齐

胶囊标签增加了边框/内边距且字号较小，原网格顶部对齐导致文字基线比后文低约2.19px。`.variants`、`.detail-row--connection` 改为第一行baseline对齐，保留胶囊、字号、列宽和间距；长内容换行时仍对齐第一行。

实际Chromium探针先复现2.19px差值，修复后375/390/430px单行和多行共6例基线差均小于1px，正文起始列一致、无外层横向溢出、无脚本错误、无API写入。相关前端56项通过。证据 `.tmp/card-label-alignment-browser.json`、`.tmp/card-label-alignment-red.txt`、`.tmp/card-label-alignment-green.txt`、`.tmp/card-label-alignment-node.txt`。主样式版本 `20261111-card-label-alignment`，无正式数据变更。

## 最新调整：考试信息移至读音右侧

用户澄清这里的出处指考试出处，教材/材料名称不应出现在该位置。现已完全移除教材/材料名称回退，仅按已发布source.level、source.exam_frequency.count及sources显示。等级、次数、真题出处位于读音/音频这一行右侧，长出处在右侧区域换行；缺省不补提示或教材名。截图「～という」的当前学习快照与草稿均没有exam_frequency，只读核对后保持原样，不做未授权回填。

先复现2项回归失败，再修复。完整前端655项通过；真实App隔离浏览器验证375/390/430px读音左、考试信息右、无横向溢出，收藏和失败重试仍正常，真实写入0。版本 `20261111-inline-exam-evidence`；报告 `.tmp/inline-exam-evidence-browser.json`、日志 `.tmp/inline-exam-evidence-front.txt`、截图 `.tmp/inline-exam-evidence-390.png`。以下为初次实现历史记录，以本段为准。

原来只有语法列表的详情通过额外拼接按钮实现收藏，普通卡片、含义、接续和综合的详情未共用。标题reading受show_reading控制，关闭设置后详情仅剩音频图标。source.level和source.exam_frequency已保留在模型中，但卡片未展示。

## 当前行为

- 标题右侧统一使用小星标；下方是语法reading、音频按钮，再用小字显示等级、考试次数、教材/材料来源及真题出处。缺少的数据省略，内部private:范围不作为可见教材名。
- 完整详情始终显示有值的reading；题目和简览仍遵守show_reading。设置标签改为「练习与简览显示读音」。例句reading仍不展示，例句音频继续使用日文原文。
- 卡片、含义、接续、综合和独立含义入口使用共享收藏绑定器。语法列表复用同一星标组件，继续使用列表自身的收藏状态，避免重复绑定保存。
- 收藏按父卡片ID写入既有账号接口；多用法同步状态，按教材合并加载。账号切换清空缓存，旧账号迟到的读/写响应不改变新账号。
- 状态未知时不盲写，错误可重试，保存失败保留先前值；不增加成功提示。更新星标不重绘卡片、不改变阅读位置、不推进题目、不计错次。按钮拖动不切卡。

主要实现：`components/grammar-card.js`、`lib/card-favorites.js`、`app.js`、`lib/grammar-library.js`、`styles/app.css`。没有更改后台结构、生成规则、发布状态或正式数据。

## 验证

先复现缺读音、收藏和元数据的回归失败，再修复。完整前端655项，收藏/发布边界相关后端17项通过。日志 `.tmp/card-details-final-front.txt`、`.tmp/card-details-back.txt`。

隔离浏览器运行真实App并拦截全部API：关闭读音设置时简览隐藏、详情显示；按父ID收藏/取消、失败重试；点击不切卡；语法列表只有一个星标且每次只保存一次。375/390/430px无外层横向溢出，星标与标题同排。页面错误0、意外写请求0，真实数据写入0。报告 `.tmp/card-detail-fields-browser.json`，截图 `.tmp/card-detail-fields-375.png`、`.tmp/card-detail-fields-390.png`、`.tmp/card-detail-fields-430.png` 使用合成验收内容。

前端入口及主样式版本 `20261111-card-detail-fields`，本机已提供新文件，现有页面刷新一次加载。无迁移或后台重启，未上传、生成、发布或修改正式记录。保留现有工作区，无提交、推送、合并或对外发布。
