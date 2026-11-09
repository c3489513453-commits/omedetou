# 个人中心与账号流程

2026-11-05 教材圆角、等级条等高与个人统计纯色修订：书籍封面仅在前端cover-art容器增加.35rem圆角并沿用overflow:hidden，图片文件／像素不改；教材组合框和状态框圆角由radius-lg缩至radius-md，透明度仍.68。等级底条外高与选中圆均为1.75rem（28px），取消额外内边距，圆圈居中；按钮可见高度随条调整，通过透明伪元素保留约44px纵向点击范围。羊下名称改米白，选中状态仍由羊轮廓显示，不增加文字胶囊或阴影。

个人首页三项统计恢复粉红数字、深色说明，所有统计字重400；移除个人页新增文字阴影，昵称也取消额外粗体，昵称米白及位置按此前要求保留，邮箱保持深色。菜单原有普通样式不变。修改frontend/styles/app.css、personal-center.css、frontend/index.html两份样式缓存版本、frontend/tests/layout-contract.test.js，以及学习外壳／个人中心说明和本总交接；无业务或数据修改。node --test frontend/tests/*.test.js为529通过、0失败（.tmp/ui-corners-and-colors-full.txt），git diff --check通过。390px本地公共组件fixture渲染已检查：.tmp/ui-corners-colors-learning-390.png、ui-corners-colors-personal-390.png，等级条和圆圈同高、封面圆角正常、统计无描边阴影；这不是正式API真实账号验收，375/430及Safari本轮未复验。正式路径/#/learning和/#/me刷新可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留全部其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 个人页昵称和统计改米白：昵称bottom由.45rem调至.15rem，向下微移约4.8px，并使用--color-surface-card米白；三项统计的数字、学习天数／拼图数量／背诵语法说明同步米白，说明字重600，配轻微深色文字阴影改善浅背景辨识。邮箱、设置菜单及其它页面颜色保持不变。修改frontend/styles/personal-center.css、frontend/index.html缓存版本及本说明／总交接，无业务／数据变更。node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-cream-text-full.txt），git diff --check通过。此轮375/390/430px及Safari真实账号画面未复验；刷新/#/me可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留既有未提交修改，本轮未提交、未合并、未发布。

2026-11-05 头像米白外圈与教材灰绿强调色：个人首页头像4px外圈从纸灰背景令牌改为米白--color-surface-card（#FAF7F1），增强背景交界辨识；学习首页教材信息的进度填充、已选等级按钮背景／边线及键盘焦点统一为主题灰绿--color-accent-deep（#606E68），替换原#173C33／#28543B高饱和深绿，保持米白选中文字。小羊功能按钮及其它页面配色不变。修改frontend/styles/personal-center.css、app.css、frontend/index.html两份样式缓存版本、frontend/tests/layout-contract.test.js及本说明／总交接。node --test frontend/tests/*.test.js为527通过、0失败（.tmp/book-sage-avatar-cream-full.txt），git diff --check通过。此次为局部配色，未新增测试或改业务／数据；真实账号及Safari、375/390/430px颜色实景未复验，刷新学习／我的可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 个人页内容随封面一同下移：将上一轮仅延伸背景绘制的3.25rem改为实际封面高度增量，背景本身范围保持一致；头像重新跨在加高后的背景下沿，昵称继续在背景右下方、邮箱在背景下方，统计与设置菜单在文档流中一同下移。短屏封面同步增加3.25rem，保留可滚动内容和固定底部导航。修改frontend/styles/personal-center.css、frontend/index.html缓存版本及本说明／总交接，数据及业务逻辑未改。node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-content-lowered-full.txt），git diff --check通过。本地公共组件测试数据iframe已渲染375/390/430px截图（.tmp/profile-content-lowered-375.png／390.png／430.png），390px已检查头像与背景交界、昵称邮箱和菜单位置；这不是正式API账号验收，iPhone Safari仍待验收。正式路径/#/me刷新可见。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 拼图数字占位说明与个人页背景范围微调：有真实统计时，拼图底部明确显示阿拉伯数字，如“学习语法1个”；此前null日期统计显示的破折号被用户误认成汉字“一”，现将缺失情况改为“语法数量暂无统计”，不将未知历史数据伪造为1或0，已知统计和点击切换规则不变。个人页背景绘制区域在原封面下方延长3.25rem，覆盖头像／邮箱所在区域、止于数字统计附近，对齐参考红框的大致范围；保留头像／昵称／邮箱、统计及设置菜单的原排版位置，无新增框和右上图标。邮箱改为深色并加轻微浅色文字阴影，以便在插画上阅读。

修改frontend/components/puzzle-rewards.js、frontend/styles/personal-center.css、frontend/index.html个人样式缓存版本、frontend/tests/puzzle-rewards.test.js及本功能说明和总交接；无后端／用户数据改动。未知占位新目标先失败（.tmp/summary-numeric-red.txt），完整node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-background-expanded-full.txt），git diff --check通过。沿用公共组件测试数据的375/390/430px×844本地浏览器iframe复查，背景延伸范围截图.tmp/profile-background-expanded-375.png／390.png／430.png；它们是组件视觉检查，非正式API真实账号验收，Safari真机未复验。正式路径学习首页→拼图／我的，刷新即可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a，保留已有未提交修改；本轮未提交、未合并、未发布。

2026-11-05 “我的”页上半部无框满宽修订：移除personal-home-hero的卡片类、边框、圆角、实体底色和右上编辑图标；背景铺满个人首页顶部宽度，不留外层卡片边距。头像跨封面下沿，昵称放在头像右侧、背景底部，遮罩邮箱在同一右侧列的背景下方。通过共享头像尺寸变量对齐短屏与常规屏，长昵称可换行／滚动，邮箱可换行。三项统计取消底框／分隔边线，按数字上、中文说明下排列，标签为“学习天数”“拼图数量”“背诵语法”，移除数字旁冗余单位。拼图统计仍可点击进收藏，个人资料仍从下方普通菜单进入；设置／安全／关于及所有真实数据合同保持不变。

修改frontend/components/personal-center.js、frontend/styles/personal-center.css、frontend/index.html样式缓存版本、frontend/tests/personal-center.test.js、app-controller.test.js，以及本功能说明和总交接；无后端或账户数据变更。目标测试先失败（.tmp/profile-borderless-red.txt）；相关105通过，完整node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-borderless-full.txt），git diff --check通过。已通过公共组件加测试数据的本地浏览器iframe检查375/390/430px×844，无上部框、头像／名字／邮箱位置及三项统计排列符合此次标注，截图.tmp/profile-borderless-375.png／390.png／430.png。它们是组件视觉检查，不是正式API真实账号验收；iPhone Safari仍待验收。正式入口http://127.0.0.1:4173/frontend/#/me，刷新可见。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 “我的”首页改为封面资料卡与三项真实统计待验收：上半部分复用现有粉色田园背景作为封面，头像跨封面底边放置，昵称和遮罩邮箱在头像下方，编辑按钮仍进入profile。下方并排显示累计学习天数、拼图数量、已背诵语法；拼图统计整块可点击进入收藏。后续普通菜单保留个人资料、设置、账号与安全、关于全部既有路径。仅修改个人首页专用样式，头像／昵称编辑、设置和敏感操作流程保持原逻辑；长昵称／大数字允许换行，小屏可滚动，未知新增统计字段显示破折号而非假0。

用户确认统计口径为“综合语法中完成的语法”。GET /api/me/summary新增只读memorized_grammar_count：当前用户所有教材中，含义和接续都通过的语法用法单元（card_id::usage_index）全局去重，不计辅助学习或仅完成一阶段。综合正式restart时在现有state JSON中保存learned_units，和当前passed推导的完成项取并集，使重复轮次不重复累计、下一轮不归零；不新增表／迁移，不改变轮次完成／奖励规则。清空学习数据沿用删除ComprehensiveRound，因此该数同步归零。历史上已经重启且未留下完成记录的旧轮次无法准确重建，不猜测补算。

代码文件：frontend/components/personal-center.js、frontend/styles/personal-center.css、frontend/index.html；src/omedetou_admin/account_service.py、comprehensive.py、api/comprehensive.py。测试：frontend/tests/personal-center.test.js；tests/admin/test_account_service.py、test_account_e2e.py、test_me_api.py、test_comprehensive.py。功能说明、数据合同、后台账号交接、frontend-status和本总交接已更新；恢复本总交接原一级标题至首行，保留全部历史记录，修复完整后台检查发现的既有格式问题。新增目标测试先失败（.tmp/personal-hero-red.txt、personal-count-red.txt），前端完整node --test frontend/tests/*.test.js为525通过、0失败（.tmp/personal-hero-final-frontend.txt）。完整后端首次.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/personal-hero-full-backend -p no:cacheprovider为579通过、20子测试通过、1失败（仅总交接标题不在首行）；修复标题后，文档及账号／综合／API／E2E相关50通过（.tmp/personal-hero-recheck.txt），未把首次全套标为全绿。git diff --check通过。

本机8766后台已按原进程环境重载，保留数据路径、Origin等既有配置，GET /返回200，新进程9484（可能随后变化），日志.tmp/personal-hero-api.out.log／err.log；未手工修改用户资料或正式学习记录，未登录替换手机会话。当前浏览器自动控制不可用，375/390/430px和iPhone Safari及真实账号画面未复验；验收路径http://127.0.0.1:4173/frontend/#/me，查看封面／头像／昵称／三项统计，点击拼图数量及四个设置入口，并检查综合学习后数字与重新开始轮次的保留行为。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改；本轮未提交、未合并、未发布。

2026-10-26 单屏排版调整：新增 `frontend/styles/personal-center.css`，由 App HTML 在公共样式之后加载，仅覆盖 `#/me` 的内容边距、标题、资料卡、学习摘要和入口行；收藏链接与奖励数同排，零数据提示保留，按内容容器高度进一步压紧小屏间距。保留44px操作目标和极端小窗/放大文字的滚动兜底，资料与设置等子页不受影响。个人中心、布局合同及App流程相关60项测试通过；本轮Windows浏览器工具无法可靠识别当前URL而终止，尚未复验真实浏览器单屏尺寸，不以自动测试代替布局验收。

2026-10-23 合并结论：已合入本地 `main`，整合提交 `7481ae9` 的前端438项、Python568项及20个子测试通过；未部署。原主工作区接续练习等修改已恢复并保持未提交。恢复后工作区前端435项通过、4项旧接续测试与未提交的答错重试交互不一致，不能将该工作区状态宣称为全套通过；个人中心的已提交整合版本不含这些修改。

2026-10-23 主线同步准备：本分支从 `e18df89` 整合 `main@cff93c0107`，保留个人中心布局及账号／设置消费者，同时接入主线拼图历史和卡片编辑器。新增拼图每日完成数仍按当前有效账号隔离；预览模块资源已补齐。前端完整 **438 passed / 0 failed**，后台最终验证见 [账号交接](../../backend/handoffs/account-management.md)。仅准备好合并，尚未合回 `main`、未部署、未操作真实数据库；下方记录保留历史证据，本轮没有新增浏览器或真机验收。

2026-10-23 简洁版主页验收：`#/me` 使用共用令牌整理为头像资料卡、两列真实学习摘要、四行带图标和说明的入口；资料卡右侧新增资料编辑入口。保留原有路由、账号接口、底栏和子页面。实际在独立验收页点击资料、设置、安全、关于并返回正常；当前桌面窗口四行入口完整可见。相关个人中心、App 控制器、布局及端到端测试117项通过。此项仅调整主页排版，不增加统计或假数据，未合并。

更新：2026-10-23。`feat/personal-center`；实现提交 `2369c081b18b431acd21877aeee2a7093750269a`，本文件所在提交增加跨模块验证/交接。状态为已实现、自动验证通过，桌面响应式/流程验收已记录；真机验收未完成，未合并、未发布。

## 接入边界

使用唯一 `app-router.js`、`app-shell.js` 和共享 tokens。`#/me` 只展示真实头像/昵称/脱敏邮箱、累计学习日、奖励数量及收藏、资料、设置、安全、关于入口，不展示错题/准确率/等级或注册信息。普通子页保留“我的”底栏；登录、注册、验证、找回/重置和账号状态页使用账号流程外壳。

路由：`#/login`、`#/register`、`#/verify-email`、`#/forgot-password`、`#/reset-password`、`#/me/account-status`；`#/me/profile`、`#/me/settings`、`#/me/security`、`#/me/clear-learning-data`、`#/me/delete-account`、`#/about`；邮箱变更链接的受保护消费者为 `#/confirm-email-change?token=...`。成功使用邮件令牌后从地址移除；登录恢复安全的原目标页。

`account-api.js` 只使用同源 API/Cookie 和 CSRF header，不把凭证存入本地存储。`auth-session.js` 持有当前身份和不可变的服务端已确认设置；实际写入通过同一会话队列按提交顺序执行，覆盖设置页面关闭/重开，强制读取等待写入完成。旧身份未发出的写入被丢弃，保存失败回滚到最近确认值，先发成功仍可成为后发失败时的基线。会话替换、禁用和注销不能由旧页面显示成功或继续使用私有数据。

最终审查修复（起点 `b7e8a82`）还将首次错答独立保存到服务端 `first_wrong_at`；失败显示错误并保留待重试检查点，完成前不计题/奖励，重新加载或换设备后正确答完仍归为首次错误。学习预览默认仅回环，根路径直接提供 App，默认公开来源4173，管理后台保持独立。最终自动验证见 [最终修复报告](../../../.superpowers/sdd/2026-10-08-personal-center/final-fix-report.md)。下方 Task 12 数字和浏览器记录为修复前的历史证据。

`auth-pages.js` 和 `personal-center.js` 负责业务/表单。App 只组合它们及学习消费者：Reading、声音、音量、标题/例句自动播放、system/light 主题（均浅色外观），dark 禁用并标明即将开放。设置晚到不会重启练习、丢失首次错误归属、重置卡片位置/面板/滚动或误播过期音频。

清空需要密码和明确影响确认，保留资料、设置、奖励和奖励日，累计日可能不归零。注销需要密码及确认，进入 14 天等待状态；状态页撤销后恢复学习。后台恢复不会恢复旧 Cookie，会要求重新登录。

## 验证记录

最终补充（代码 `2d33f82`）：资料变更触发身份刷新后，普通设置缓存缺失读取也会等待已经发出的保存完成，并继续隔离旧账号结果。最终前端全套 **403 passed / 0 failed**；后台代码未再变更，沿用上一轮 **563 passed / 20 subtests passed**。详见最终修复报告；下方401/556为 Task 12 历史记录。未合并、未部署，既有真机验收缺口不变。

2026-10-23 前端 `node --test tests/*.test.js`（`npm test` 对应脚本）为 **401 passed / 0 failed**。新增 `tests/personal-center-e2e.test.js` 四项通过，使用既有轻量 DOM 适配器挂载真实 App、路由、会话、控制器、渲染器和表单绑定，外部 API 是受控边界；覆盖登录目标恢复、资料/设置/退出、加载/空/错误重试、替换说明及清除私有内容、注销确认/限制/撤销。该 Node 测试不是完整浏览器 DOM；真实布局另由以下浏览器验证提供。

Python 全套 **556 passed / 20 subtests passed**，新增真实 HTTP 生命周期测试 1 项通过。完整命令、提交锚点、后端数据不变量、运行注意事项见 [账号交接](../../backend/handoffs/account-management.md)。

浏览器证据目录：`D:\02日语\おめでどう\.worktrees\personal-center\.tmp\task12-browser-evidence`。六个 `responsive-*.jpg` 与 `verified-layout-checks.json` 覆盖登录、注册、我的、设置、清空和注销，分别在精确 **375/390/430 CSS px × 812px** 的同源 iframe 内运行真实 App。三种宽度均无横向溢出，主按钮 44–48px；底栏之外保留表单滚动空间。使用 iframe 是因为 IAB 顶层 viewport 设置不可靠；早期带 390/430 文件名的单页截图实际为375px，不作为该宽度证据。

实测流程：注册/开发邮件/验证/Enter 登录；Space 更改 Reading 后成功保存并恢复焦点；真实四题练习产生首次错误、复习、完成和奖励1/25；两个主机 Cookie 会话替换并恢复设置；我的1日/1奖励、另一账号0/0；清空后保留奖励与设置；申请注销/撤销；本地 API 禁用/恢复后浏览器分别显示受限状态和重新登录后的1/1。Task 12 当时手动映射邮件路径；最终修复已经消除此需要，并用真实生成的验证/重置/邮箱变更链接执行 App 根路径及模块 HTTP 响应检查，没有新增浏览器或真机验收。

独立会话为同一 IAB 进程的 `127.0.0.1` 与 `localhost` Cookie jar，不是两个品牌浏览器/两台真机。可访问树已检查输入、开关、密码显示和动作的可读名称；登录 Tab/Enter、设置 Space 保存已实测。实际读屏软件播报、全流程只用物理键盘、手机触控、iPhone Safari、非零设备安全区和物理软键盘遮挡均**尚未验证**。管理原生确认弹窗在 IAB 输入超时，禁用/恢复由临时库本地 API执行并检查真实页面，不能标作该弹窗已验收。

仅开发邮件已接通，不发送真实邮件。上线前还需生产发信、隐私/删除运营规则、部署环境验证及上述真机/辅助技术验收；最终修复已修改功能代码，但未合并、发布或触碰真实数据。
