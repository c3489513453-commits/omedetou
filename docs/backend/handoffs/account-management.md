# 账号与用户数据交接

2026-11-11：账号上限调整为 3 个有效设备登录，同浏览器有效 Cookie 复用名额，第 4 台替换最久未使用的登录。迁移 `0021_three_device_sessions` 已在本地启用，只调整索引；42 张表比对仅迁移版本变化，现有账号、登录和学习数据不变。下方单设备规则保留为历史。页面及验证见 [本轮交接](../../frontend/handoffs/management-pages-and-three-devices-2026-11-11.md)。

2026-11-05 个人中心摘要新增：GET /api/me/summary在cumulative_learning_days、puzzle_reward_count之外增加整数memorized_grammar_count。按当前用户综合学习中含义与接续均通过的card_id::usage_index去重，跨教材／轮次不重复计数；综合restart在原state JSON的learned_units保留已完成标识，无新增表。辅助学习不纳入，清空综合记录后归零。旧轮次未保存的历史不推测恢复。前端字段缺失显示“—”，不回退假0。

2026-10-23 最新整合状态：已合入本地 `main`，整合提交 `7481ae9`。干净提交完整验证为Python568项及20个子测试、前端438项通过。主工作区原有未提交内容已恢复，真实数据库、生产邮件、部署及真机待办不变；下方准备整合及未合并记录保留为历史。当前工作区另有未提交接续交互与4项旧测试不一致，详见前端整合状态。

## 2026-10-23 主线同步与待合并状态

本次仅在 `feat/personal-center` 中整合已提交的 `main@cff93c0107c6fa4cc98bb1fe4d5995493e44bd8f`，个人中心起点为 `e18df89`。状态仍为 `ready_for_integration`：已准备主线合并，尚未合回 `main`、未部署、未迁移真实数据库。主工作区未提交的接续练习界面修改不属于本次整合。

保留主线拼图周历史、日期／拼图联动和后台卡片编辑器修复，并保留账号认证、用户／开发邮件入口、个人中心、设置队列和首次错答归属。新增每日练习计数改用当前已验证账号；月度统计与个人中心累计统计分别沿用各自合同。后台入口与模块统一使用 `2026-10-23-personal-center-integration` 缓存版本。补齐学习预览中 `puzzle-preview.js` 的资源白名单，真实 HTTP 回归先复现 404，再验证根入口和 `/frontend/` 均可加载模块／图片，私有资源边界保持原规则。

最终验证：前端完整 **438 passed / 0 failed**；后台完整 **568 passed、20 subtests passed**（259.52 秒）；拼图／静态资源专项 **12 passed**。执行前端 `node --test tests/*.test.js`（在 `frontend` 目录使用捆绑 Node），后台 `PYTHONPATH=src ../../.venv/Scripts/python.exe -m pytest -q --basetemp=.tmp/main-integration-python-final --tb=short`；本机回环测试经批准开启。新增账号状态测试初次使用简化应用而缺少错误处理器，已改用真实应用工厂后复跑完整套件。资源回归先复现 `/data/puzzle-preview.js` 的 404，修复后随前端全套通过。

本轮不新增浏览器或真机验收；下方生产邮件、辅助技术和设备验收限制继续有效。详细命令、结果与合并提交由本轮 `.tmp/main-integration-report.md` 本地报告记录；临时数据库和日志不提交。

更新：2026-10-23。状态：`ready_for_integration`。分支 `feat/personal-center`，工作树 `D:\02日语\おめでどう\.worktrees\personal-center`，基线 `main@6fe1c26`；实现终点 `2369c081b18b431acd21877aeee2a7093750269a`，Task 12 测试和文档由本文件所在提交交付。未合并、未部署、未迁移真实数据库、未配置生产邮件。

最终审查修复（起点 `b7e8a82`）：学习预览改为 loopback 与公开 API/资源白名单，根路径直接提供 App；默认公开来源改为 `http://127.0.0.1:4173`。密码/确认邮箱变更事务撤销旧恢复及邮箱变更令牌。设置使用跨页面共享的顺序写入队列。迁移 `0010_practice_first_wrong` 与 `/questions/{question_id}/wrong` 保存独立、幂等的首次错答检查点，恢复时保留错误归属，不提前计题/计日/发奖。完整最终命令、结果与限制见 [最终修复报告](../../../.superpowers/sdd/2026-10-08-personal-center/final-fix-report.md)；下方 Task 12 数字和浏览器记录保留为历史证据。

## 已交付接口和数据边界

- 以 [账号合同](../contracts/account-auth-api.md) 和 [用户学习数据合同](../contracts/user-learning-data.md) 为准。迁移 `0009_learning_accounts` 扩展唯一 `learning_users`；旧 `default-local-user` 保留原数据归属，不补造凭证，也不自动认领给新账号。
- 注册、24 小时一次性邮箱验证、30 分钟密码重置、邮箱/密码修改；Argon2id 密码摘要，30 天服务端会话，HttpOnly/SameSite Cookie、HTTPS Secure、CSRF 与来源校验。新登录原子替换旧会话；未验证、禁用、注销等待状态由服务端限制。
- 资料、六个系统头像、设置、学习摘要按当前会话读取。练习、稳定错题身份、北京时间学习日和拼图归属同一用户。累计学习日为完成 30 题或获得奖励；前端不自行计算。
- 清空删除练习、错题、普通学习日；保留资料、设置、已获奖励和奖励日，奖励的练习引用置空。14 天注销等待期可撤销；到期由可重试 `AccountDeletionRunner` 清理身份/账号数据和令牌所属开发邮件，仅保留匿名审计。
- `/api/users`、详情、禁用/恢复、`/api/dev-mail` 和后台静态页面仅配置为 loopback 时注册。非 loopback 只开放健康检查、账号、当前用户、学习及公开学习音频；不能通过反向代理伪装来源重新开启管理路由。恢复账号不会恢复旧会话，必须重新登录。

实现提交锚点：合同 `015c6ed`；迁移修复 `14f92f6`；开发邮件边界 `9f5b1b0`；认证 `a5f2fe5`；账号生命周期 `03a9fc3`；学习归属 `23e03a5`；管理 API `1c1ab48`；管理 UI `503250d`；前端生命周期 `70102c9`；设置消费者及并发确认 `2369c08`。

## 自动验证

在上述工作树中执行；Python 使用 `../../.venv/Scripts/python.exe`，`PYTHONPATH=<工作树>/src`。测试所需本机回环访问经批准开启，所有临时数据位于 `.tmp/task12-*`。

| 命令 | 结果 |
| --- | --- |
| `python -m pytest tests/admin/test_account_e2e.py -q --basetemp=.tmp/task12-lifecycle-final --tb=short` | 1 passed，13.06 秒 |
| `python -m pytest -q --basetemp=.tmp/task12-full-python --tb=short` | 556 passed、20 subtests passed，176.94 秒 |
| 前端目录 `node --test tests/personal-center-e2e.test.js` | 4 passed，0 failed |
| 前端目录 `node --test tests/*.test.js`（`npm test` 的同一脚本） | 最终 401 passed，0 failed，693.8131 毫秒 |

本机没有 `npm` 可执行文件；尝试 `npm test` 返回命令不存在，随后使用捆绑 Node 直接执行 `package.json` 中同一完整脚本，不安装额外运行时。

生命周期测试从真实 HTTP 注册和开发邮件查询开始，经验证、两用户练习/错题、实际奖励、设置/资料更新、第二客户端替换、清空、申请/撤销注销、禁用/恢复，并直接核对持久化与另一用户不变。只有已发布拼图是测试夹具，未直接植入学习结果。新覆盖针对既有实现；初次运行发现的是夹具缺失资源元数据和审计事件名称误写，已纠正，没有把它们当作产品 RED 或修改生产代码。

## 浏览器证据与界限

全部使用独立临时数据库/邮件 `D:\02日语\おめでどう\.worktrees\personal-center\.tmp\task12-browser-runtime`，后台 8782、前端 4182，仅回环。没有访问真实用户库、真实邮件或现有服务。证据目录：`D:\02日语\おめでどう\.worktrees\personal-center\.tmp\task12-browser-evidence`（忽略、不提交）。

- 实际浏览器注册 → 本地开发邮件详情 → 验证 → Enter 登录；键盘 Space 关闭 Reading，显示保存成功并保留焦点。四道合成 N3 卡的真实含义练习经过首次错误、复习、重答和整轮完成，页面显示奖励 `1/25`，个人中心显示学习日 1、奖励 1。
- `127.0.0.1:4182` 与 `localhost:4182` 两个独立 Cookie jar 的浏览会话：第二会话登录后恢复 Reading=false；第一会话显示专门的替换说明并失去私有页面。它们是同一浏览器进程的独立主机会话，不是两台设备或两个浏览器品牌；localhost 会话只执行登录和安全读取，写操作使用配置的 127.0.0.1 来源。
- UI 清空成功后仍为奖励/学习日 1；`ownership-after-clear.json` 核对练习与错题为 0、奖励外键为空、Reading=false。第二账号 UI 为 0/0，数据库也没有第一账号的奖励/学习日。UI 申请注销进入 14 天状态，撤销后回到学习。
- 管理详情的原生确认按钮在 IAB 中输入超时，`getJsDialog()` 未返回对话框，因此**管理确认弹窗交互未验证**。仅对临时账号调用本地管理 API 完成禁用/恢复，浏览器确认禁用状态页、后台恢复入口、恢复后重新登录与 1/1 数据保留。API 及既有管理 DOM 自动测试覆盖实际动作/审计。
- 真实 DOM 响应式证据见 `verified-layout-checks.json` 和六个 `responsive-*.jpg`：登录、注册、我的、设置、清空、注销各在 **375/390/430 CSS px、812px 高** 的同源 iframe 视口中运行；逐项测得 `clientWidth=scrollWidth`，主操作高 44–48px。IAB 的顶层 viewport 控制未可靠切换宽度，所以使用明确尺寸的浏览器 iframe 并记录实际测量；早期 `390-*`/`430-*` 文件和 `layout-checks.json` 实为 375px，**不作为对应宽度证据**。
- 桌面浏览器内底栏与表单滚动未遮挡危险按钮；样式保留 `env(safe-area-inset-bottom)`。浏览器可访问树确认字段、开关和动作名称，状态/错误使用 status/alert。**真实 iPhone Safari、非零系统安全区、触控设备、物理软键盘遮挡和实际读屏播报未验证**；不能由桌面截图推断已通过。

主要文件：`375-practice-earned.jpg`、`independent-session-settings-restored.jpg`、`old-session-replaced.jpg`、`clear-learning-success.jpg`、`pending-deletion.jpg`、`deletion-cancelled.jpg`、`other-account-empty.jpg`、`restored-account-preserved.jpg`、`admin-disabled.jpg`、`admin-restored.jpg`。

## 运行和上线前事项

生产前另行确认 HTTPS/同源托管、`OMEDETOU_PUBLIC_ORIGIN`、发信域名/供应商/密钥/退信/模板、隐私政策、14 天到期运营和备份恢复规则。当前仅 `filesystem` 本地邮件，不发送真实邮件，不代表生产交付。最终修复后的开发预览在 `/` 提供 App，兼容 `/frontend/`；实际生成的三种邮件链接及根页面模块响应已由 HTTP 集成测试验证，无需改写路径。该测试使用临时随机端口（仅替换端口，保留生成路径/片段），不是新增真机/浏览器验收。后台仍单独以 loopback 运行于8766，公开来源设置对应学习端4173；自定义主机/端口须同步精确来源配置。

保持本地管理服务不对外暴露；远程管理需要独立认证设计。合并后仍需对部署环境执行迁移、备份/还原和删除任务健康检查，以及以上真机验收。不得将本次临时 DB、邮件、合成卡片或证据图合并到生产内容。
