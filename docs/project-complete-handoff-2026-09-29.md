# 日语语法卡项目完整交接说明

2026-11-06 待传材料界面已更新：删除追加板块标题／重复格式／取消按钮，按钮按是否存在待传文件显示正在学习／上传并解析，空等级统一无等级；首次和继续上传均每行独立选级，接口按顺序保存。前端576、后端636及20子测试通过，隔离真实界面/API验证通过；本机已启用，原40张表摘要一致，无正式学习记录修改。详见 [交接](backend/handoffs/pending-file-grades-2026-11-06.md)。

2026-11-06 后台来源管理与资料解析合并完成：统一任务／批次／失败上传记录及多维筛选，保留上传表单和原管理操作；用户材料软移除，旧私人批次硬删除服务端保护，本地生成批次删除补齐派生外键与备份。前端574通过，完整后端634及20子测试通过，最终相关专项15通过。只在隔离库实际测试删除，原学习数据保留。详见 [合并交接](backend/handoffs/unified-processing-records-2026-11-06.md)。

2026-11-06 最新：逐份材料可选N1–N5、历史补改和移除已接入，未归档内容包含于每个等级练习；修复接续答题闪屏及含义长答案滚动。完整570项前端、631项后端及20子测试通过，真实PDF＋Word在隔离账号生成6卡／6接续／12音频并验证材料操作。本机8766已升级0017并重启；原39张表除迁移版本外逐表不变，未改正式学习记录。详情 [本轮交接](backend/handoffs/material-levels-and-practice-stability-2026-11-06.md)；本条优先于以下历史“尚未启用”描述。

2026-11-05 后台资料解析增加“一键生成全部”：每任务auto_complete默认False，显式自动任务继续生成接续与默认音频，公共混合教材手工内容不受影响；最近任务及教材管理显示完整状态和恢复。解析页提供两条Dify工作流密钥配置，桌面新增“打开 Dify”快捷入口。迁移0016未应用正式库、服务未重启。最终后端616通过及20子测试通过，专项恢复22通过，前端562通过。详细操作与边界见[一站式交接](backend/handoffs/textbook-one-stop-2026-11-05.md)。

2026-11-05 用户教材一站式流程：新增私有默认音频自动调度/发布，语法+接续+音频就绪门控；上传前审计、网络失败报告及后台上传记录筛选；整本恢复/重试、三阶段管理与人工校正后衔接。用户明确自动校验通过后仅向本人开放，管理员事后核对修改。迁移0015未应用正式库，未重启服务或调用真实解析/TTS。操作与边界见[一站式交接](backend/handoffs/textbook-one-stop-2026-11-05.md)。

2026-11-05 教材数据正式接入本机待验收：正常应用不再使用示例书架，读取真实目录、按账号持久保存当前教材和每本学习计划；保存计划返回首页，书架标题21px，私人教材上传后固定在入口右侧前位，解析／等待服务／失败状态来自后台。保留蓝宝书简介；后台知识／接续／音频入口连接统一教材管理，可编辑简介／封面／N1–N5多选范围，资料上传也新增独立范围多选。新增迁移0014_textbook_registry；私人教材使用稳定内部范围标识，只向本人开放卡片、题目和音频，校验后的卡片和接续自动发布，公共教材保留原审核流程。音频保持既有生成／发布流程，缺少时如实报告。支持PDF、PNG/JPEG/WebP/BMP、DOCX、XMind，不支持旧DOC等格式时明确报错。详见[教材合同](backend/contracts/textbooks.md)及[前端说明](../frontend/TEXTBOOKS.md)。

完整前端554通过（.tmp/textbook-integration-frontend-final.txt），完整Python589通过、20子测试通过、197.46秒（.tmp/textbook-integration-backend.txt），静态缓存／文档专项10通过。服务重启保留原环境；数据库备份output/admin/backups/before-textbooks-20261105-204014.sqlite3，迁移后用户2／卡片25／综合记录1／解析任务15数量不变，综合state逐行一致。8766后端实际进程70332，4173预览进程28084（后续可能变动）。实际后台目录只有真实蓝宝书N2／8用法／ready，简介存在；Chrome无头正常管理页已渲染编辑器，前端递归38模块实际请求全200，未登录教材目录经前端代理401，未绕过认证或重复登录替换用户手机会话。真实上传外部Dify与Safari真机仍待正常账号验收；多用户／自动解析发布在临时测试库验证。未写验收假教材、未清空或代答，未提交／合并／发布，保留已有全部工作区修改。

2026-11-05 定制教材解析状态预览：移除材料列表标题，封面色板沿用已有教材配色；提交后展示完整书籍封面与正常教材信息，大小封面均显示解析动画，新教材插在定制入口右侧第一位；“正在解析中，学习其它教材”返回学习主页，不选中未就绪教材。保留本次页面会话内的待解析书架项，无自动完成计时器。当前仍是本地预览，不上传材料、不调用真实解析；页脚明确说明。详见[定制教材解析状态预览](frontend/features/custom-textbook-preview.md)。前端537通过、0失败，保留其它工作区改动，未提交／合并／发布。

2026-11-05 教材切换实现：学习首页“切换”已启用，显示真实已发布教材并按账号本机记忆选择；四个入口共用当前教材，辅助练习沿用本教材等级，综合使用整本并恢复正式轮次。选择列表按父卡计数、首页按正式进度用法单元计数；切换不重开轮次。详情和验证边界见 [专项交接](frontend/handoffs/textbook-switching-2026-11-05.md)。保留现有未提交工作区内容，未提交、未合并、未发布。

2026-11-05 教材切换功能开发交接：新增[专项交接](frontend/handoffs/textbook-switching-2026-11-05.md)和[新对话提示词](frontend/handoffs/textbook-switching-prompt-2026-11-05.md)，保存用户提供的入口截图。记录当前禁用的切换按钮、当前教材默认首本的问题、各教材等级记忆、四个学习入口作用范围、综合进度恢复与异步切换验收要求。仅编写文档，尚未实现教材切换；本轮前端基线529通过、0失败。未认证API返回401，未据此判断正式教材数量。保留当前main工作树全部未提交内容，未提交、未合并、未发布。

2026-11-05 学习首页恢复上一个背景：路由背景从soft-pink-pastoral-2026-11-05.png切回pink-pastoral-2026-11-05-v2.png（此前用户提供的“组5”粉色田园插画），保留两份素材，其它布局／样式及其它页面不变。修改frontend/styles/app.css、frontend/index.html缓存版本、frontend/tests/layout-contract.test.js及本说明／总交接。node --test frontend/tests/*.test.js为529通过、0失败（.tmp/restore-pastoral-full.txt），git diff --check通过。新一轮375/390/430px及Safari实景未复验，刷新/#/learning可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 统一结束页返回按钮上移：将结束页底部留白由max(1rem,安全区)增至max(3rem,安全区)，常规预览按钮上移约32px，不再贴底；四个入口共用，保留按钮大小、返回行为和完成音效，短屏仍可滚动。修改frontend/styles/app.css、frontend/index.html缓存版本及本说明／总交接。node --test frontend/tests/*.test.js为529通过、0失败（.tmp/completion-button-spacing-full.txt），git diff --check通过。375/390/430px及Safari真实画面本轮未复验，刷新进入结束页可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 学习首页更换简洁粉色田园背景：原样复制用户新图至frontend/assets/learning/soft-pink-pastoral-2026-11-05.png（942300字节，SHA256 ca0adf9b8be77e82df25dfc47bd8cbfe8675e61755c3d0a6b79b8fa267baa68c），仅学习首页路由背景改为新图；原封面框／透明度／等级／羊入口／底部导航布局和原cover缩放定位保持不变，个人页封面与拼图背景仍使用原图。修改frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/layout-contract.test.js及本说明／总交接，保留全部旧图片。完整node --test frontend/tests/*.test.js为529通过、0失败（.tmp/soft-pink-background-full.txt），git diff --check通过。375/390/430px及Safari本轮新图实景未复验，刷新/#/learning可验收。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 教材圆角、等级条等高与个人统计纯色修订：书籍封面仅在前端cover-art容器增加.35rem圆角并沿用overflow:hidden，图片文件／像素不改；教材组合框和状态框圆角由radius-lg缩至radius-md，透明度仍.68。等级底条外高与选中圆均为1.75rem（28px），取消额外内边距，圆圈居中；按钮可见高度随条调整，通过透明伪元素保留约44px纵向点击范围。羊下名称改米白，选中状态仍由羊轮廓显示，不增加文字胶囊或阴影。

个人首页三项统计恢复粉红数字、深色说明，所有统计字重400；移除个人页新增文字阴影，昵称也取消额外粗体，昵称米白及位置按此前要求保留，邮箱保持深色。菜单原有普通样式不变。修改frontend/styles/app.css、personal-center.css、frontend/index.html两份样式缓存版本、frontend/tests/layout-contract.test.js，以及学习外壳／个人中心说明和本总交接；无业务或数据修改。node --test frontend/tests/*.test.js为529通过、0失败（.tmp/ui-corners-and-colors-full.txt），git diff --check通过。390px本地公共组件fixture渲染已检查：.tmp/ui-corners-colors-learning-390.png、ui-corners-colors-personal-390.png，等级条和圆圈同高、封面圆角正常、统计无描边阴影；这不是正式API真实账号验收，375/430及Safari本轮未复验。正式路径/#/learning和/#/me刷新可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留全部其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 学习首页合并教材胶囊与羊下功能名称：封面与信息区改为同一个圆角外框，原rgba(255,253,246,.68)透明度保持；封面／右侧信息取消独立背景、边框和阴影。按参考图右侧依次排列书名与“切换”、Round及真实完成数量与“修改计划”、灰绿进度、整条浅底等级条；选中等级为灰绿小圆，保留多选／禁用状态，扩展纵向点击区域，键盘焦点仍清晰。右上浮动粉色标签按真实完成状态显示“待开始／进行中／本轮完成 · 第x轮”，主页将正式综合API的finished字段传入展示，不改变业务进度。切换教材／修改计划继续禁用并以aria-label说明尚未开放，未伪造可用操作或已设计划。长标题仍两行显示并保留完整title，进度比例处理零总量及边界。

下方四个功能继续整个button承载图片与文字及原路由，DOM中羊图片在前、名称在后，去除名称胶囊背景与错落位移，名称在羊下方对齐，图片仍保留普通／选中描边，选中名称使用灰绿，无默认选中。综合／卡片／含义／接续路径、教材和等级记忆、加载／失败／空数据状态继续复用原实现。状态框增加单列布局避免错误消息被两栏挤窄。

修改frontend/components/learning-home.js、frontend/styles/app.css、frontend/app.js（仅传递finished用于展示）、frontend/index.html缓存版本；frontend/tests/app-shell.test.js、layout-contract.test.js；本功能说明和项目总交接。新增目标先失败（.tmp/learning-combined-panel-red.txt），完整node --test frontend/tests/*.test.js为529通过、0失败（.tmp/learning-unified-book-full.txt），git diff --check通过。公共组件测试数据Chrome iframe渲染375/390/430px×844（.tmp/learning-unified-book-375.png／390.png／430.png），另375×667长书名／大数值／Round100／多等级选中／功能选中检查（.tmp/learning-unified-book-long-375.png），首屏布局正常、名称均在羊下方。它们是组件视觉回归，不代替真实API账号全流程验收；Safari真机仍待验收。正式路径http://127.0.0.1:4173/frontend/#/learning。无后端代码、数据合同或正式记录修改；D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 四个学习入口结束页参考样式重排：公共practice-complete.js新增柔和圆角双层烟花徽章（复用用户learning-fireworks.svg，以主题灰绿单色遮罩显示，小粉色星点）、小号结束说明、粉红大字“おめでどう”、鼓励语与品牌落款。米白页面使用细微点状纹理；信息组居中，唯一“返回首页”宽按钮独立放在页面底部，保留安全区，短屏／大字号可纵向滚动。鼓励语采用“今日も一歩前へ。よく頑張りました！”，不在缺乏计划／目标数据时声称已完成当日目标。四个入口通过既有公共组件同步生效，保留现有完成音效、选项退出动作及正式保存逻辑，无额外领奖／数据写入。

修改frontend/components/practice-complete.js、frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/meaning-practice-render.test.js及本说明／完整交接。新增结构要求先失败（.tmp/completion-redesign-red.txt）；完整node --test frontend/tests/*.test.js为527通过、0失败（.tmp/completion-redesign-full.txt），git diff --check通过。用公共结束组件本地fixture在361×615（对应参考比例）、375/390/430×844的iframe生成Chrome截图.tmp/completion-redesign-361.png／375.png／390.png／430.png；检查徽章、文字和底部按钮布局。组件视觉检查不代替正式API真实账号流程验收，iPhone Safari仍未实测。真实路径学习首页→任一四个入口→结束页→返回首页。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 个人页昵称和统计改米白：昵称bottom由.45rem调至.15rem，向下微移约4.8px，并使用--color-surface-card米白；三项统计的数字、学习天数／拼图数量／背诵语法说明同步米白，说明字重600，配轻微深色文字阴影改善浅背景辨识。邮箱、设置菜单及其它页面颜色保持不变。修改frontend/styles/personal-center.css、frontend/index.html缓存版本及本说明／总交接，无业务／数据变更。node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-cream-text-full.txt），git diff --check通过。此轮375/390/430px及Safari真实账号画面未复验；刷新/#/me可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留既有未提交修改，本轮未提交、未合并、未发布。

2026-11-05 头像米白外圈与教材灰绿强调色：个人首页头像4px外圈从纸灰背景令牌改为米白--color-surface-card（#FAF7F1），增强背景交界辨识；学习首页教材信息的进度填充、已选等级按钮背景／边线及键盘焦点统一为主题灰绿--color-accent-deep（#606E68），替换原#173C33／#28543B高饱和深绿，保持米白选中文字。小羊功能按钮及其它页面配色不变。修改frontend/styles/personal-center.css、app.css、frontend/index.html两份样式缓存版本、frontend/tests/layout-contract.test.js及本说明／总交接。node --test frontend/tests/*.test.js为527通过、0失败（.tmp/book-sage-avatar-cream-full.txt），git diff --check通过。此次为局部配色，未新增测试或改业务／数据；真实账号及Safari、375/390/430px颜色实景未复验，刷新学习／我的可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 个人页内容随封面一同下移：将上一轮仅延伸背景绘制的3.25rem改为实际封面高度增量，背景本身范围保持一致；头像重新跨在加高后的背景下沿，昵称继续在背景右下方、邮箱在背景下方，统计与设置菜单在文档流中一同下移。短屏封面同步增加3.25rem，保留可滚动内容和固定底部导航。修改frontend/styles/personal-center.css、frontend/index.html缓存版本及本说明／总交接，数据及业务逻辑未改。node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-content-lowered-full.txt），git diff --check通过。本地公共组件测试数据iframe已渲染375/390/430px截图（.tmp/profile-content-lowered-375.png／390.png／430.png），390px已检查头像与背景交界、昵称邮箱和菜单位置；这不是正式API账号验收，iPhone Safari仍待验收。正式路径/#/me刷新可见。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 拼图数字占位说明与个人页背景范围微调：有真实统计时，拼图底部明确显示阿拉伯数字，如“学习语法1个”；此前null日期统计显示的破折号被用户误认成汉字“一”，现将缺失情况改为“语法数量暂无统计”，不将未知历史数据伪造为1或0，已知统计和点击切换规则不变。个人页背景绘制区域在原封面下方延长3.25rem，覆盖头像／邮箱所在区域、止于数字统计附近，对齐参考红框的大致范围；保留头像／昵称／邮箱、统计及设置菜单的原排版位置，无新增框和右上图标。邮箱改为深色并加轻微浅色文字阴影，以便在插画上阅读。

修改frontend/components/puzzle-rewards.js、frontend/styles/personal-center.css、frontend/index.html个人样式缓存版本、frontend/tests/puzzle-rewards.test.js及本功能说明和总交接；无后端／用户数据改动。未知占位新目标先失败（.tmp/summary-numeric-red.txt），完整node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-background-expanded-full.txt），git diff --check通过。沿用公共组件测试数据的375/390/430px×844本地浏览器iframe复查，背景延伸范围截图.tmp/profile-background-expanded-375.png／390.png／430.png；它们是组件视觉检查，非正式API真实账号验收，Safari真机未复验。正式路径学习首页→拼图／我的，刷新即可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a，保留已有未提交修改；本轮未提交、未合并、未发布。

2026-11-05 “我的”页上半部无框满宽修订：移除personal-home-hero的卡片类、边框、圆角、实体底色和右上编辑图标；背景铺满个人首页顶部宽度，不留外层卡片边距。头像跨封面下沿，昵称放在头像右侧、背景底部，遮罩邮箱在同一右侧列的背景下方。通过共享头像尺寸变量对齐短屏与常规屏，长昵称可换行／滚动，邮箱可换行。三项统计取消底框／分隔边线，按数字上、中文说明下排列，标签为“学习天数”“拼图数量”“背诵语法”，移除数字旁冗余单位。拼图统计仍可点击进收藏，个人资料仍从下方普通菜单进入；设置／安全／关于及所有真实数据合同保持不变。

修改frontend/components/personal-center.js、frontend/styles/personal-center.css、frontend/index.html样式缓存版本、frontend/tests/personal-center.test.js、app-controller.test.js，以及本功能说明和总交接；无后端或账户数据变更。目标测试先失败（.tmp/profile-borderless-red.txt）；相关105通过，完整node --test frontend/tests/*.test.js为527通过、0失败（.tmp/profile-borderless-full.txt），git diff --check通过。已通过公共组件加测试数据的本地浏览器iframe检查375/390/430px×844，无上部框、头像／名字／邮箱位置及三项统计排列符合此次标注，截图.tmp/profile-borderless-375.png／390.png／430.png。它们是组件视觉检查，不是正式API真实账号验收；iPhone Safari仍待验收。正式入口http://127.0.0.1:4173/frontend/#/me，刷新可见。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 拼图日期间距、完整圆角选中轮廓及综合学习日/月统计待验收：星期与日期使用独立网格行并增加.5rem行间距，日期按钮最小高度3.65rem，今日小点移至底部预留区，选中圈不再压住星期文字。选中轮廓移至puzzle-stage的独立覆盖层，按碎片真实路径与拼图板1.15rem圆角矩形的交集生成遮罩，用SVG SourceAlpha减去2px腐蚀后的内部区域得到完整深粉实线边界；覆盖层不接收事件，不受板内overflow裁断，处理右下角外缘和圆角缺线。当前及历史拼图共用，不新增动画／抬起。

用户确认“学习语法”与我的页一致，只计综合学习中含义与接续均完成的语法单元，不将辅助练习题数相加。综合answer在真正完成一个单元时，以服务器Asia/Shanghai日期写入既有state JSON的study_dates（date→unit IDs），同日／同月跨教材轮次去重；restart保留日期记录，无新表、无schema迁移。拼图GET接口新增calendar[].grammar_completed、month_grammar_completed、grammar_statistics_complete。月学习天数沿用已有learning_days_total（正式学习日口径）。默认底部为“本月共学习x天，学习语法x个”，选中为“学习语法x个”，重复点击或点击页面其它非按钮区域取消后恢复月份概况；未开放月份也保留月概况。

旧综合完成记录没有完成日期，不能准确回填到某天／某月：接口以null表示不完整日期统计，前端显示“—”并提供说明，不伪造0或用辅助题数替换；正常答题时记录study_dates_unknown_through，重开轮次保留，避免重新练过后把原本缺日期的历史月份误当成准确0，之后完整覆盖月份可正常显示。未手工给正式记录补日期或重置学习数据，原奖励判定／轮次判定未改。

修改frontend/components/puzzle-rewards.js、frontend/styles/app.css、frontend/app.js（取消选中）、frontend/index.html；frontend/tests/puzzle-rewards.test.js、app-controller.test.js；src/omedetou_admin/api/learning.py、comprehensive.py；tests/admin/test_puzzle_comprehensive_stats.py（新增）、test_puzzle_learning_api.py；相关功能说明、数据合同及本总交接。目标测试先失败（.tmp/puzzle-calendar-red.txt、puzzle-stats-red.txt）；最终完整前端527通过、0失败（.tmp/puzzle-stats-final-frontend.txt）。完整后端.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/puzzle-stats-full-backend -p no:cacheprovider为582通过、20子测试通过（183.73s）；随后补充旧历史覆盖边界保护，相关16项复核通过。git diff --check通过。覆盖API日期/去重/用户隔离/跨月份/重开轮次、缺日期不伪造以及正式App点击／取消恢复文本。

使用公共渲染组件和测试数据制作的局部浏览器截图已检查375/390/430px：.tmp/puzzle-border-frame-375.png、390.png、430.png（375/390/430宽同源本地iframe，844高），星期与选中圈分开、右下角圆角和边线完整。它们是组件视觉回归，不是正式后端真实账号验收；最早puzzle-border-visual-390.png被Chrome最小窗口裁切，不作为375/390证据。实际产品浏览器控制不可用，真实账号及iPhone Safari仍待验收。正式入口http://127.0.0.1:4173/frontend/#/rewards。8766后台已保留原环境重载，新子进程45164（可能随后变化），GET /为200，未登录替换用户手机会话。D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留全部已有修改；本轮未提交、未合并、未发布。

2026-11-05 “我的”首页改为封面资料卡与三项真实统计待验收：上半部分复用现有粉色田园背景作为封面，头像跨封面底边放置，昵称和遮罩邮箱在头像下方，编辑按钮仍进入profile。下方并排显示累计学习天数、拼图数量、已背诵语法；拼图统计整块可点击进入收藏。后续普通菜单保留个人资料、设置、账号与安全、关于全部既有路径。仅修改个人首页专用样式，头像／昵称编辑、设置和敏感操作流程保持原逻辑；长昵称／大数字允许换行，小屏可滚动，未知新增统计字段显示破折号而非假0。

用户确认统计口径为“综合语法中完成的语法”。GET /api/me/summary新增只读memorized_grammar_count：当前用户所有教材中，含义和接续都通过的语法用法单元（card_id::usage_index）全局去重，不计辅助学习或仅完成一阶段。综合正式restart时在现有state JSON中保存learned_units，和当前passed推导的完成项取并集，使重复轮次不重复累计、下一轮不归零；不新增表／迁移，不改变轮次完成／奖励规则。清空学习数据沿用删除ComprehensiveRound，因此该数同步归零。历史上已经重启且未留下完成记录的旧轮次无法准确重建，不猜测补算。

代码文件：frontend/components/personal-center.js、frontend/styles/personal-center.css、frontend/index.html；src/omedetou_admin/account_service.py、comprehensive.py、api/comprehensive.py。测试：frontend/tests/personal-center.test.js；tests/admin/test_account_service.py、test_account_e2e.py、test_me_api.py、test_comprehensive.py。功能说明、数据合同、后台账号交接、frontend-status和本总交接已更新；恢复本总交接原一级标题至首行，保留全部历史记录，修复完整后台检查发现的既有格式问题。新增目标测试先失败（.tmp/personal-hero-red.txt、personal-count-red.txt），前端完整node --test frontend/tests/*.test.js为525通过、0失败（.tmp/personal-hero-final-frontend.txt）。完整后端首次.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/personal-hero-full-backend -p no:cacheprovider为579通过、20子测试通过、1失败（仅总交接标题不在首行）；修复标题后，文档及账号／综合／API／E2E相关50通过（.tmp/personal-hero-recheck.txt），未把首次全套标为全绿。git diff --check通过。

本机8766后台已按原进程环境重载，保留数据路径、Origin等既有配置，GET /返回200，新进程9484（可能随后变化），日志.tmp/personal-hero-api.out.log／err.log；未手工修改用户资料或正式学习记录，未登录替换手机会话。当前浏览器自动控制不可用，375/390/430px和iPhone Safari及真实账号画面未复验；验收路径http://127.0.0.1:4173/frontend/#/me，查看封面／头像／昵称／三项统计，点击拼图数量及四个设置入口，并检查综合学习后数字与重新开始轮次的保留行为。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改；本轮未提交、未合并、未发布。

2026-11-05 学习首页替换最新“组 5.png”：本次同名源文件已更新，与此前试用图内容不同；原样复制到frontend/assets/learning/pink-pastoral-2026-11-05-v2.png（6,495,987字节，SHA256 fc7edf22b224c76b4e911431dcf0bea8e713dd814eec1086584de8382e244181），学习首页路由指向新文件。保留旧素材，布局、裁切方式、底部导航及拼图／我的背景不变。修改frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/layout-contract.test.js及本说明／项目总交接。node --test frontend/tests/*.test.js为524通过、0失败（.tmp/home-background-v2-full.txt），git diff --check通过。375/390/430px及Safari真实视觉未复验；刷新正式学习首页可验收。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它修改，未提交、未合并、未发布。

2026-11-05 拼图间距和静态完整描边修订：本轮针对用户标注的月份说明／拼图主体／图例三个区域，月份说明下方、图例上方分别增加.65rem独立间距（原有网格行间距保留），当天学习内容继续在下方独立区域居中显示。选中轮廓取消流动线段、轨迹底线和动画，改为深粉色2.5px完整实线。此前轮廓在碎片按钮自身clip-path内绘制，容易裁掉边线外侧；现改为拼图板最上层独立SVG覆盖层，使用相同puzzleClipPath和5×5坐标，按margin:-14%的真实绘制范围translate(column-.14,row-.14) scale(1.28)定位，不再受碎片自身剪裁／滤镜或相邻碎片遮挡。覆盖层不接收点击，保留选中／取消／周月切换逻辑；当前和历史拼图同时应用，保持不抬起。外层拼图板仍保留原圆角裁切，真机边角的最终观感待验收。

修改frontend/components/puzzle-rewards.js、frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/puzzle-rewards.test.js及本说明和项目总交接。新目标先失败（.tmp/puzzle-solid-red.txt）；拼图专项27通过，完整node --test frontend/tests/*.test.js为524通过、0失败（.tmp/puzzle-solid-full.txt），git diff --check通过。测试覆盖当前／历史轮廓路径与坐标映射、无选中时无覆盖层、无动画及原碎片拼缝。当前无真实浏览器控制，375/390/430px和iPhone Safari实景未复验；验收路径http://127.0.0.1:4173/frontend/#/rewards，检查月份到拼图、拼图到图例的留白，点击边缘及中间已获得碎片确认实线无自身裁切／遮挡。未改后台或正式记录。D:/02日语/おめでどう，main，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改；未提交、未合并、未发布。

2026-11-05 拼图奖励页面布局、碎片动态描边与学习提示待验收：页面改为六个独立网格行并纵向居中，增大行间距，月份说明增加上方留白，使拼图主体及上下说明稍下移；当天学习提示从图例同行移到图例下方独立预留区域，内容居中并允许长文字换行，切换日期时不会增加行高导致拼图跳动。高度740px以下适当压缩间距并按可用视口限制板宽，高度560px以下允许纵向滚动，避免内容裁切；保留顶部安全区域与原导航。

选中碎片不再translateY／scale抬起，移除选中白色阴影与历史方形热点描边。当前及历史拼图均直接复用原puzzleClipPath完整曲线，在选中碎片SVG中绘制深粉色静态底边和短线段，使用pathLength=100、stroke-dasharray／dashoffset沿完整轮廓3秒循环移动；不换素材、不改拼图剪裁／获取状态。减少动态效果模式禁用动画并显示静态完整描边。历史选中碎片提升绘制层级但无位置位移。日期选择、周／月滑动、取消选择和正式奖励数据接口保持原逻辑，学习提示仍展示后台提供的含义／接续完成数，未新增或伪造学习字段。

修改：frontend/components/puzzle-rewards.js、frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/puzzle-rewards.test.js，以及本功能说明和项目总交接。新增目标测试先失败（.tmp/puzzle-balance-red.txt）；拼图专项27通过，完整node --test frontend/tests/*.test.js为524通过、0失败（.tmp/puzzle-balance-full.txt）；git diff --check通过。测试覆盖当前／历史选中轮廓与真实剪裁路径一致、未选中无动画节点、独立提示行、静态拼缝、减少动态效果及既有拼图状态；未改后端、未写入账户数据。浏览器自动控制当前不可用，未实际复验375/390/430px和iPhone Safari动画与布局，不以独立模拟页面替代正式产品。验收路径http://127.0.0.1:4173/frontend/#/rewards→点击已获得碎片→检查无抬起、深粉沿轮廓流动、图例下方居中提示→切周／月和再次点击取消；系统减少动态效果时应为静态描边。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 底部导航选中态改粉红并上移横线：选中图标及其下划线使用--color-accent-celebration（#AA7479），横线bottom从.15rem改为.8rem，靠近图标；导航高度、隐藏文字占位、点击区域和无胶囊背景保持原样。修改frontend/styles/app.css及frontend/index.html缓存版本，更新本说明／总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-pink-full.txt），git diff --check通过。真实浏览器控制不可用，375/390/430px与Safari实景未复验；学习／拼图／我的导航切换可验收。D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0a；保留已有修改，未提交、未合并、未发布。

2026-11-05 底部导航仅展示图标：隐藏“拼图奖励／学习／我的”可见文字，以visibility:hidden保留文字原占位，导航高度、图标坐标、点击区域、选中下划线和安全区域不变；按钮增加aria-label保留读屏名称，文字占位aria-hidden。所有主页面复用公共外壳同步生效。修改frontend/components/app-shell.js、styles/app.css、index.html缓存版本及本说明／总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-icons-only-full.txt），git diff --check通过；无真实浏览器控制，375/390/430px及Safari实景未复验。验收路径三个主页面底部导航切换。D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0a；保留已有改动，未提交、未合并、未发布。

2026-11-05 三个主页面底部导航统一底色、恢复下划线：学习／拼图／我的共用米白--color-surface-card不透明底色，移除学习页面特有覆盖规则，防止不同页面背景透出造成导航色差。选中项保持无胶囊底色，图标／文字使用灰绿色--color-accent-deep并加粗，恢复底部2px短下划线，以currentColor同步选中颜色；烟花继续单色跟随。导航高度、安全区域和路由未改。修改frontend/styles/app.css、frontend/index.html缓存版本、frontend/tests/layout-contract.test.js及本说明和总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-unified-full.txt），git diff --check通过。浏览器自动化当前不可用，375/390/430px及iPhone Safari实景未复验；验收路径在学习／拼图／我的三个主入口切换，检查米白底色一致、无胶囊和灰绿下划线。D:/02日语/おめでどう，main，基础与当前HEAD仍db1fc0a，保留其他未提交修改；未提交、未合并、未发布。

2026-11-05 底部导航单色与轻量选中态：学习烟花改用原SVG作为CSS遮罩，以currentColor跟随旁边图标和导航文字颜色，原素材不改写，保留-webkit-mask兼容Safari。未选中使用--color-ink-secondary，选中使用更深--color-ink-primary及加粗文字，拼图／我的线条图标选中适当加粗。移除所有导航选中项的胶囊底色和底部装饰线，只以图标／文字深浅区分；导航本身背景、高度、安全区域和路由保持原样。修改frontend/components/app-shell.js、frontend/styles/app.css、frontend/index.html缓存版本、frontend/tests/app-shell.test.js、layout-contract.test.js及本说明／总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-quiet-full.txt），git diff --check通过。浏览器自动化当前不可用，375/390/430px和iPhone Safari实景未复验；验收路径：首页／拼图／我的之间切换，查看烟花单色、加深选中态与无底色胶囊。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a，保留其它未提交修改；未提交、未合并、未发布。

2026-11-05 底部导航学习图标替换：原样复制用户提供烟花.svg到frontend/assets/common/learning-fireworks.svg（已核对内容一致），公共app-shell.js的学习导航改用该SVG图片，保留原图红黄配色、原导航标签／路由／选中底框和可访问名称。图片沿用导航尺寸并轻微补偿源文件留白；其它书本图标不变。修改frontend/components/app-shell.js、frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/app-shell.test.js及本说明和总交接，新增上述SVG。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-fireworks-full.txt），git diff --check通过。浏览器控制当前不可用，375/390/430px及iPhone Safari实景待验收；正式路径首页及拼图／我的页面底部导航均可查看。D:/02日语/おめでどう，main，基础与当前HEAD仍db1fc0a，保留既有修改；未提交、未合并、未发布。

2026-11-05 所有语法详情页例文配色与字段标题胶囊调整：从用户参考图提取例文面板灰绿色#737E79，新增--color-surface-example并用于公共.study-panel，知识卡片、含义详情、接续详情及综合详情同步生效。详情中的“変形”“接続”加浅暖灰胶囊底框、淡边线和灰绿色小标题字，仅作用于这两个字段，不改变例文标签、释义色或问答页。修改frontend/styles/tokens.css、app.css、frontend/index.html缓存版本及本说明和总交接，未改数据和业务逻辑。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/detail-labels-full.txt），git diff --check通过。浏览器自动化当前不可用，375/390/430px和iPhone Safari实景未复验；验收路径学习首页→任一学习入口→打开语法详情，检查例文底色及变形／接续胶囊标题。D:/02日语/おめでどう现有main工作树、基础及当前HEAD仍db1fc0a，保留其他未提交修改，本轮未提交、未合并、未发布。

2026-11-05 含义／接续选项区底色统一：从用户最新参考图提取选项区浅暖灰#EDE9E6，更新公共--color-surface-neutral，并让含义与接续的答案区域共同使用该令牌（综合对应阶段同步生效）。选项按钮仍为图中米白#FAF7F1，选中／正误反馈保持原样。修改frontend/styles/tokens.css、app.css及frontend/index.html样式缓存版本；未改答题逻辑或后端。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/answer-surfaces-full.txt），git diff --check通过。当前无真实浏览器控制，375/390/430px及Safari未复验；正式路径学习首页→含义／接续可刷新查看。工作树D:/02日语/おめでどう、main，HEAD仍db1fc0a，保留既有修改；未提交、未合并、未发布。用户授权此类调整直接推进，无需另行确认。

2026-11-05 四个学习入口统一完成页、接续答对推进与点击详情调整待验收：新增components/practice-complete.js作为公共结束页，综合／知识卡片／含义／接续全部复用“練習は終わりました”与粉红“おめでどう”、唯一“返回首页”按钮，沿用上一轮居中样式。各入口进入结束页播放一次现有完成提示音，重绘不重复播放，遵守声音开关与音量。知识卡片最后一张继续向前滑动（手从左到右，或键盘ArrowRight）进入结束页，取代绕回第一张，下一次从首页进入重新从第一张浏览；不新增辅助卡片计入教材轮次的规则。综合当前可学队列结束也使用统一结束页，仍保留后台finished／missing及教材轮次判定；缺题未完成教材时不新建轮次。真正整轮完成后，用户再次从首页点击综合，调用既有restart=true正式接口开始下一轮，避免取消结果页重开按钮后无法继续学习。

正式接续defer模式首次干净答对显示450ms正反馈后自动保存、进入下一题；答错仍停留题面提示，随后答对进入详情并自动播放标题音频。点击详情非内部控件区域（或Enter／空格）回同一道已作答题面；点击题面非控件区域或中间语法框可查看详情，保留未答前看详情视为提示的规则。详情和作答页均复用connection-swipe-card手势：向右为下一题，向左回看上一已完成题的作答页面；未答详情右滑回本题，已答需复习详情／题面右滑将此语法放队尾等待干净重答，首次错误归属保留。回看详情点击返回对应历史作答页，不提交答案；详情音频、例文等控件不触发卡片切换。完成保存失败、错题保存失败和认证处理保持原检查，未直接写入正式用户记录。

本轮代码文件：frontend/components/practice-complete.js（新增）、meaning-practice.js、connection-practice.js、frontend/app.js、frontend/lib/comprehensive-app.js；测试文件frontend/tests/app-controller.test.js、connection-learning.test.js、comprehensive-render.test.js。相关功能文档与项目总交接同步更新，既有样式／数据合同／后端无修改。新增目标行为先失败（.tmp/all-completion-red.txt、comprehensive-end-red.txt、comprehensive-reentry-red.txt）；更新旧结果文案及已取消的手动推进断言，仍验证错误保存／最终保存失败重试及不重复写入；最终node --test frontend/tests/*.test.js为523通过、0失败（.tmp/four-end-final.txt），git diff --check通过。真实产品浏览器控制当前不可用，375/390/430px及iPhone Safari、实际音效未复验，不以测试数据或独立展示页冒充验收。验收路径：首页分别进入四个入口→完成当前内容→统一结束页→返回首页；接续另检查首次答对推进、错后答对详情、点击往返、详情左右滑动与队尾重练。页面内队尾／回看顺序不跨刷新持久化，仍按后台待答项恢复。工作树D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留已有未提交修改，未提交、未合并、未发布。

2026-11-05 接续卡牌按参考图调浅背景待验收：从用户提供的参考图读取主色，语法框背景#A2AAA6（浅灰绿色），下方选项区背景#E6E2DE（暖浅灰），选项按钮继续使用图中一致的米白#FAF7F1；增加--color-surface-sage／--color-surface-neutral令牌，保留标题、释义和播放图标米白色以及题句粉红高亮。公共.app-brand品牌字改为主题粉红色（含知识卡片／含义／接续／综合等复用页脚），未改排版或答题逻辑。修改frontend/styles/tokens.css、frontend/styles/app.css、frontend/index.html缓存版本及本说明和项目总交接。node --test frontend/tests/*.test.js为519通过、0失败，日志.tmp/connection-surfaces-full.txt，git diff --check通过。未更改后台数据；真实浏览器控制不可用，375/390/430px和iPhone Safari实景及颜色观感仍待用户验收。验收路径学习首页→接续，检查语法框、选项区、粉红色底部品牌。工作树D:/02日语/おめでどう，main，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留已有修改，未提交、未合并、未发布。

2026-11-05 接续练习配色调整待验收：中间语法／释义框复用例文面板的--color-accent-deep（当前#606e68灰绿色），标题、释义及播放图标使用米白色，键盘焦点用米白描边保持可见。题句语法高亮、填空默认文字和答对后的填入文字改用--color-accent-celebration粉红色，正确填空底色同步为淡粉；选项答对的绿色反馈保留，错误反馈与答题／滑动／详情交互均未修改。共享接续组件的综合阶段同步呈现相同配色。仅改frontend/styles/app.css、frontend/index.html的CSS版本及本说明／完整交接文档。完整前端node --test frontend/tests/*.test.js为519通过、0失败，日志.tmp/connection-colors-full.txt；git diff --check通过。未更改后端或账户数据。浏览器自动化当前不可用，375/390/430px及iPhone Safari实景未复验；验收路径学习首页→接续（以及综合接续阶段），查看灰绿色语法框、米白文字和粉红语法高亮。工作树D:/02日语/おめでどう，main，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留既有未提交修改；本轮未提交、未合并、未发布。

2026-11-05 含义练习完成页文案、居中排版与音效待验收：正式含义练习结果页仅显示两行“練習は終わりました”“おめでどう”（主题粉红色）及一个“返回首页”按钮，整体水平和纵向居中；移除原等级／计数／奖励文字、重新开始按钮及底部重复品牌字。按钮复用choose-level退出流程，在正式App返回学习首页；独立等级练习入口保留返回等级选择的语义。进入完成页时通过现有本地answer-correct.wav播放轻柔完成提示音，复用声音总开关与音量，替换之前播放，页面重绘不重复触发。不改变答题完成保存、教材轮次或拼图奖励的后台规则，未写入账户记录；本轮仅调整截图对应的含义结果页，接续和综合结束状态未修改。

修改文件：frontend/components/meaning-practice.js、frontend/meaning-practice-app.js、frontend/app.js、frontend/lib/audio-player.js、frontend/styles/app.css、frontend/index.html（CSS版本），frontend/tests/meaning-practice-render.test.js、meaning-practice-app.test.js、app-controller.test.js、audio-player.test.js，以及本功能说明和完整项目交接。目标测试先失败，记录.tmp/meaning-result-red.txt；相关四组测试123通过，最终node --test frontend/tests/*.test.js为519通过、0失败（.tmp/meaning-result-full.txt），git diff --check通过。未改后端。当前浏览器自动化不可用，未以独立展示页面代替真实产品验收；375/390/430px及iPhone Safari真机、完成音效实际听感待用户验收。验收路径：学习首页→含义→完成最后一道语法→检查两行文字／粉红色／居中布局与完成声音→返回首页。自动播放仍受浏览器策略及系统静音设置限制。工作树D:/02日语/おめでどう，main，基础及当前HEAD为db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留已有修改，未提交、未合并、未发布。

2026-11-05 含义练习答题／详情／回看规则调整待验收：正式学习入口首次干净答对，保留450ms答对反馈后自动进入下一题，不再显示详情。答错保持题面提示，之后答对才显示详情；进入详情强制自动播放该语法标题音频（仍尊重声音总开关与音量，不自动连播例句）。点击详情空白或文字区域、或聚焦后按Enter／空格，返回同一道题的已作答页；音频按钮、例文内部交互不触发返回。题面只读，继续右滑将此题移到队尾，保留后续干净重答要求。右向左回看统一显示作答页面及正确选项，不能重复提交或跳过当前未答题；会话内保留错题轮转的回看顺序，恢复后端会话时恢复已完成题的只读历史。旧复用控制器非defer模式保持兼容，综合与接续规则未改。

本轮修改：frontend/meaning-practice-app.js、frontend/components/meaning-practice.js、frontend/app.js、frontend/tests/meaning-practice-app.test.js、frontend/tests/app-controller.test.js，以及本功能说明和项目完整交接文档。修改前专项36通过；目标行为先失败（三项失败见.tmp/meaning-flow-red.txt），实施后专项99通过；最终完整前端node --test frontend/tests/*.test.js为517通过、0失败（.tmp/meaning-flow-full.txt，已在允许访问本机测试服务后重跑，首次受限运行EACCES不作为通过结果）。未更改后端、数据合同或正式账户记录。浏览器自动化控制当前不可用，未执行真实产品或375/390/430px及iPhone Safari验收；待用户从学习首页→含义，按首次答对／错后答对→详情点击返回／左右回看验收；浏览器自动播放仍受系统策略和静音设置影响。历史回看顺序在刷新后仅恢复后端已完成题，未完成错题的页面内顺序不持久化。工作树D:/02日语/おめでどう，main，基础及当前HEAD均db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；已有未提交修改全部保留，无暂存／冲突文件，本轮未提交、未合并、未发布。


2026-11-05 学习主页试用用户新背景：将C:/Users/LENOVO/Desktop/组 5.png原样复制为frontend/assets/learning/pink-pastoral-trial-2026-11-05.png（5087749字节；SHA256 37295BC3CD9AA6B5256AF3387FA74E5D5D26772CB7A8010A566CA739C3997A8E与原图一致），只替换学习路由当前生效的background-image，保留旧素材、位置与铺满规则，拼图／我的纸纹、颜色、布局、交互和数据不变。frontend/index.html更新app.css版本号使手机刷新获取新样式；frontend/tests/layout-contract.test.js同步当前首页背景资源断言。完整node --test frontend/tests/*.test.js在允许本机测试服务连接后514通过；首次受限运行13项EACCES，本机权限运行后全部通过，日志.tmp/home-background-trial-2026-11-05.txt。本轮浏览器控制工具不可用，未做375/390/430px产品截图及iPhone Safari真机验收，不以独立模拟页代替。用户刷新正式学习主页可直接试用。无后端修改／未重跑后端／未改教材和学习数据。本轮改动图片、app.css、index.html、layout-contract.test.js与本条两份文档。现有D:/02日语/おめでどう的main工作树，基础和当前HEAD db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它既有未提交修改；未提交／合并／发布。


2026-11-03 手机详情卡外框／内容整体居中：依据用户iPhone截图，仅在max-width430px下，将学习卡stage由底部单侧留白改为上下对称clamp(1rem,2.5svh,1.5rem)；保持此前收短后的总体卡高近似不变，卡片向下移动约17–21px（按740–852px高度计算，非实测）。详情专用选择器.grammar-card[data-role="grammar-card"]:not(.grammar-card--preview)改为纵向flex；header的margin-top:auto和content的margin-bottom:auto共享余量，将标题／读音／变形／释义／接续／例文作为一组垂直居中，保留段落原有左对齐。两部分flex-shrink:0，长内容超过卡高时auto margin归零，仍从顶部阅读并使用原卡片纵向滚动。简览内部、含义／接续题的两栏布局不做内容居中，外框／剪影仍统一，所有业务和交互不变。修改frontend/styles/app.css、frontend/tests/layout-contract.test.js及本条两份文档。先验证居中断言失败，再实施；完整node --test frontend/tests/*.test.js为514通过，日志.tmp/card-detail-center-full.txt。现有并行主题已把学习选中态改回绿色、教材进度改为独立深绿色；不改实际颜色，仅把旧硬编码深玫瑰断言同步为主题作用域／有效颜色断言，避免本轮覆盖其它任务。真实知识卡入口尝试时电脑会话因手机登录替换，停留登录页；未重新登录挤占用户手机。未使用模拟页面或提供伪验收截图。因此375/390/393/430px浏览器实景、长内容滚动和iPhone Safari真机仍待验收，用户手机刷新即可查看。无后端改动／未重跑后端，未产生答题或清空记录。D:/02日语/おめでどう现有main工作树，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留所有其它未提交修改，本轮未提交／合并／发布。


2026-11-03 修复首页教材加载失败（手机与电脑来源冲突）：先在真实首页复现，临时诊断确认进度POST返回403 csrf_failed；教材GET正常返回schema1.2／8张且normalizeDocument通过。后端当前OMEDETOU_PUBLIC_ORIGIN为http://192.168.66.117:4173，电脑使用http://127.0.0.1:4173，原单来源比较误拒绝电脑请求。新增Settings.additional_public_origins／OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS精确白名单：默认空列表、逗号配置、去重／去末尾斜杠，拒绝通配符、路径、账号信息、非HTTP(S)与无效端口；auth_context仅把原单来源相等改为显式集合匹配，原Cookie／请求头／数据库令牌hash／登录校验全部保留，未配置IP和端口仍403，无CORS放开或代理Origin改写。桌面启动脚本启动后端时自动添加其自身预览来源，避免手机配置时电脑预览再次失败。正式服务保留手机公开来源，并显式增加127.0.0.1:4173，8766仍只监听loopback；重启后端生效，没有直接改教材或学习记录。调试日志已移除。先补测试确认旧实现本机来源403，再实现。后端专项41通过；完整.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/textbook-load-full -p no:cacheprovider为579 passed、20 subtests passed，184.99秒，日志.tmp/textbook-load-backend-full.txt。完整node --test frontend/tests/*.test.js513通过，日志.tmp/textbook-load-frontend-full.txt。前端测试初次出现当前并行视觉修改导致的旧背景／封面断言失败，仅将断言同步为当前pastoral-study背景／accent-celebration封面，不改变实际视觉代码。代码修改src/omedetou_admin/config.py、auth_context.py、scripts/start-omedetou.ps1；测试修改tests/admin/test_auth_api.py、test_mail_service.py、frontend/tests/desktop-launcher.test.js、layout-contract.test.js；文档frontend/README.md、app-learning-shell.md及本交接文档。正式验收：后端重启后电脑旧会话被手机登录替换；使用此前授权账号重新登录一次，首页成功显示蓝宝书Round1 5/8、四入口启用，后续手机再次登录替换电脑，停止重复登录，账号单设备规则保持。没有清空或代答。截图.tmp/textbook-load-restored.png（真实已加载页面，430px外壳，原视口1280x720裁剪）。375/390/430px视口复查因当前活跃标签与viewport能力绑定不同未完成；不把宽度1280的返回记录宣称手机宽度实测。iPhone Safari真机待用户手机刷新验收，手机／本机来源并用由认证专项测试覆盖。工作树D:/02日语/おめでどう，main，基础与当前HEAD db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改，未提交／合并／发布。


2026-11-03 首页色样深玫瑰／学习实色导航：用户80x21纹理色样RGB中位数127/55/61，取#7F373D；仅学习路由新增--color-learning-selection，应用到小羊常态淡描边／选中加粗描边、选中标签、等级选中态与键盘焦点、教材进度填充。不改全局色令牌、现有粉色田园背景／封面，也不改变其它页面。学习底部导航恢复var(--color-surface-card)实色，实际rgb(250,247,241)且无透明；拼图／我的保留原半透明规则。修改frontend/styles/app.css、frontend/tests/layout-contract.test.js及本条两份文档。修改前完整前端512项为510通过2失败，失败为旧pink-hills背景断言和旧绿色封面断言，与当前并行修改后的pink-pastoral背景／玫瑰封面不符；保留实际页面代码，仅同步旧断言名称及现有样式。新深色／实色导航断言在实施前确认失败。最终node --test frontend/tests/*.test.js513通过，日志.tmp/home-accent-full.txt，基线.tmp/home-accent-baseline.txt。本轮无后端修改／未重跑后端。正式浏览器375/390/430px测得变量#7f373d、羊描边该色65%透明度、底部导航rgb(250,247,241)、横向溢出0。首页当前显示教材加载失败；浏览器只读打开正式/api/learning/cards返回schema1.2及8张卡，离线normalizeDocument校验成功，但首页进度加载未恢复。未使用模拟数据，未修改进度或教材；因此选中状态／教材进度条的完整真实交互与截图尚未验收，iPhone Safari真机未测。未强行重新登录或清空状态。工作树D:/02日语/おめでどう，main分支，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改；未提交／合并／发布。


2026-11-03 手机学习卡片纵向收短：针对用户iPhone16反馈，仅在max-width:430px的手机视口下，公共.app-shell--card-browser .card-stage底部预留由4px增至clamp(2rem,5svh,3rem)，在740–852px可用高度估算缩短约33–39px；知识卡简览／详情、含义、接续及综合同类卡片共用外框。详情头部padding收紧为1.1rem 1.35rem 1rem，正文横向1.35rem、用法上下1rem/1.1rem；含义提示／选项区和接续题区内边距适当收紧，保留提示预留位以防答错标题跳动，保留原48px含义选项／较高接续选项和音频44px点击区域，长内容仍可纵向滚动。主学习首页教材面板、底部导航、拼图、我的背景与业务不变。修改frontend/styles/app.css、frontend/tests/layout-contract.test.js以及本条两份文档。先补手机尺寸合同测试并确认旧实现失败，再实施；完整node --test frontend/tests/*.test.js512通过，日志.tmp/mobile-shorter-cards-full.txt，git diff --check无补丁错误。没有后端代码改动，未重跑后端。尝试真实知识卡路由时因用户手机登录导致桌面账号被登出，停在“另一设备登录”页；未强制重新登录以免挤掉手机会话，也未使用模拟页面替代正式验收。因此本轮375/390/393/430px与393x740/852的真实产品截图和Safari真机验收均未完成，上述像素减少量为CSS计算估算而非浏览器实测。用户可在手机刷新知识卡、含义、接续或综合自行验收，本轮不产生答题／清空学习记录。基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，现有main工作树D:/02日语/おめでどう，保留其它未提交修改；未提交／合并／发布。


2026-11-03 学习恢复原背景／导航透出纹理：仅学习首页恢复到上一次纸纹替换前的frontend/assets/learning/pink-hills-background.png；拼图和我的继续使用用户提供的common/paper-texture-background.png，布局／业务／数据不变。底部导航的卡片色不透明度由92%降至60%，去除原18px背景模糊，使底层插画或纸纹自然透出；导航按钮、选中态、点击区域、高度和安全区规则不变。修改frontend/styles/app.css、frontend/tests/layout-contract.test.js以及本条两份文档。先验证新背景／导航回归断言失败，再实施；完整node --test frontend/tests/*.test.js为511通过，日志.tmp/learning-restore-nav-full.txt。正式首页375/390/430px均恢复pink-hills背景、导航透明度0.6／backdrop-filter:none、导航高度61.1125px、横向溢出0；底部导航切换奖励和我的仍读取paper-texture背景、导航高度相同，控制台无error/warn。截图.tmp/learning-restored-background-390.png与.tmp/rewards-texture-nav-390.png。iPhone Safari真机未测；本轮无后端修改／未重跑后端，未产生作答记录或修改后台资料，首页进度仍Round1 5/8。现有main工作树D:/02日语/おめでどう，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它既有未提交修改；未提交、合并或发布，页面停在学习首页供验收。


2026-11-03 三个主页面通用纸纹背景：将用户提供的C:/Users/LENOVO/Desktop/图层 28.png原样复制到frontend/assets/common/paper-texture-background.png，1798775字节，SHA256 45815D7D3F2E13F939AAB6603F782CDA75A48322FF46E42CE3800E225142C89F，与来源一致。frontend/styles/app.css在现有公共导航外壳与学习外壳上共用此背景，cover／center／no-repeat，不改变卡片、底部导航、路由或学习记录；保留原图与已有其它背景资产。frontend/tests/layout-contract.test.js替换旧草地背景断言为共享纸纹回归断言，先验证失败再实施。完整前端node --test frontend/tests/*.test.js为511通过，日志.tmp/shared-paper-full.txt。本轮无后端修改／未重跑后端。正式入口学习→底部拼图→我的→学习，三个页面在375/390/430px中均读取同一背景、横向溢出0，控制台无error/warn。当前十一月拼图尚未发布，真实空态下检查背景，没有使用模拟数据。截图.tmp/shared-paper-learning-390.png、.tmp/shared-paper-rewards-390.png、.tmp/shared-paper-me-390.png。学习进度仍Round1 5/8，未作答或修改正式数据。iPhone Safari真机未测。修改文件为新增图片、app.css、layout-contract.test.js以及本条两份文档；D:/02日语/おめでどう现有main工作树，保留其它任务既有未提交修改。本轮未提交／合并／发布，浏览器保留学习首页供验收。


2026-11-03 译字留白／接续详情／答题音效：翻译圆圈维持17px、中线对齐不变，内部“译”字号由13.6px降到11.2px，约44px点击区不变。共享音频播放器新增feedback方法，使用本地生成的轻柔正确升音／错误降音WAV，服从声音总开关与音量，切换路由会停止；综合、独立含义和独立接续接入，历史回看不播放答题音效。综合含义／接续作答后选项着色并显示√/×，停顿700ms后保存／继续；保存锁阻止重复点击。知识卡滑动不播放答错音。综合接续语法气泡接入详细语法卡，详情复用右侧剪影与正式卡片；未作答看详情右滑回原题，不跳过题目或写进度。独立接续原有点击详情和答错提示／答对停留流程保留。新增资产frontend/assets/audio/answer-correct.wav、answer-wrong.wav（各15404字节，24000Hz单声道）；dev-server仅增加这两份音效白名单与audio/wav类型，重启本机4173预览生效。变更涉及frontend/styles/app.css、frontend/app.js、frontend/lib/audio-player.js、frontend/lib/comprehensive-app.js、frontend/dev-server.mjs及audio-player／app-controller／connection-learning／comprehensive-render／layout-contract／dev-server测试和本条两份说明文档。先验证新行为测试失败再实现；完整`node --test frontend/tests/*.test.js`511通过，日志`.tmp/answer-feedback-full.txt`。本轮后端未改动、未重跑。真实预览两份音效均HTTP200且audio/wav；综合当前含义答对后观察到选项锁定与短暂停顿，随后可学进度5/8（其中3条仍等待接续补题），没有重置账号。独立接续点击语法气泡已进入详情且右滑回原题；综合详情与700ms先反馈后提交由专项测试覆盖。继续检查独立接续答错时，正式账号被另一设备登录，跳转登录页，错题保存未确认成功；未强制重新登录或绕过认证，之后的真实答错音效／多宽度检查未完成。iPhone Safari真机未测；没有宣称真人听音验收通过。基础与当前HEAD为db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，main工作树D:/02日语/おめでどう，保留其它未提交修改。本轮未提交／合并／发布。


2026-11-03 综合统一仅右侧卡片剪影：公共renderCardStage支持neighbors:'next'，原有布尔配置行为不变；综合知识卡简览／详情、含义题、接续题及其回看统一传入单侧配置，即使综合含义当前只有一题也显示右侧剪影。左侧装饰节点不渲染，不展示未来题目内容。独立知识卡与辅助练习保持原样。修改`frontend/components/page-shell.js`、`frontend/components/meaning-practice.js`、`frontend/components/connection-practice.js`、`frontend/lib/comprehensive-app.js`、`frontend/tests/comprehensive-render.test.js`以及综合说明和本交接文档。先验证旧实现的三阶段／详情剪影断言失败，再实现；完整前端`node --test frontend/tests/*.test.js`505通过，日志`.tmp/comprehensive-right-only-full.txt`。本轮无后端修改，未重跑后端。真实API综合接续页面375/390/430px均left=0/right=1、无横向溢出，未作答向右滑动仍停留原题，进度1/8不变；控制台error/warn为空。未答题或直接写入后台数据。截图`.tmp/comprehensive-right-only-390.png`。知识卡／含义及回看由组件回归测试覆盖；iPhone Safari真机未测。页面保留待答接续题供验收。工作树`D:/02日语/おめでどう`、分支main，基础与当前HEAD仍为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`。保留所有原有未提交修改；本轮未提交／合并／发布。


2026-11-03 综合双向回看／翻译按钮对齐：`frontend/lib/comprehensive-app.js`在本次页面会话内保存成功提交后的已访问阶段快照，知识卡、含义与接续均支持手指从右往左回看、从左往右返回后续页面；当前未答练习不能靠右滑跳过。历史题选项禁用，保留所选状态，继续当前学习时只提交当前项目，进度保持服务端当前值；知识卡查看详情不推进进度。队列末尾完成页也可回看。回看列表仅存在于本次挂载，刷新／退出重进后恢复服务端当前进度，不恢复本地历史；不新增数据合同或后台历史表。保存失败不加入历史。`frontend/styles/app.css`把翻译圆钮由26.4px缩到17px，译字与翻译文字同为13.6px，与首行19.72px行框中线相差约0.01px；伪元素保留约44.2px点击范围。综合翻译开关同步aria-expanded及标签。共享接续卡片同步样式。新增`frontend/tests/comprehensive-render.test.js`回看／回到当前／禁用历史作答／无重复保存测试，`frontend/tests/layout-contract.test.js`更新翻译尺寸对齐断言；均先验证旧实现失败。完整前端`node --test frontend/tests/*.test.js`505通过，日志`.tmp/comprehensive-back-translation-full.txt`；本轮无后端改动，未重跑后端。正式综合验证：当前接续作答后下一知识卡；从接续向左回到刚做过的含义且选项禁用，向右返回原接续，进度保持1/8。375/390/430px翻译按钮均17px、首行中线对齐、无横向溢出，控制台无error/warn，截图`.tmp/comprehensive-translation-aligned-390.png`。验收产生1次接续正确与1次含义正确的正常学习记录，没有直接编辑正式数据；当前停在待作答接续供用户验收。iPhone Safari真机未测。修改文件为上述两个代码文件、上述两份测试及综合说明／总交接文档。工作树`D:/02日语/おめでどう`，分支main，基础与当前HEAD为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`，保留原有未提交修改；本轮未提交、合并或发布。


2026-11-03 综合知识卡默认简览与相邻剪影：`frontend/lib/comprehensive-app.js`复用renderGrammarPreview、renderGrammarCard和renderCardStage，新语法知识卡阶段默认只显示名称、读音／播放及粉色释义；点击卡片或Enter/空格在简览和详情间切换，音频按钮与例文面板不触发切换。两种状态使用知识卡浏览公共外框和相邻卡剪影。保留右滑继续，不增加继续按钮；查看详情不写入进度、不重播读音。`frontend/styles/app.css`增加综合卡框的纵向触摸滚动与键盘焦点样式；`frontend/tests/comprehensive-render.test.js`增加默认简览、两侧剪影、点击切换、无保存／无重播回归断言。先验证旧实现测试失败，再实施；完整前端`node --test frontend/tests/*.test.js`为504通过，日志`.tmp/comprehensive-preview-full.txt`。本轮没有后端代码改动，未重跑后端；上一轮完整后端577及20子测试通过。正式API页面在375/390/430px中简览及详情均有2个相邻剪影、无横向溢出，切换前后进度均0；控制台error/warn为空。截图`.tmp/comprehensive-preview-390.png`与`.tmp/comprehensive-detail-neighbors-390.png`，验收路径：首页→综合→简览→点击语法标题看详情→再点击返回简览。页面保留简览状态，未替用户滑动或作答以推进进度。iPhone Safari真机未测。工作树`D:/02日语/おめでどう`、分支main、基础与当前HEAD为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`，保留其它既有未提交修改，本轮未提交／合并／发布。


本次最终验证：完整前端`node --test frontend/tests/*.test.js`为503通过；完整后端`.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/card-first-pytest -p no:cacheprovider`为577 passed、20 subtests passed（196.66秒）。后端专项6通过；日志`.tmp/card-first-full-frontend.txt`、`.tmp/card-first-full-backend.txt`。工作树`D:/02日语/おめでどう`、分支main、基础与当前HEAD仍为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`。本轮代码与测试改动为`frontend/app.js`、`frontend/lib/comprehensive-app.js`、`src/omedetou_admin/comprehensive.py`、`frontend/tests/app-controller.test.js`、`frontend/tests/comprehensive-render.test.js`、`tests/admin/test_comprehensive.py`，以及本条所在三份说明文档。未提交、未合并、未发布。


2026-11-03 含义自动读音／综合知识卡前置：含义题每次进入新语法自动播放标题音频，即使autoplay_title_audio设置关闭，仍遵循sound_enabled和volume；同题选项反馈重绘不重复播放。综合通过onPresent复用音频播放器。新语法顺序改为知识卡→含义→接续；知识卡右滑继续，不新增继续按钮。服务端introduced保存已展示卡片，错项队尾只重做未通过项目；兼容原来的知识卡中途进度，不清空已通过记录。缺接续题的语法仍等待补题。先补回归测试，旧实现含义自动播放及新学习顺序均失败，再实施修改。完整前端503通过，后端综合专项6通过。正式页面：综合知识卡右滑→含义的播放按钮aria-pressed=true；独立含义首次进入与下一语法均观察到播放状态，作答与右滑正常；375/390/430px综合含义无横向溢出，控制台无error/warn。当前账号原已通过接续，因此综合含义通过后正常保留完成进度；新建完整顺序由后端接口测试覆盖。截图`.tmp/card-first-comprehensive-390.png`、`.tmp/meaning-autoplay-next-390.png`。iPhone Safari真机未测，浏览器首次播放仍受系统媒体策略约束。测试通过正常学习接口产生作答／知识卡继续记录，没有直接编辑正式教材数据。本轮未提交／合并／发布。


本次最终验证：完整前端502通过；完整后端`.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/comprehensive-tail-pytest -p no:cacheprovider`为576 passed、20 subtests passed（213.38秒），日志`.tmp/comprehensive-tail-python-full.txt`；`git diff --check`无补丁错误。

2026-11-03 综合学习详情去继续按钮／队尾重练：本轮位于`D:/02日语/おめでどう`，分支main，基础与当前HEAD均为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`。保留此前及其它任务未提交修改。改动`frontend/lib/comprehensive-app.js`、`frontend/styles/app.css`、`frontend/tests/comprehensive-render.test.js`、`src/omedetou_admin/comprehensive.py`、`tests/admin/test_comprehensive.py`及综合功能说明与本交接文档。详情底部继续按钮删除；左往右滑动或右方向键继续，重复手势受保存锁保护；错项按队尾重练，旧due/after门槛忽略，不修改正式教材资料与数据合同。先验证旧实现测试失败；完整前端`node --test frontend/tests/*.test.js`为502通过，后端专项`.venv/Scripts/python.exe -m pytest tests/admin/test_comprehensive.py -q -p no:cacheprovider`为5通过。正式验收路径：首页→综合→含义作答→详情→右滑；375/390/430px均无横向溢出、无继续按钮，控制台error/warn为空，截图`.tmp/comprehensive-no-continue-390.png`。验收通过产品正常接口产生含义作答与知识卡继续记录，没有直接编辑后台数据。已重启本机8766服务启用新队列规则。iPhone Safari真机未测。未提交、未合并、未发布，浏览器保留综合页面。


2026-11-03 含义提示出现时位置稳定修复待验收：提示槽始终预留clamp(3.5rem,9svh,4.5rem)固定弹性基准，出现例句时在槽内显示／滚动，不再挤压语法标题与读音。选项的对错标记列固定1rem，防止新增×／√后文字换行导致选项高度及垂直位置变化。仅修改frontend/styles/app.css和layout-contract.test.js，不改答题规则与API。目标回归先失败，完整node --test frontend/tests/*.test.js为501通过、0失败，日志.tmp/meaning-stable-hint-full.txt。真实正式页面がきっかけで错误选项触发提示，375×667、390×844、430×844逐一比较提示出现前后：标题位移0px、读音位移0px、四个选项位移均0px、选项高度变化均0px；无横向溢出，控制台无error/warn。正常产生该题一次错答记录，未手工修改资料或题目。截图.tmp/meaning-stable-hint-390.png。Safari真机未测；main工作树D:/02日语/おめでどう，HEAD db1fc0a，本轮未提交／未合并／未发布，其他未提交改动保留。

2026-11-03 接续回看作答页及提示再答规则待验收：正式接续模式回看上一语法时显示当时的作答页面（所选答案、正确状态、翻译状态），不直接展开详情；已完成选项只读，点击绿色语法框才进入该历史语法详情，详情右滑到下一语法的作答页，不退回同一语法的作答页；支持多条历史逐张回看。正常当前题答对后打开详情右滑仍按原正确／队尾逻辑推进。当前题尚未作答时查看详情，右滑返回本题且保留状态，同时标记本次用过提示；随后答对仅移到队尾，不保存完成，后续未查看提示的干净答对才完成。提示查看本身不产生错答记录，实际错误与提示重试分别保留首次答题归属。题目答案快照与重试标记为当前页面会话状态，刷新不持久化其重排／查看标记，仍按正式后台待答列表恢复。修改frontend/app.js及connection-learning.test.js，两项新回归覆盖历史作答页→手动详情→下一语法，以及查看提示→再答→队尾→干净答对，完整node --test frontend/tests/*.test.js为500通过、0失败，日志.tmp/connection-history-hints-full.txt。真实390px页面验证がきっかけで未作答查看详情→右滑回原题→选对→右滑进入得ない，进度仍0/2；未发出完成或错误记录请求。历史作答页完整路径由独立测试覆盖，本轮未增加正式完成记录。控制台无error/warn；Safari真机未测，布局未改沿用之前375/390/430px验收。main工作树D:/02日语/おめでどう，HEAD db1fc0a，未提交／未合并／未发布，保留所有既有工作区变更。

2026-11-03 接续控件尺寸微调待验收：译按钮可见圆圈由44px恢复1.65rem（26.4px），用透明伪元素扩展触控范围，展开状态仍为主题粉色小圆圈。四选项最小高度由clamp(3rem,8svh,4.4rem)增为clamp(3.8rem,9.5svh,5.2rem)，实际375×667为63.38px，390／430×844为80.18px，较之前约增10–13px。只修改frontend/styles/app.css和布局回归；新增目标测试先失败，完整node --test frontend/tests/*.test.js为498通过、0失败，日志.tmp/connection-controls-full.txt。正式页面375／390／430px无横向溢出，四选项均在屏幕内；翻译展开通过，控制台无error/warn。截图.tmp/connection-small-translate-taller-options.png。Safari真机未测；main HEAD db1fc0a，本轮未提交／未合并／未发布，未提交练习答案或改正式后台数据，保留原有工作区改动。

2026-11-03 接续手动推进与气泡详情入口（取代答对自动详情）：正式接续deferWrongAnswers模式答对后不再创建自动切换定时器，停留正确选项／填空／提示结果，用户从左向右滑才继续；曾错答仍移队尾，直接正确仍通过原接口保存推进。中间绿色语法名称及释义改为可键盘操作的详情按钮，与读音按钮为两个独立按钮，避免点击音频触发详情；点击打开对应语法详情。未作答时允许查看，详情右滑返回原题并保留状态，不能跳过未答题；答对后的详情可右滑继续。顶部退出仍回学习首页。修改frontend/app.js、components/connection-practice.js、styles/app.css及connection-learning回归；目标测试先失败，完整node --test frontend/tests/*.test.js为497通过、0失败，日志.tmp/connection-manual-verified.txt。覆盖未答题查看详情不完成、正确选项不创建计时器、气泡打开详情、直接从正确答题页右滑保存推进。真实390px正式页面得ない气泡→详情→右滑回未答题通过；点击正确あり后保持选项页，未自动切换，未触发完成保存；未继续执行真实保存滑动以免重复正式记录。读音控件独立、焦点样式及44px触控区保留。Safari真机未测，布局沿用前轮375/390/430px验收。工作树D:/02日语/おめでどう，main，HEAD db1fc0a，本轮未提交／未合并／未发布。

2026-11-03 接续提示顺序纠正：正式deferWrongAnswers模式不再答错立即显示详情。答错先在当前题显示错误选项与接续提示，允许继续选择；选对后保留原短暂停留，再进入详细语法卡。详情右滑：本次曾错答则移队尾、不计完成；本次直接选对则通过原完成接口保存并推进。详情左上角仍回学习首页，首次错误归属和独立错答记录不变。修正frontend/app.js，补充components/connection-practice.js在选项页保存失败时的重试按钮，以及connection-learning.test.js。目标测试先失败，完整node --test frontend/tests/*.test.js为497通过、0失败；日志.tmp/connection-hint-final.txt。覆盖错答提示且不出现详情、选对后才详情、右滑错题队尾、首次正确后详情及继续后才计进度。正式页面能正常载入真实题目；为避免上一轮401与重复错答写入，本轮未再次提交真实答案，实际保存全链路仍需有效登录状态下复验。布局沿用此前375/390/430px验收，Safari真机未测。main HEAD db1fc0a，本轮未提交／未合并／未发布。此记录取代之前“接续答错即详情”的行为描述。

2026-11-03 本轮验收补充：用户已明确授权重试当前这一条错题记录，实际重试后后台日志为401 Unauthorized（初次与重试均401），不是题目缺失。未继续反复写入或改变登录会话。两处错题记录保存catch已复用handleAccountError，遇账号失效交给原认证流程，避免一直卡在普通保存重试。最后完整前端497通过，日志.tmp/connection-frame-auth-final.txt。页面布局与翻译验收通过；真实保存后继续滑动的完整链路仍须恢复有效登录后复验。本轮仍未提交／发布。

2026-11-03 接续卡牌排版待验收：接续题目及语法详情复用知识卡片／含义的renderCardStage、两侧边缘和固定外框。题目卡内顺序为例句→语法名称／释义说明块→44px翻译按钮→提示；下半部为四个2×2选项。例句覆盖整卡单行标题样式，正常多行显示；上方内容与下方选项均可在长内容时独立滚动。接续问题卡支持右向左回看已完成上一题，详情从左向右继续（未答对的题不能横滑跳过）；沿用既有错题队尾逻辑，不改综合／后台API合同。修改frontend/components/connection-practice.js、page-shell.js、frontend/app.js、lib/meaning-card-navigation.js、styles/app.css及接续／布局测试。目标排版回归先失败，最终node --test frontend/tests/*.test.js为497通过、0失败，日志.tmp/connection-frame-final.txt。正式浏览器375×667／390×844／430×844均无横向溢出，例句完整3行，说明块在例句下方、翻译再往下，四选项存在；翻译展开和收起已验证。截图.tmp/connection-card-layout-390.png。详情外框显示已验证；答错时正式错题记录保存出现失败，重试按钮可见。自动审批拒绝重试，理由是写入正式学习记录且有重复记录风险，未绕过；已向用户集中请求仅重试当前记录的授权，故本轮完整实际保存及详情推进链路尚未通过。独立回归覆盖滑动重排。iPhone Safari真机未测。工作树D:/02日语/おめでどう，main，基础／当前HEAD db1fc0a；本轮未提交、未合并、未发布，保留全部原有工作区改动。

2026-11-03 整张卡片手势方向统一（取代前文左滑下一题）：用户指定从左向右滑动为下一张／继续，从右向左滑动回看上一张。原知识卡片此前也是相反方向，现与含义卡牌、接续详情一起调整。新增navigation.js的resolveCardSwipe，整卡使用新函数，卡内例文／注意继续使用原resolveSwipe，防止扩大修改范围。键盘左右键语义不变。更新frontend/app.js、lib/meaning-card-navigation.js及导航／卡片控制器／含义手势／接续回归。新方向测试先失败，完整node --test frontend/tests/*.test.js为492通过、0失败，日志.tmp/swipe-direction-full.txt。正式390px浏览器确认知识卡右滑1/4→2/4、反滑2/4→1/4；含义历史详情右滑回当前得る选择题，控制台无error/warn，不提交答案。接续详情方向由回归验证。布局未改，沿用既有375/390/430px验收；Safari真机未测。工作树D:/02日语/おめでどう，main，HEAD db1fc0a，本轮未提交、未合并、未发布。

2026-11-03 含义提示顺序纠正（取代上一条含义答错即详情）：上一轮误将含义的错误选项直接切换到详情，现恢复为错答保留当前选择题、显示例句提示并继续作答，连续多次错答也不自动打开详情；只有选对后才进入详情。详情左滑继续：本次曾错答的题目移队尾而不计完成，后续干净答对并看完详情后才保存完成；首次错误记录保留。详情返回学习首页不变，接续本轮未改。修改frontend/meaning-practice-app.js及含义控制器回归；目标测试先失败，完整node --test frontend/tests/*.test.js 491通过、0失败，日志.tmp/meaning-hints-verified.txt。真实正式页面得る错答后仍显示四选项及例句提示，选对后才出现详情，控制台无error/warn。尚未提交、未合并、未发布，main HEAD仍db1fc0a。

2026-11-03 辅助练习错题队尾与详情出口调整待验收：正式App及独立含义浏览器入口启用deferWrongAnswers模式，保留复用控制器旧调用兼容默认。含义答错即展示详情，详情左滑将当前错误题从待答位置移到队尾，展示下一道选择题，不计完成；之后答对才推进并保存，首次错误归属保留。详情左上角choose-level在嵌入App回学习首页。接续同样答错即详情，左滑移队尾、错误记录独立保存；失败时有可重试提示且不允许静默推进，首次错误标志随重排保留。正确项仍按既有保存接口完成，综合学习逻辑不变。修改frontend/meaning-practice-app.js、components/meaning-practice.js、frontend/app.js及含义／接续回归测试。新增含义队列回归先确认失败，最终node --test frontend/tests/*.test.js为491通过、0失败，日志.tmp/deferred-final.txt。正式浏览器：含义甲斐がある错答→详情→左滑得る选择题，答对得る后甲斐がある再次出现，历史详情顶部返回进入学习首页；接续甲斐がある错答→详情→左滑得る选择题，进度仍0，控制台无error/warn。验收正常产生含义1条完成和两类错答记录，无手动数据修改。当前队尾顺序保存在页面会话；刷新按后台未完成列表恢复，错题不会被当作完成，但页面内重排顺序不跨刷新持久化。Safari真机未测；本轮未更改布局，沿用此前375/390/430px验收。工作树D:/02日语/おめでどう，main，基础与当前HEAD db1fc0a；本轮未提交、未合并、未发布。

2026-11-03 练习卡牌与顶部统一待验收：综合（含义／卡片／接续三阶段）、独立含义、接续及其卡片回顾复用top-bar.js：左右44px圆形图标、中间细进度条，去掉右上角上一语法可见文字；右侧图层图标在辅助练习中保留回顾已完成语法的可访问入口，无历史时禁用。含义问题复用page-shell.js导出的renderCardStage和知识卡片外框／两侧边缘，卡内上下两栏分别显示语法读音播放与四个选项，长内容在对应栏内滚动。历史详情也使用同一外框与品牌页脚，返回改用左上角，题目与历史外框实测坐标及高度完全一致。新增meaning-card-navigation.js：右滑回看已完成语法，左滑依序返回当前题；未完成题不能被横滑跳过，不新增完成记录。捕获滑动后的合成点击避免误答，排除音频／内部例文面板手势，纵向滚动保留；键盘方向键支持历史浏览并保持焦点。服务器已完成项作为只读historyQuestions恢复，仍不进入待答队列、不更改原答题／保存／轮次逻辑或API合同。

实现文件：frontend/components/top-bar.js、page-shell.js、meaning-practice.js、connection-practice.js；frontend/app.js、meaning-practice-app.js、lib/comprehensive-app.js、lib/meaning-card-navigation.js、styles/app.css。新增导航、综合三阶段渲染测试，更新含义控制器／渲染、接续、布局回归。新增两项目标行为先失败，最终node --test frontend/tests/*.test.js为489通过、0失败，日志.tmp/practice-cards-accepted-state.txt。真实浏览器路径学习首页→含义／接续／综合：375/390/430px无横向溢出，375×667四选项可见；含义真实答对后推进并保存1题，右滑回看／从选项区域滑动防误答／左滑返回均通过；刷新恢复历史、键盘连续回看并保持焦点通过，前后卡框在390px宽均为x20、y67.6、宽350.4、高748.73。综合真实进度仍2/8；接续与综合顶部均两个图标、无旧文字，控制台无error/warn。长文案与内部滚动由渲染及布局回归覆盖，未用模拟数据替代正式产品验收。Safari真机与非零安全区未测。截图.tmp/meaning-card-layout-390.png。工作树D:/02日语/おめでどう，main，基础及当前HEAD均db1fc0a；本轮未提交、未合并、未发布，保留此前书籍视觉调整及其他既有未提交改动；未手工修改正式教材／题目。

2026-11-03 教材首页视觉微调待验收：信息框圆角由--radius-md（20px）改为--radius-sm（12px）。蓝宝书原图不修改，增加独立封面叠色容器，以--color-ink-primary深绿为底，原图grayscale(1) contrast(1.4)后screen混合，isolation:isolate限制合成范围，保留原版封面文字与图案。修改frontend/components/learning-home.js、frontend/styles/app.css和layout-contract回归测试；相关基线31项通过，新断言先失败，完整node --test frontend/tests/*.test.js为478通过、0失败。375/390/430px正式API首页圆角均12px，封面底rgb(23,60,51)，无横向溢出，导航61.11px，控制台无error/warn。iPhone Safari真机未测，CSS混合效果仍需真机确认。截图.tmp/book-green-corners-390.png。工作树D:/02日语/おめでどう，main，基础与当前HEAD均db1fc0a；本轮未提交、未发布，原有工作区改动保留，未修改后台数据。

2026-11-03 含义答题后“卡片加载失败”修复：根因为前端预览代理统一拒绝冒号，拦截正式题目编号card_<id>::<usage>的complete／wrong请求并返回400，尚未到达后台。只放行合法32位会话ID、card_十六进制ID及数字用法序号对应的两条学习接口；其他冒号路径、目录穿越、静态文件和API白名单限制保留。增加真实练习客户端→本机代理→测试后端回归，先确认400失败再修复。完整工作区前端477通过、0失败。正式数据只读投影确认8卡／5接续，蓝宝书N2为4卡／4接续。重启本机4173后，正式浏览器含义答对保存切下一题、错答保存后重答显示卡片详情、接续错答→卡片回顾→返回重答→完成保存均通过。验收正常产生1条含义完成、1次含义错答记录及1条接续完成记录，未手工修改教材或题目。无新增控制台错误；Safari真机未测。此次仅提交代理修复、回归测试与交接，不纳入原有桌面预览及接续内部行为改动。

2026-11-03 本地main整合记录（取代下方历史“未提交”状态）：用户明确授权提交到main；当前checkout本来就是main，不产生多余合并提交。本轮包含教材字段与导入表单／回填脚本、教材首页与封面／小羊入口、综合学习及轮次、教材＋多等级辅助范围、独立卡片简览／详情／标题音频及共用进度条。本次去掉进度数字背后的浅色圆角底，保留纯数字和细圆角轨道。基线5ac8019b3921fea37fba5a0b258946f003e71858，目录D:/02日语/おめでどう。为保护既有修改，通过Git索引逐块分离接续内部答题／复习行为、旧音频动画和触控修复、桌面预览及启动脚本等无关改动；这些仍保留在原工作区。待提交快照独立导出到D:/02日语/learning-main-verification-20261103；在该快照运行node --test frontend/tests/*.test.js为454通过、0失败，完整原工作区为476通过、0失败。两者测试数不同是因为原有未提交功能未纳入本轮。快照后台执行 D:/02日语/おめでどう/.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/learning-main-pytest-20261103 -p no:cacheprovider，575 passed、20 subtests passed（202.17秒）；日志保存在原工作区.tmp/learning-staged-python.txt，前端快照日志.tmp/learning-staged-node2.txt。390px正式卡片页确认纯数字、透明背景与0px圆角；上一轮375/390/430px全入口验收仍有效。iPhone Safari真机未测。新增样式测试先失败后通过；git diff --cached --check无错误。不推送、不发布、不删除分支或工作树、不修改正式后台数据。实际提交号以main最新的学习功能整合提交为准。

2026-11-03 共用学习进度条／首页位置待验收：知识卡片、综合三阶段、含义及接续顶部统一为18px细圆角轨道、深绿填充，数字覆盖在轨道右侧，读屏进度保留。首页封面与信息框整体上移10.4px，仍分开显示，底栏未变。修改范围：新增 `frontend/components/learning-progress.js` 及其测试；修改 `frontend/components/top-bar.js`、`meaning-practice.js`、`connection-practice.js`、`frontend/lib/comprehensive-app.js`、`frontend/app.js`、`frontend/styles/app.css`；更新 page-shell、layout-contract、meaning-practice-render、app-controller、connection-learning 测试与三份功能说明、本交接。新增组件测试先确认缺组件时失败；更新旧文字断言后 `node --test frontend/tests/*.test.js` 475通过、0失败，日志 `.tmp/shared-progress-verified.txt`，`git diff --check` 无补丁错误。正式产品路径：学习首页→卡片／含义／接续／综合；当前N2范围分别1/4、0/4、0/4，综合2/8。四页面375/390/430px均无横向溢出；数字在条内，控制台无error/warn。未提交练习答案、未改正式后台数据；Safari真机未测。截图 `.tmp/shared-progress-390.png`。工作树 `D:\02日语\おめでどう`，分支main，基础与当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`；无暂存／冲突，原有未提交改动保留；未提交、未合并、未发布，页面保持学习首页供验收。

2026-11-03 最新视觉状态：按用户要求撤销详情例文拉伸，恢复自然纵向排版和内容定高，保持详情深绿释义、简览粉红及现有外框；第8张例文在390px宽、667和812px高时均约147px，确认不再填充剩余高度。首页教材进度条改深绿色，未选中等级圈透明底加淡边线，选中仍深绿底白字。仅修改 `frontend/styles/app.css`及卡片／学习外壳说明和本交接。`node --test frontend/tests/*.test.js` 473通过、0失败；375/390/430px首页无溢出，选中／未选中配色及详情自然高度已在正式浏览器确认，控制台无错误。Safari真机未测。工作区 `D:\02日语\おめでどう`、main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`；未提交、未合并、未发布，未修改后台数据。

2026-11-03 首页教材信息排版微调：修改 `frontend/components/learning-home.js` 的元信息语义类和 `frontend/styles/app.css`，统一标题／进度／信息左边线，标题与修改按钮垂直居中，完成数深色突出、轮次和计划弱化，计划靠右。分开的半透明封面／信息面板维持142px高度。375/390/430px正式页面对齐误差0px，无溢出和控制台错误；`node --test frontend/tests/*.test.js` 473通过、0失败。另已向用户说明详情原先为自然纵向排版、例文按内容定高；前轮“利用剩余高度”是后续新增的拉伸方案，本轮未再调整详情。Safari真机未测。main工作区基础及当前HEAD仍为 `5ac8019b3921fea37fba5a0b258946f003e71858`，未提交、未合并、未发布，未修改后台数据。

2026-11-03 独立卡片详情修正：按用户反馈恢复详情释义原深绿色（简览继续粉红），修正短例句详情底部过多白色留白，以局部弹性布局让例文面板利用剩余高度，保留原详情排版、外框及内部翻页。改动限于 `frontend/styles/app.css`、卡片功能说明和本交接。正式数据第8张卡375/390/430px下面板到外框底部约23px，无页面横向溢出，详情例文／注意翻页正常，简览颜色未变；`node --test frontend/tests/*.test.js` 473通过、0失败。Safari真机未测，未改后台数据。工作树 `D:\02日语\おめでどう`、main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`，未提交、未合并、未发布。

2026-11-03 独立知识卡片后续调整：点击或Enter／Space在简览与详情之间双向切换，切换不重播音频；简览移除中间分隔线，内容居中紧凑排列，语法读音区固定112px，标题中心线在不同长短内容之间一致，长含义独立滚动。中文释义使用主题深粉色（简览及独立详情），共用详情在综合／其他练习中的样式不变。改动 `frontend/app.js`、`frontend/styles/app.css`、`frontend/tests/app-controller.test.js`及卡片说明／本交接。375/390/430px正式页面外框切换前后一致，无横向溢出；粉红色和无分隔线计算样式已确认，双向点击正常，控制台无error/warn。`node --test frontend/tests/*.test.js` 473通过、0失败。Safari真机未测。工作树 `D:\02日语\おめでどう`，main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`；未提交、未合并、未发布，未修改后台数据。

2026-11-03 知识卡片“简览→详情”待验收：独立知识卡片页默认只显示语法、读音、播放键和含义；点击卡片或Enter／Space展开原详情，滑到下一张恢复简览。每次进入语法自动播放已发布标题音频，静音／音量设置仍有效，缺音频禁用，展开不重复播放、不自动播例句。外框及顶部进度、两侧卡片边缘完全保留。新增简览渲染及点击／滑动防误触，仅独立入口启用；综合、含义、接续中的详情不变。修改 `frontend/components/grammar-card.js`（新增简览函数）、`frontend/components/page-shell.js`、`frontend/app.js`、`frontend/styles/app.css`、`frontend/tests/page-shell.test.js`、`frontend/tests/app-controller.test.js`及卡片功能说明／本交接。完整 `node --test frontend/tests/*.test.js` 473通过、0失败；375/390/430px真实浏览器展开前后外框坐标及尺寸一致、无横向溢出，实际点击播放不展开、详情横滑至下一张简览自动播放均正常，控制台无error/warn。Safari真机未测，首次无用户手势的自动播放可能受浏览器策略限制，手动播放键可用。未改后台数据。工作区 `D:\02日语\おめでどう`，main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`；未提交、未合并、未发布。

2026-11-03 独立知识卡片页面待验收：`#/learning/cards` 顶部标题移除，改为数字在上、浏览进度条在下。主卡两侧露出装饰性卡片边缘与阴影提示横滑，多卡时显示、单卡时隐藏；装饰对读屏隐藏、无点击事件，正文仍唯一实例。修改 `frontend/components/top-bar.js`、`frontend/components/page-shell.js`、`frontend/styles/app.css`、`frontend/tests/page-shell.test.js`、`frontend/tests/layout-contract.test.js`及卡片功能说明／本交接。未修改共用知识卡正文、综合或练习业务。先增加2项回归断言并确认失败，最终 `node --test frontend/tests/*.test.js` 471通过、0失败；真实正式数据浏览序号1/8→2/8、条宽12.5%→25%，375/390/430px无横向溢出，两侧边缘可见，控制台无error/warn。Safari真机未测。工作树 `D:\02日语\おめでどう`，main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`，未提交、未合并、未发布。

2026-11-03 三个辅助入口已接当前教材和等级（取代此前旧N3范围）：卡片／含义／接续按同一公共范围筛选；无选圈为全教材含无等级语法，多选为并集。公共学习范围按教材记忆选择，刷新不丢；卡片位置分范围记忆。含义干扰项只取同教材。后台迁移0013为原练习会话增加教材／选中等级／范围指纹，旧会话保留，防止切范围复用旧题；服务端校验题目确属正式教材范围。原回答、错题与奖励接口逻辑不变，综合继续全教材计轮次。迁移前SQLite备份为 `data/admin/admin.before-auxiliary-scope-20261103.sqlite3`。修改涉及 `frontend/app.js`、公共范围及教材筛选／含义出题与控制器／练习客户端，后台 models、practice_service、api/practice、迁移0013及相关测试和合同。正式浏览器：未选等级时8卡／8含义／5接续，N2时均4，卡片刷新仍4；未提交答案，不增加辅助学习完成数。完整 `node --test frontend/tests/*.test.js` 469通过；`.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/aux-scope-full1 -p no:cacheprovider` 575通过及20子测试。多选及不同教材隔离由自动测试验证；当前正式数据只有N2及无等级内容。Safari真机未复测。工作树 `D:\02日语\おめでどう`，main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`，未提交、未合并、未发布。

2026-11-03 最新首页微调：`frontend/styles/app.css` 将小羊标签字号调为与“计划未设定”一致的 `.58rem`（浏览器均9.28px），四只羊均加默认1px深绿半透明轮廓，选中后2px深绿轮廓。375/390/430px正式页面无溢出、无控制台错误；`node --test frontend/tests/*.test.js` 466通过、0失败。未提交、未合并、未发布；Safari真机未测。详细记录见学习外壳说明。

2026-11-03 最新学习首页修正：教材封面和信息重新分成两个半透明面板，保持142px高度；移除综合轮次／缺题说明行；四只羊图片缩至70%，完整点击区保留。取消默认综合高亮，选择后标签及羊外轮廓一起高亮，返回首页保留当前页面会话的选择，刷新或账号切换复位。改动限于 `frontend/components/learning-home.js`、`frontend/styles/app.css`、`frontend/app.js`、`frontend/tests/app-shell.test.js`及两份交接。`node --test frontend/tests/*.test.js` 466通过、0失败；375/390/430px正式浏览器无溢出，底栏61.11px，综合点击／退出／选中描边／刷新清除已验证。Safari真机未测。工作区 `D:\02日语\おめでどう`、main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`；未提交、未合并、未发布，未修改后台数据。

2026-11-03 首页视觉更新待验收：用户蓝宝书原封面已保存 `frontend/assets/learning/lanbaoshu-cover.png`，封面与信息合为一个142px高、rgba(255,253,246,.68)半透明面板，不加模糊。四个深绿入口改为已有小羊素材，保留文字标签、禁用／焦点状态和全部原路由。改动文件为 `frontend/components/learning-home.js`、`frontend/styles/app.css`、封面资源、`frontend/tests/app-shell.test.js`、`frontend/tests/layout-contract.test.js`及本交接、学习外壳说明。完整前端465通过、0失败；正式API页面375/390/430px无溢出，底栏61.11px，综合小羊实际可进入已保存学习位置并退出。Safari真机未测。工作区仍为 `D:\02日语\おめでどう`、main，基础及当前HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`；未提交、未合并、未发布。未更改后台数据。

2026-11-03 综合学习现已实现并开放验收（取代下方历史“未实现”状态）：正式首页可点“综合”，顺序为含义题→答对或答错均展示知识卡→接续题，错项最短间隔60秒、优先穿插3个项目后重现。服务器独立保存用户／教材当前轮次和版本，支持刷新恢复、冲突重载、整本完成后下一轮；缺接续题的语法仍计入教材总量，等待补齐再入队。包括无N等级卡。新增迁移0012，数据库修改前备份 `data/admin/admin.before-comprehensive-20261103.sqlite3`。真实浏览器已走答对／答错两条路径、刷新恢复、接续后换语法、首页回写1/8；验收产生的1/8记录保留供用户继续。375/390/430px含义题无横向溢出，按钮至少52px；iPhone Safari真机未测。前端完整464通过；后台完整573通过及20子测试；末次并发／轮次快照小修另有专项回归。详细文件和行为见 `docs/frontend/features/comprehensive-learning.md`。工作区 `D:\02日语\おめでどう`、分支main、基础及当前HEAD均为 `5ac8019b3921fea37fba5a0b258946f003e71858`，未提交、未合并、未发布。每日30条拼图新规则及教材计划仍待后续接入。

2026-11-03 学习首页调整：教材封面与信息面板高度从 188px 缩至 142px。正式浏览器 375×667、390×844、430×932 CSS px 均无首页纵向溢出，底栏约 61.11px，控制台无 error/warn；完整前端 `node --test frontend/tests/*.test.js` 为 463 passed、0 failed。综合学习新口径记录在 `docs/frontend/features/app-learning-shell.md`：全教材所有等级及无等级语法、含义→知识卡→接续、错项延迟重现直到答对，只有综合推进轮次。正式蓝宝书 9 张已发布卡中 4 张缺已发布接续题；按用户决定综合暂不开放，后续补题后才能完成实现。当前只改首页视觉与交接，既有练习业务、拼图奖励逻辑和正式数据未动。工作区 `main` HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`，未提交、未合并、未发布。

2026-11-02 教材轮次与拼图口径待续：用户定义教材全部等级的语法通过“综合”完成才算一轮，卡片／含义／接续均不计轮次。综合未开放，首页已显示 0 / 8 与空进度条，明确状态；前端完整测试 463/463 通过，正式浏览器确认文案。用户将拼图门槛定为每日累计 30 条语法；同一语法跨功能是否去重及卡片翻阅是否计数尚待回复，**奖励服务暂未改动**，当前仍按含义／接续整轮完成发奖。未提交、未合并、未发布。

补充：12 张待复核候选卡的生成 JSON 也已补齐 `book_title`，原文件同样备份在 `output/admin/backups/book-title-json-20261102`。正式学习首页实测标题为“蓝宝书”，8 条唯一语法；原页级 `display` 保留。

验证：`node --test frontend/tests/*.test.js` 为 463 passed、0 failed；`.venv/Scripts/python.exe -m pytest tests -q` 为 569 passed、20 subtests passed、0 failed；12 份最终 JSON 均通过各自版本 Schema 校验。iPhone Safari 真机未复测。本轮未提交、未合并、未发布。

2026-11-02 教材名称字段：新增 `source.book_title`（保留页级 `display` 和资料任务 `document_title`），后台资料解析表单要求填写教材名称，任务记录经数据库迁移 `0011` 保存并写入最终卡片 JSON；学习首页按该字段聚合。当前正式 SQLite 已备份后将 25 张卡与 15 个任务统一设为“蓝宝书”，12 份 `output/admin/generated/jobs/*/final.json` 已更新，原文件备份位于 `output/admin/backups/book-title-json-20261102`。数据库原始备份在 `data/admin/admin.before-book-title-schema-20261102.sqlite3`，回填前备份另存同目录 `admin.before-book-title-20261102-*.sqlite3`。旧 Schema 1.0–1.2 对新增字段采用可选兼容；历史候选原始输出与版本审计记录保持原样。教材筛选练习与真实进度仍未接入。当前 `main` HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`，未提交、未合并、未发布。

2026-10-30 学习首页 UI 待验收：当前 `main` 工作区基线 `5ac8019`，未提交、未合并、未发布。三项学习入口改为并排的麻绳悬挂面板与可横向扩展轨道，保留既有功能路由、等级状态和底部导航。改动限于 `frontend/components/learning-home.js`、`frontend/styles/app.css`、对应测试及本交接和前端功能说明。正式浏览器会话显示“另一台设备登录”并跳转登录页，375/390/430px 和 iPhone Safari 真人验收仍待完成；不得把它记录为已通过。

同日下一轮学习首页 UI 需求：在等级选择与练题入口之间增加书籍区，含横向封面滑动、“更多”展开、书名与 Round/进度遮罩。当前仅使用按等级变化的 UI 示例书籍与占位封面，来源选择不会改变正式学习 API 或练习范围；页面明确写明“来源筛选尚未接入”。三个功能入口在下方并排，悬挂式入口已被此轮设计替换。后续需确定正式 `document_title`/来源 ID、上传书籍和进度合同。登录拦截仍影响真实浏览器验收。

本轮后续验收补充：用户提供登录方式后已从正式入口完成 375×667、390×844、430×932 CSS px 浏览器检查；N1–N5 对应示意书籍切换、来源 UI 选中状态、更多展开、三项学习入口与拼图奖励入口均可操作。知识卡片、含义练习和接续练习已加载正式后端内容；底部导航高 61.11px，浏览器无 error/warn。完整前端测试 463/463 通过。iPhone Safari 真机、非零安全区、正式来源筛选和真实进度数据仍是未完成项；上段登录阻塞是当时的基线状态，现已解除。

2026-10-30 书籍区二次视觉调整：按用户新参考图去掉书籍区整体底板，让封面独立排列；书名和示意进度统一显示在封面下方半透明横带，选择书籍时横带更新。375/390/430px 正式页面复查：无纵向溢出，书籍横滑仍可用，底栏高度一致，控制台无 error/warn；完整前端测试 464/464 通过。正式来源筛选与 iPhone Safari 真机仍待后续。

同日参考图位置修正：信息带上移到封面底端，三种手机宽度实测重叠约 26 CSS px；信息文字仍在独立半透明带中，首页无纵向溢出，底栏约 61px，控制台无 error/warn。

同日信息带进一步调整：移除毛玻璃模糊，仅保留透明度 0.68 的米白底色。正式浏览器计算样式为 `backdrop-filter: none`；前端测试 464/464 通过。未提交、未合并、未发布。

同日信息带对齐修正：半透明横带下边缘与书籍封面下边缘齐平，去掉圆角；375/390/430px 浏览器测得下边缘差 0px，首页无纵向溢出。

同日书籍与入口中心线调整：前三本封面和下方三个练题按钮的中心线在 375/390/430px 实测相差不超过 0.02px，与底部导航中心差约 1px。横向书籍轨道与“更多”保留。

更新日期：2026-09-29

2026-10-23 最终审查修复补充：个人中心分支从 `b7e8a82` 修复预览泄露、旧恢复令牌、设置并发写入、邮件根入口和首次错答跨设备保存；包含迁移0010。最终证据见 [修复报告](../.superpowers/sdd/2026-10-08-personal-center/final-fix-report.md)。未合并、未部署、未接触真实数据；下方仍保留 Task 12 和原项目历史记录。

2026-10-23 跨模块里程碑：`feat/personal-center`（基线 `main@6fe1c26`，实现至 `2369c08`，本文件所在提交为验证交接）已连接邮箱账号、唯一用户身份、学习/错题/学习日/拼图归属、个人资料与设置、清空/14天注销和本地用户管理。全套 Python556项及20子测试、前端401项通过；真实浏览器375/390/430px响应式证据及独立会话替换、设置恢复、真实练习奖励、清空保留和注销撤销已记录。尚未合并、未部署，仅开发邮件；真机软键盘/非零安全区/读屏及管理原生确认弹窗仍未验收。详细命令、提交锚点、浏览器证据路径、隐私与上线前事项见 [后台账号交接](backend/handoffs/account-management.md) 和 [前端个人中心交接](frontend/features/personal-center.md)。以下为原项目历史交接。

适用项目：`D:\02日语\おめでどう`

## 1. 项目背景

项目的目标是将现有的日语语法资料自动转换为统一的学习卡片，便于用户在手机或 Web App 中利用碎片时间学习。

app命名为おめでどう，“恭喜你又学会一点”的品牌气质。

项目约定“一张卡片对应一个语法点”。同一语法的相关形式放入 `variants`，不同含义放入同一张卡的 `usages`，不拆成多张卡片。

目前有三类资料：

1. 可复制文字的普通 PDF；
2. 扫描教材 PDF；
3. XMind 思维导图原文件。

## 2. 原始资料位置

### 2.1 普通 PDF

目录：`D:\02日语\综合3`

首批使用第三册第 10、11、12、14、15、16 课的语法 PDF。第 13 课目前没有独立语法 PDF，不在首批范围内。

### 2.2 扫描教材

文件：

`D:\02日语\复习资料\【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】.pdf`

该 PDF 共 328 页。页面上有斜向水印，部分接续式、日文字符和中文可能被 OCR 误识别。

### 2.3 XMind

- `D:\02日语\综合1知识点.xmind`
- `D:\02日语\综合2知识点.xmind`

## 3. 已确定的技术路线

```text
普通 PDF
  → MinerU 文本解析
  → 统一中间 JSON
  → Dify / DeepSeek 抽取
  → 最终卡片 JSON
  → JSON Schema 校验
  → 前端或待人工复核列表

扫描 PDF
  → MinerU 强制 OCR
  → 统一中间 JSON
  → Dify / DeepSeek 忠实清理
  → 最终卡片 JSON
  → JSON Schema 校验
  → 待人工复核优先

XMind
  → 直接读取 content.json 树结构
  → 统一中间 JSON
  → Dify / DeepSeek 抽取
  → 最终卡片 JSON
  → JSON Schema 校验
```

XMind 不经过 MinerU。直读 XMind 的树结构能准确保留“课程 → 语法点 → 说明/例句”的父子关系，比导出 PDF 后再进行视觉解析更稳定。

## 4. MinerU 本地环境

已在项目中完成 MinerU 本地安装和验证：

- Python：3.12.10；
- MinerU：4.0.8；
- 运行方式：Windows 11 本地 CPU，`basic` 档位；
- Python 环境：`D:\02日语\おめでどう\.venv`；
- 模型缓存：`data/mineru-home`；
- MinerU 输出：`output/mineru`。

当时 Hugging Face 大文件传输无法正常启动，后改用 ModelScope 成功下载模型。项目脚本默认使用 `modelscope`。

MinerU 使用本地 Python 运行，不依赖 Docker。

Docker Desktop 与本地 Dify 后续已由 Dify 工作流分支完成安装和启动。Dify 入口为 `http://localhost/`，运行数据保存在本机 Docker 环境中，不是 Dify 云端项目。DeepSeek 模型供应商已经接入并通过工作流实测。

## 5. MinerU 脚本和用法

主解析脚本：

`scripts/mineru/parse-file.ps1`

普通 PDF：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/parse-file.ps1 `
  -SourcePath "D:\资料\语法.pdf" `
  -SourceType ordinary_pdf
```

扫描 PDF：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mineru/parse-file.ps1 `
  -SourcePath "D:\资料\扫描教材.pdf" `
  -SourceType scanned_pdf `
  -Pages "24-28"
```

扫描 PDF 会自动使用 OCR。`-Pages` 用的是 PDF 页序号，不是书本印刷页码。

## 6. 统一中间 JSON

中间 JSON 是给 Dify/语言模型使用的输入，不直接给前端展示。

已实现：

- `src/omedetou_cards/envelope.py`：统一中间包结构；
- `src/omedetou_cards/mineru_markdown.py`：MinerU Markdown 清理和分块；
- `src/omedetou_cards/xmind.py`：XMind 树结构直读；
- `src/omedetou_cards/cli.py`：本地命令行入口；
- `scripts/cards/cards.ps1`：面向 Windows 的 PowerShell 入口。

中间层会：

- 保留标题、正文顺序和 XMind 节点路径；
- 删除 PDF 中嵌入的 Base64 图片数据；
- 忽略明确的 Markdown 表格和 XMind 变形表分支；
- 对表格附近无法安全判断的文字生成复核警告；
- 不自行编造语法知识。

命令示例：

```powershell
.\scripts\cards\cards.ps1 prepare-mineru ".\output\example.md" `
  --title "第三册12课重点语法" `
  --type ordinary_pdf `
  --method mineru_text

.\scripts\cards\cards.ps1 prepare-xmind "D:\02日语\综合1知识点.xmind"
```

## 7. 最终卡片 JSON 1.0

正式数据合同：

`schemas/grammar-card-v1.schema.json`

完整设计说明：

`docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md`

每个资料文件对应一个 JSON 文档，通过 `cards` 数组包含多张卡片。核心结构如下：

```json
{
  "schema_version": "1.0",
  "generated_at": "2026-09-29T12:00:00+08:00",
  "document": {
    "title": "第三册12课重点语法",
    "type": "ordinary_pdf"
  },
  "cards": [
    {
      "id": "card_a82f06c01931",
      "content": {
        "grammar": "～ひとつ～ない",
        "variants": [],
        "usages": [
          {
            "meaning": "表示全面否定。",
            "connection": "接在名词或疑问词后",
            "collocations": [],
            "example": {
              "ja": "彼は高校を出ているが、手紙ひとつ満足に書けない。",
              "zh": "他高中毕业，但连一封信都写不好。"
            },
            "notes": null
          }
        ]
      },
      "source": {
        "display": "第三册12课重点语法",
        "document_title": "第三册12课重点语法",
        "document_type": "ordinary_pdf",
        "level": null,
        "volume": "第三册",
        "lesson": "第12课",
        "page": null
      },
      "review": {
        "status": "ready",
        "issues": [],
        "extraction_method": "mineru_text"
      }
    }
  ]
}
```

### 7.1 固定规则

- 固定顶层字段：`schema_version`、`generated_at`、`document`、`cards`；
- 每张卡固定包含：`id`、`content`、`source`、`review`；
- 文本缺失使用 `null`；
- 列表缺失使用 `[]`；
- `usages` 至少包含一项；
- 每个用法固定包含 `meaning`、`connection`、`collocations`、`example.ja`、`example.zh`、`notes`；
- 一个用法默认只取第一组完整例句和翻译；
- 扫描教材的 `level` 必须是 `N1`–`N5`；
- 扫描教材的 `page` 必须是书本实际印刷页码，不是 PDF 页序号；
- `needs_review` 必须附带至少一条 `issues`。

### 7.2 忽略规则

以下内容不进入最终卡片：

- 动词、形容词等变形表；
- 只用于汇总的目录表格；
- 页眉、页脚、水印、广告；
- 语法前的数字序号；
- 每个用法第二条及之后的例句；
- 真题年份和题目出处；
- 练习题、选择题和答案；
- Base64 图片数据。

## 8. 稳定 ID 和来源

`src/omedetou_cards/ids.py` 用资料来源、语法名称和变体集合生成稳定 ID。变体数组的顺序或重复项不会改变 ID，不同来源会得到不同 ID。

`src/omedetou_cards/source.py` 统一生成来源字段：

- 普通 PDF：例如“第三册12课重点语法”；
- XMind：例如“综合1 第三课”；
- 扫描教材：例如“N1语法第6页”。

## 9. Dify/模型提取指令与工作流

版本化提示词：

`prompts/grammar-card-extraction-v1.md`

其中明确要求：

- 只输出 JSON；
- 不得编造原资料中没有的知识；
- 同一语法的变体和多个用法不得错误拆卡；
- 忽略变形表、页眉页脚、练习和 Base64 图片；
- 无法确认的 OCR 内容标记为 `needs_review`。

Dify 工作流分支已经完成：

- 本地 Dify 与 Docker Desktop 可正常使用；
- DeepSeek 模型供应商已接入；
- 工作流已从单一普通 PDF 路径扩展为三资料分流；
- 普通 PDF 走默认分支；
- XMind 走 `"type": "xmind"` 分支；
- 扫描教材走 `"type": "scanned_pdf"` 分支；
- 三个模型节点的结果由变量聚合节点统一输出候选 JSON；
- 正式 ID、来源补齐和 Schema 校验仍由本地 Python 层负责，避免让模型生成不稳定 ID。

当前 Dify DSL：

`dify/grammar-card-extraction-v1.yml`

当前最新本地 Dify 应用：

- 名称：`日语语法提取-三资料分流`；
- 应用 ID：`d0a83eec-59fb-4617-aa02-14c90bae6b65`；
- 页面：`http://localhost/app/d0a83eec-59fb-4617-aa02-14c90bae6b65/workflow`。

较早的同名应用 `0b083db1-2e5a-43c7-9f30-2ea4802179ff` 是第三分支首次导入版本，已被上述新版替代。它尚未删除，后续整理 Dify 工作室时应先确认没有需要保留的运行记录，再决定是否删除。

### 9.1 三条分支的职责

普通 PDF 分支负责忠实抽取结构清晰的教材文本，并清理标题、翻译和例句开头的序号及整字段外层括号。

XMind 分支不依赖固定层级名称，而是把同一主题下混写的含义、接续、固定搭配、例句、重点、限制和注意重新分类。一个语法的不同用法放入同一张卡的 `usages`。

扫描教材分支以 Markdown 标题和“接続／説明／例文／注意”等标签识别语法点，不相信 OCR 产生的错误 `path` 嵌套。它会：

- 忽略开头没有标题的续页残片；
- 每个用法只保留第一组例句和对应翻译；
- 不把“注意”段里的补充例句塞入 `notes`；
- 删除 `△`、真题年份、孤立页码、语法标题数字序号等版式噪声；
- 只修复能够确定的版式 OCR，例如接续式中的 `十` 改为 `＋`；
- 无法确定的语言内容保留可辨认原文，并标记 `needs_review`，不凭常识猜写。

## 10. 人工复核和后台需求

数据结构已为人工复核预留字段：

```text
review.status = ready
  → 可以进入正式学习卡片

review.status = needs_review
  → 进入后台“待确认”列表
  → 展示 review.issues
  → 人工修改语法、接续、含义、例句、来源等字段
  → 确认后改为 ready
```

前端原型建议至少包含：

1. 卡片学习页；
2. 卡片列表页；
3. 待人工确认列表；
4. 卡片编辑页；
5. 按册别、课次、N 等级、来源和复核状态筛选。

## 11. 建议的前后端接口

当前可以先用本地最终 JSON 作为 Mock Data 开发前端，不需要等待所有 Dify 工作流稳定。

后端接口可先预留：

```text
GET    /api/cards
GET    /api/cards/{id}
PUT    /api/cards/{id}
GET    /api/reviews?status=needs_review
POST   /api/cards/{id}/approve
```

这些地址目前只是约定草案，尚未实现真实后端。前端不应直接消费 MinerU/XMind 中间 JSON，而应只消费最终卡片 JSON 1.0。

## 12. 已产生的样例和结果

### 12.1 中间 JSON

位置：`output/cards/intermediate/`

- `普通PDF真实解析示例.json`；
- `XMind真实解析示例.json`，来自综合1，521 个保留节点，14 条警告；
- `XMind综合2真实解析示例.json`，60 个保留节点，0 条警告；
- `扫描PDF局部解析示例.json`，15 个 Markdown 分块。

### 12.2 最终卡片格式示例

- `tests/cards/fixtures/valid-multi-usage.json`；
- `output/cards/final/`中存在其他工作分支最近生成的候选或最终 JSON。

`output/`已被 Git 忽略。新建 Git worktree 时这些文件不会被复制到新工作树，但可以通过上述主项目绝对路径读取。

### 12.3 重要提醒

`output/cards/final/扫描PDF局部解析示例-Dify候选.json` 是 Dify 工作流分支生成的候选结果，目前 `level` 和 `page` 仍为 `null`，不符合扫描教材最终 Schema 要求。在补齐 `N1` 和书本印刷页码前，它不能当作正式数据。

最新一次实跑得到 12 张候选卡，覆盖书本第 4–8 页中有明确标题的语法点。验收统计为：无标题残片 0、真题标签 0、语法标题前置序号 0、`△` 标记 0。12 张卡均暂时标记为 `needs_review`，原因是扫描文本仍存在日文字符、接续公式、引号或水印造成的 OCR 疑点。

## 13. 扫描教材局部解析范围

### 13.1 页码对应

当时没有解析整本 328 页教材，只用 MinerU OCR 解析了连续 5 页：

| PDF 页序号 | 书本实际印刷页码 | 等级 |
| ---: | ---: | --- |
| 24 | 4 | N1 |
| 25 | 5 | N1 |
| 26 | 6 | N1 |
| 27 | 7 | N1 |
| 28 | 8 | N1 |

人工核对图片位于：

`output/mineru/manual-review/扫描教材_PDF24-28_书本4-8页/`

### 13.2 逐页内容

#### PDF 第 24 页 / 书本第 4 页

- 第 3 条语法的后续说明；
- `(2) ～いかんにかかっている / ～いかんだ`；
- `4. ～いかんにかかわらず / ～いかんによらず / ～いかんをとわず`；
- `5. いざ～となると / いざ～となれば / いざ～となったら` 的开头。

#### PDF 第 25 页 / 书本第 5 页

- 第 5 条的后续内容；
- `(2) いざ～となると / いざ～となれば`；
- `6. 今ひとつ～ない`；
- `7. 言わずもがな` 的第一个用法开头。

#### PDF 第 26 页 / 书本第 6 页

- `7. 言わずもがな` 的后续内容和第二个用法；
- `8. ～(よ)うが / ～(よ)うと`；
- `9. ～(よ)うが～(よ)うが / ～(よ)うと～(よ)うと` 的开头。

#### PDF 第 27 页 / 书本第 7 页

- 第 9 条的后续内容；
- `10. ～(よ)うが～まいが / ～(よ)うと～まいと`；
- `11. ～(よ)うとも / ～くとも`。

#### PDF 第 28 页 / 书本第 8 页

- 第 11 条的后续内容；
- `12. ～(よ)うにも～ない`；
- `13. ～甲斐があって / 甲斐がある / 甲斐もなく / 甲斐がない`；
- `14. ～か否か`。

### 13.3 该抽样的现有产物

- MinerU OCR Markdown：`output/mineru/scanned_pdf/【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】-527c5fcf/【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】.md`；
- 中间 JSON：`output/cards/intermediate/扫描PDF局部解析示例.json`；
- Dify 候选结果：`output/cards/final/扫描PDF局部解析示例-Dify候选.json`；
- 人工核对图：`output/mineru/manual-review/扫描教材_PDF24-28_书本4-8页/`。

### 13.4 建议的人工核对顺序

1. 先对照书本图片确认语法标题和变体；
2. 重点检查“接续”，因为公式式排版最容易被 OCR 误识别；
3. 检查日文例句中的助词、括号和否定形；
4. 检查中文翻译中的异体字、相近汉字和水印遮挡处；
5. 为每张卡填入 `level: "N1"` 和对应的书本印刷页码 4–8；
6. 确认后再把 `review.status` 从 `needs_review` 改为 `ready`。

## 14. 测试和验证

已完成的自动化验证：

- 当前 Dify 工作流分支验证命令 `python -m pytest tests/cards tests/workflow -q` 的结果为 54 项通过，另有 3 项子测试通过；
- Dify DSL 测试覆盖普通 PDF、XMind、扫描 PDF 三条路由及其提示词约束；
- 导出测试覆盖模型返回 Markdown 代码块、`<think>` 推理前缀、字段清洗和不满足最终 Schema 时的候选预览输出；
- 9 份原有 MinerU PowerShell 测试通过；
- Schema 会拒绝 `N0`、`N6`、扫描教材空页码、错误数组类型和无问题说明的 `needs_review`；
- 时间字段必须是带时区的 ISO 8601 时间；
- 测试只使用合成样本，原始 PDF 和 XMind 没有进入 Git；
- 未发现密钥或 API Token 被提交。

验证报告：

- `docs/mineru-validation.md`；
- `docs/grammar-card-json-validation.md`。

## 15. Git 状态和重要提交

核心成果已合并到 `main`。主要提交包括：

- `68ac817` - JSON Schema 和校验器；
- `d55ec4b` - 稳定 ID 和来源规则；
- `970bed3` - MinerU Markdown 中间数据适配器；
- `f982506` - XMind 直读适配器；
- `638bc34` - Dify/模型提取指令；
- `1d62d24` - 本地 CLI 和 PowerShell 入口；
- `5427e03` - 里程碑验证。

## 16. 新分支建议的阅读顺序

1. 本文档；
2. `docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md`；
3. `schemas/grammar-card-v1.schema.json`；
4. `prompts/grammar-card-extraction-v1.md`；
5. `tests/cards/fixtures/valid-multi-usage.json`；
6. `docs/mineru-validation.md`；
7. `docs/grammar-card-json-validation.md`；
8. 根据分支任务再阅读 Dify 或前端相关文档。

## 17. 新分支不应做的事

- 不要让前端直接适配 MinerU Markdown 或 XMind 中间 JSON；
- 不要把 PDF 页序号写入最终卡片的 `source.page`；
- 不要让模型自行补写资料中没有的含义、例句、接续或固定搭配；
- 不要把变形表或目录表格生成学习卡片；
- 不要把原始 PDF、XMind、模型缓存、生成结果或密钥提交到公开 Git 仓库；
- 不要把扫描教材候选 JSON 在未补齐 `N1`–`N5` 和印刷页码前标记为正式数据。

## 18. 后续工作建议

1. 对普通 PDF、XMind、扫描 PDF 三条 Dify 路径各建立一份固定回归样本；扫描路径已经实跑，另外两条应在合并前再进行同版本回归；
2. 先用扫描教材书本第 4–8 页完成人工校对，为每张卡填写 `level: "N1"` 和真实印刷页码；
3. 人工确认 12 张扫描候选卡的标题、接续和例句后，再转成符合 Schema 的正式 JSON；
4. 合并 Dify 工作流分支中的 DSL、导出脚本和测试，避免新分支只读取 `main` 时看不到这些进展；
5. 使用最终 JSON 1.0 作为 Mock Data 完成前端原型；
6. 设计并实现卡片存储、分页、搜索、编辑和人工审核接口；
7. 在批量处理整本扫描教材前，统计每页 OCR 错误率、模型复核率、平均 Token 消耗和人工修订时间。

## 19. Dify 工作流分支进度（2026-09-29）

### 19.1 本分支做了什么

本分支位于：

`D:\02日语\おめでどう\.worktrees\dify-local`

主要修改：

- `dify/grammar-card-extraction-v1.yml`：从第一阶段单一路径逐步扩展为普通 PDF、XMind、扫描教材三资料分流；
- `scripts/workflow/export-dify-results.py`：负责从 Dify 导出结果中提取 JSON、清理公共字段，并新增 `--candidate-preview` 模式；
- `tests/workflow/test_dify_dsl.py`：验证三分支路由、节点数量和各类资料的模型约束；
- `tests/workflow/test_export_cleanup.py`：验证字段清洗和候选预览导出。

`--candidate-preview` 的作用是：当模型候选结构有效、但来源资料缺少最终 Schema 强制字段时，仍可保存一份供人工检查的 JSON。它不会绕过正式 Schema，也不会把候选结果伪装成正式数据。

### 19.2 已完成的实测

1. 普通 PDF：已验证第三册资料可以进入工作流并输出候选 JSON；
2. XMind：已使用 `XMind综合2真实解析示例.json` 验证混合笔记分类分支；
3. 扫描 PDF：已使用 `扫描PDF局部解析示例.json` 验证扫描教材分支，最新输出为 12 张候选卡；
4. 已验证工作流会删除整字段外层括号、标题和例句前置序号、`△`、真题年份和孤立噪声；
5. 已验证扫描教材中的第二条例句以及“注意”段补充例句不会进入 `notes`；
6. 最新自动测试结果为 54 项通过、3 项子测试通过，`git diff --check` 通过。

### 19.3 当前未完成和风险

- 本分支文件当前仍是未提交修改，尚未合并到 `main`。其他分支若只读取主工作树，可能看不到最新 DSL、导出器和测试；
- Dify 工作室中保留了多个迭代应用，最新版应用 ID 见第 9 节。旧应用不应在未确认运行记录前直接删除；
- 扫描样本本身知道整体范围是 N1、书本第 4–8 页，但当前中间 JSON 没有把每个 Markdown 分块与具体印刷页绑定，因此不能可靠地自动给每张卡写入页码；
- 最新模型运行比第一次更保守，12 张卡全部进入 `needs_review`。这能避免误放行，但人工审核量偏高；后续可以把“纯版式归一”与“真正语言疑点”区分开，减少不必要的复核；
- 模型输出具有非确定性。一次运行曾得到 11 张卡，最新运行得到 12 张卡；差异来自是否把 `～(よ)うが／～(よ)うと` 识别为独立语法点。根据书本第 6 页的标题清单，它应当独立成卡，因此 12 张更符合原资料；
- 当前 `source.display` 在扫描分支中可能只显示书名，而最终设计期望类似 `N1语法第6页`。必须在页码映射进入中间 JSON 后由本地来源层统一生成，不能交给模型猜测；
- Dify DSL 当前引用本机已配置的 DeepSeek 模型。换电脑或重新部署 Dify 时，需要重新安装相应模型供应商插件并配置 API，DSL 本身不会携带密钥。

### 19.4 建议改进

1. 在 MinerU 生成中间 JSON 时，为每个 `markdown_section` 增加 `pdf_page_index`、`printed_page` 和 `level`，从源头解决扫描卡片页码缺失；
2. 将扫描清洗拆成“确定性本地清洗”和“模型语义分类”两层：序号、`△`、真题标签、整字段外层括号等优先由 Python 规则处理，减少模型随机性和 Token 消耗；
3. 为三类资料建立黄金样本和期望卡片数，工作流每次调整后同时做结构测试与真实样本回归；
4. 给 Dify 应用名称增加版本号或日期，避免多个同名应用难以区分；
5. 在正式批处理前记录模型名称、温度、提示词版本和运行时间，使相同输入的差异可追踪；
6. 后续交接更新时，优先更新本文第 9、14、18、19 节，并写明修改所在分支、是否已提交、是否已合并。

## 20. 移动端语法卡前端分支进度（2026-09-29）

### 20.1 分支位置与当前职责

前端工作分支：

`D:\02日语\おめでどう\.worktrees\mobile-grammar-card`

Git 分支：`feat/mobile-grammar-card`

本分支负责 JSON 1.0 最终卡片数据的移动端学习页，不负责 MinerU、XMind、Dify 抽取、后台审核或真实 API。前端组件只接收标准化后的卡片对象，不直接解析 PDF、XMind 中间 JSON，也不修正文法内容。

前端设计规范：

`docs/superpowers/specs/2026-09-29-mobile-grammar-card-ui-design.md`

### 20.2 已完成的界面和交互

已完成一版以 iPhone 尺寸为主要验收目标的语法卡学习页，当前包括：

- 固定为一屏的移动端页面，内容过长时只在卡片内部纵向滚动；
- 顶部退出按钮、居中“文法カード”标题、卡片进度和分类入口；
- 左右滑动或桌面方向键切换卡片，并在切换后复位卡片阅读位置；
- 同一语法的多个 `usages` 保留在一张卡中；
- 变体、含义、接续、常用形、例句和注意内容按 JSON 1.0 字段展示；
- 例文与 `notes` 合并为同一个深绿色面板，默认显示例文，可在面板内左右切换到“注意”；
- 可选字段为空时隐藏对应区域，不显示空标题或占位卡片；
- `source` 和 `review` 不进入学习卡正文。`source` 预留给后续筛选功能，`review` 应进入独立后台审核流程；
- 使用本地 HarmonyOS Sans 字体和集中式语义颜色令牌；
- 已按多轮页面批注调整标题换行、字段对齐、编号样式、装饰元素、来源标签和页面密度；
- 已建立独立配色实验页 `frontend/theme-lab.html`，但用户当前决定暂缓正式配色调整，因此实验页没有改变正式主题。

与上述工作对应的最近提交包括：

- `3ab59cb` - 配色实验页和字段对齐调整；
- `2f11b56` - 语法卡标注和视觉细节整理；
- `ea1d05b` - 卡片密度与前后端字段边界；
- `048e19d` - 将注意内容并入例文轮播；
- `6da918e` - 例文/注意轮播设计规范；
- `ebb764b`、`5f892c8`、`0f63f5d` - 窄屏、固定屏幕和卡片滚动布局迭代。

### 20.3 当前真实数据试接入

前端最初使用手写的 5 张模拟卡。根据最新要求，现已改为从以下真实最终 JSON 中确定性选取测试数据：

1. `output/cards/final/XMind综合2真实解析示例-最终.json` 的前 3 张：
   - `～ようになる`；
   - `～つもり`；
   - `～しか～ない`。
2. `output/cards/final/第三册首批语法-最终合集.json` 的前 3 张：
   - `（体言）について言えば`；
   - `名词/用言连体形）以外に～（动词否定性）ない（惯用型`；
   - `～とかいう`。

由于 `output/` 被 Git 忽略，且新 worktree 不会自动拥有该目录，浏览器端不能把本机绝对路径当作正式数据接口。当前采用构建时提取方式：

- 生成脚本：`frontend/scripts/build-real-data-sample.mjs`；
- 生成模块：`frontend/data/grammar-cards.js`；
- 数据标准化层：`frontend/lib/card-model.js`；
- 回归测试：`frontend/tests/real-data-deck.test.js`。

生成命令：

```powershell
cd D:\02日语\おめでどう\.worktrees\mobile-grammar-card\frontend
node scripts/build-real-data-sample.mjs "D:\02日语\おめでどう\output\cards\final"
```

生成脚本只读取源 JSON，不修改 `output/cards/final`。生成文件中的卡片正文不应再由前端手写维护。源 JSON 更新后，需要重新执行生成命令。

### 20.4 验证状态

前端最新完整测试命令：

```powershell
cd D:\02日语\おめでどう\.worktrees\mobile-grammar-card\frontend
node --test tests/*.test.js
```

最近一次验证结果：38 项通过，0 项失败；`git diff --check` 通过。测试覆盖：

- JSON 1.0 标准化；
- 可选字段隐藏和多个用法；
- 标题、斜线和窄屏换行；
- 固定页面与卡片内部滚动；
- 左右切卡与阅读位置复位；
- 例文/注意面板切换；
- 来源与复核字段不进入学习正文；
- 语义颜色对比度；
- 配色实验页；
- 两份真实最终 JSON 各 3 张卡的固定选取及来源元数据保留。

已在本地 `http://127.0.0.1:4173/frontend/` 人工检查 XMind 卡和第三册卡能够渲染。该地址依赖本地临时静态服务器，不是部署地址。

### 20.5 尚未提交和未合并的内容

截至本次交接更新，分支 HEAD 为 `3ab59cb`。以下真实数据接入修改仍在 `feat/mobile-grammar-card` 工作区中，尚未提交，也未合并到 `main`：

- `docs/superpowers/specs/2026-09-29-mobile-grammar-card-ui-design.md`；
- `frontend/data/grammar-cards.js`；
- `frontend/package.json`；
- `frontend/scripts/build-real-data-sample.mjs`；
- `frontend/tests/real-data-deck.test.js`。

本交接文档位于主项目目录，不在上述前端 worktree 内。后续合并前应同时确认主项目中的交接文档修改和前端 worktree 中的代码修改，避免只合并其中一侧。

### 20.6 发现的矛盾与风险

1. **模拟数据描述已经过时。** 本文第 11 节仍使用“Mock Data”措辞，前端设计规范的早期版本也曾要求模拟状态；当前前端实际使用真实最终 JSON 的 6 张抽样卡。后续文档应统一称为“真实数据测试样本”或“本地 fixture”，避免误以为内容是前端编造的。
2. **最终数据仍可能包含上游解析问题。** 第三册抽样中的 `名词/用言连体形）以外に～（动词否定性）ない（惯用型` 标题括号疑似不完整，而且标题非常长。前端当前忠实展示原值，没有擅自修正。该问题应在抽取、人工审核或后台编辑层解决，而不是在 UI 中写特例。
3. **`output/` 与 worktree 隔离。** 真实结果被 Git 忽略，其他 worktree 不会自然获得这些文件。只拉取分支代码的人可以看到生成后的 6 张测试卡，但若要重新生成，仍需访问主项目的 `output/cards/final`。
4. **构建时快照不是实时数据接口。** 当前生成模块适合前端原型与回归测试，但源 JSON 改动不会自动同步。正式后端完成后，应将 `frontend/data/grammar-cards.js` 替换为 API 数据加载层，同时保留 `card-model.js` 作为边界校验/标准化层。
5. **学习页隐藏复核信息是产品选择。** `review.status` 和 `review.issues` 当前不会在学习卡显示，这与第 10 节的后台审核需求不冲突，但后续必须实现独立审核界面，不能因为学习页隐藏就丢弃这些字段。
6. **“尽量一张卡展示”与真实长内容存在天然张力。** 当前策略是一张语法保持一个固定外框，内容超出时在卡片内部滚动；不应为了强行一屏放完而无限缩小字号或截断内容。
7. **配色实验暂缓但代码仍保留。** `theme-lab.html` 是独立工具页，不影响正式主题。若后续认为不应随产品代码交付，可将其移到开发工具目录，而不是直接混入生产入口。

### 20.7 建议的下一步

1. 先提交当前真实数据接入修改，并在提交前再次运行 38 项前端测试；
2. 由数据/审核分支确认并修正第三册抽样中括号不完整的长标题，前端随后重新生成样本；
3. 为生成脚本增加项目内可发现的默认源目录或配置项，减少每次手写绝对路径；同时保持 CI 可以传入独立 fixture 路径；
4. 后端 API 开始实现时，返回结构直接遵循 JSON 1.0，不要为当前前端另造第二套字段；
5. 增加卡片列表、筛选和审核页面前，先明确 `source`、`review` 的接口分页和筛选契约；
6. 每个分支继续在本文新增或更新自己的专项章节，并固定写明：工作树、Git 分支、HEAD、未提交文件、验证命令、测试结果、是否已合并。

## 21. 本地管理后台设计进度（2026-09-29）

### 21.1 当前状态

项目所有者已确认先建设单人使用的本地管理后台，当前不加入用户账户、多管理员权限和公开网络访问。后台需要统一管理普通 PDF、扫描 PDF、XMind 三类资料的候选卡片，并承担人工校对、字段编辑、问题分类、确认发布、文件上传和 JSON 导入导出。

正式设计文档：

`docs/superpowers/specs/2026-09-29-local-admin-backend-design.md`

本节和设计文档目前位于主工作树：

`D:\02日语\おめでどう`

截至本次更新，后台产品代码尚未开始实现。实施计划已经编写完成，下一步按计划创建隔离工作树并开发、验证。

实施计划：

`docs/superpowers/plans/2026-09-29-local-admin-backend.md`

### 21.2 已确认的核心决策

- 采用本地浏览器管理页面、后台 API 和 SQLite；
- SQLite 是后台工作数据源，JSON 保留为导入、导出、备份、测试和离线交换格式；
- 学习端未来只通过 API 读取已发布版本，后台保存草稿不会直接改变学习端；
- 三类资料共用 Grammar Card JSON 1.0，不为后台或前端另造第二套正式卡片字段；
- 原始上传文件、原始候选、当前草稿和已发布版本相互区分；
- 已发布卡片再次修改后进入“已修改待确认”，原发布版本继续可用，直到再次确认；
- 删除采用可恢复的归档方式，普通界面不做永久删除；
- 稳定 ID 相同的新候选不静默覆盖，必须进行差异比较；
- 修改、审核、归档、恢复和版本回退均保留历史；
- 服务默认只监听 `127.0.0.1`，第一版不开放到局域网或公网；
- 数据、文件存储和解析调用使用可替换边界，为以后迁移 PostgreSQL、对象存储和云端解析服务预留空间。

### 21.3 审核分类与学习端发布

后台工作状态包括：

- 待首次审核；
- 存在问题；
- 已修改待确认；
- 已发布；
- 已归档；
- 处理失败。

页面必须使用文字、颜色和图标同时标识状态，并支持按状态、问题类型和三种资料来源筛选。问题至少分类为语法标题、接续、日文例句、中文翻译、等级、教材印刷页码、Schema 字段和其他问题。

只有“已发布”版本进入学习端 API。导出 JSON 时，已发布状态映射为 `review.status = "ready"`；未确认但允许导出的候选映射为 `needs_review` 并保留问题说明。存在未解决阻断问题的卡片不能发布。

### 21.4 上传与扫描 PDF 页码规则

上传时由操作者明确选择普通 PDF、扫描 PDF 或 XMind，上传后默认运行完整解析、模型生成和校验流程。第一版不做自动资料类型识别。

扫描 PDF 不要求操作者填写 N 等级或教材实际印刷页码，因为一次上传可能跨越多个等级。操作者只填写 WPS 或 PDF 阅读器显示的一基 PDF 起止页码。系统通过 OCR 和模型逐页识别 N 等级及教材印刷页码。

后台同时保存：

- PDF 文件页码，用于截取、失败重试和溯源；
- 教材印刷页码，确认后写入正式卡片的 `source.page`。

等级或教材印刷页码无法可靠识别时，系统仍保存候选卡，但自动进入“存在问题”分类，并阻止发布，直到人工确认。

### 21.5 后续实施顺序

1. 数据库、卡片导入、审核状态和版本模型；
2. 卡片查询、筛选、编辑、问题处理与发布 API；
3. 本地管理页面和学习端只读 API；
4. 上传任务、三类解析适配与失败重试；
5. JSON 导出、备份、启动脚本和三类真实样本验收。

每完成一个阶段，继续更新本节，写明工作树、分支、HEAD、未提交文件、验证命令、测试结果、合并状态、未完成项和风险。

### 21.6 实施计划状态

实施计划将后台拆分为七个可独立验证的任务：应用与数据库基础、导入与版本、审核及学习端 API、管理界面、上传和任务、三资料解析流水线、导出备份与最终验收。计划明确采用测试先行，并要求每个里程碑独立提交和更新本文。

计划已特别覆盖以下高风险边界：扫描候选缺少等级或印刷页码时仍可进入问题区但不能发布；已发布卡片编辑后继续向学习端提供旧发布版本；重复稳定 ID 不静默覆盖；危险文件名和非法页码在启动解析前被拒绝；失败任务保存阶段并可从安全边界重试。

实施阶段将使用独立后台工作树，避免影响当前主工作树中的交接文档修改，以及 Dify、移动端工作树尚未提交的内容。

### 21.7 第一阶段：应用与数据库基础（已完成）

后台开发工作树：

`D:\02日语\おめでどう\.worktrees\local-admin-backend`

Git 分支：`feat/local-admin-backend`

阶段提交：`9eeac78 feat: add admin service database foundation`

已完成：

- FastAPI 应用工厂和 `/api/health` 健康检查；
- 本地配置边界，默认数据库、上传、生成结果和备份均位于 Git 忽略目录；
- SQLAlchemy 2 数据模型；
- SQLite 引擎和 Session 工厂；
- Alembic 初始迁移；
- 卡片、卡片版本、审核问题、导入冲突、来源文件和处理任务表；
- 后台工作状态和任务状态枚举；
- FastAPI、SQLAlchemy、Alembic、HTTPX、Uvicorn 等依赖声明。

验证命令：

```powershell
python -m pytest -q
```

验证结果：24 项通过，另有 3 项子测试通过。当前阶段已提交到后台分支，尚未合并到 `main`。主交接文档的本节仍处于主工作树未提交修改中，避免与其他工作流的交接更新错误混合提交。

### 21.8 第二阶段：导入、问题分类与版本（已完成）

阶段提交：`08bc0d2 feat: import and version grammar cards`

已完成严格 JSON 1.0 导入、宽松候选导入、扫描资料缺少等级/印刷页码的阻断问题分类、模型警告保留、原始候选不可变快照、草稿版本、乐观并发版本号、发布阻断、发布版本、版本恢复基础、稳定 ID 重复冲突记录，以及 multipart JSON 导入接口。

重复稳定 ID 不会覆盖现有草稿或发布数据；缺少扫描教材强制字段的候选可以进入后台，但保持 `has_issues` 且不能发布。完整回归结果为 29 项通过，另有 3 项子测试通过。当前阶段已提交到后台分支，尚未合并到 `main`。

### 21.9 第三阶段：审核、发布与学习端 API（已完成）

阶段提交：`64efd1d feat: add card review and publishing API`

已完成后台统计、卡片列表、来源类型筛选、状态筛选、语法搜索、卡片详情、草稿保存、乐观并发冲突、确认发布、归档、恢复、版本历史和学习端只读接口。学习端只返回已发布版本；已发布卡片再次编辑时继续提供旧发布版本，直到再次确认。归档卡片从学习端结果中排除。

完整回归结果为 31 项通过，另有 3 项子测试通过。当前阶段已提交到后台分支，尚未合并到 `main`。

### 21.10 第四阶段：本地管理界面（已完成）

阶段提交：`45ff55a feat: add local grammar card admin interface`

已完成响应式中文后台外壳、侧边导航、数据总览、六种状态的文字/图标/颜色标识、卡片列表、来源展示、结构化卡片编辑页、保存草稿和确认发布操作。页面由 FastAPI 直接提供，不需要额外前端构建工具。

验证结果：Python 完整回归 31 项通过、3 个子测试通过；Node 管理界面行为测试 2 项通过。当前阶段已提交到后台分支，尚未合并到 `main`。上传资料和处理任务页面将在下一阶段接入真实存储与任务 API。

### 21.11 现有最终 JSON 导入与总体核验（2026-10-03）

阶段提交：`c28d6d1 feat: import candidate cards for complete review`

已将 `D:\02日语\おめでどう\output\cards\final` 中 10 个 JSON 文件导入后台 SQLite。目录内共 122 条文件内卡片记录；单课文件、XMind 文件和合集之间存在重复，按稳定 ID 去重后后台保存 67 张唯一卡片。

后台当前分类：

- 待首次审核：55 张；
- 存在问题：12 张扫描 PDF 候选；
- 已发布：0 张。

扫描候选原本没有正式卡片 ID，后台现按来源、语法名和变体生成稳定 ID，并保留全部 12 张。缺少顶层元数据、等级、教材印刷页码、候选附加字段和模型警告均转为审核问题，不会阻止候选进入后台，但会阻止其在未修正前发布。

卡片详情页新增“完整字段检查”，展示全部 `usages`、来源信息和复核信息。`null`、空字符串和空列表不会隐藏，而是显示为“空值（待检查）”。JSON 原文件保持不变，实际审核修改写入后台 SQLite。

验证结果：Python 32 项通过、3 个子测试通过；Node 管理界面测试 3 项通过；后台 API 实测返回 67 张卡片，分类计数与数据库一致。运行数据库位于后台工作树的 Git 忽略目录，未提交到仓库。

### 21.12 知识卡片审核工作台改造（2026-10-03）

阶段提交：`95474a0 feat: refine card review workspace`

根据人工审核流程调整：侧边栏暂时移除“上传资料”和“处理任务”；卡片列表每页 20 张，67 张卡片共 4 页，提供上一页、下一页和当前页提示；状态分类、来源分类和搜索栏在滚动时固定顶部。

主语法搜索按 `content.grammar` 实时匹配，输入后 250 毫秒刷新。来源筛选现已真实连接 API，支持普通 PDF、扫描 PDF 和 XMind。每张列表卡显示来源类型、来源摘要、状态以及最多两条问题提示和剩余问题数量。

状态快捷分类调整为：全部卡片、存在问题、待首次审核、待发布仓库、已发布。“归档”在当前产品语义中改为待发布仓库：点击“审核完成，放入待发布仓库”会解决当前审核问题并进入仓库，但仍不会进入学习端；随后可单独发布。

验证结果：Python 34 项通过、3 个子测试通过；Node 管理界面测试 4 项通过；`git diff --check` 无错误。后台服务已重启，API 实测第一页返回 20 张、总数 67、总页数 4。

### 21.13 卡片详情审核体验改造（2026-10-03）

阶段提交：`4a1a601 feat: improve card detail review flow`

卡片编辑表单新增每个当前主用法的 `notes/注意` 字段，保存草稿时保留并更新该值，后续发布 JSON 和学习端均可读取。详情页改为左右双栏：左侧完整字段检查，右侧语法卡片编辑；窄屏自动回落为上下布局。

普通空值统一显示“空值”，不再标记“待检查”或高亮。只有 `review.issues` 中实际存在的问题使用红色问题标签。

详情页新增上一张、下一张按钮。卡片列表进入详情时携带当前状态、来源、搜索和页码上下文，相邻卡片接口按相同筛选范围和稳定顺序返回前后卡片，避免每次返回列表。

验证结果：Python 35 项通过、3 个子测试通过；Node 管理界面测试 4 项通过；`git diff --check` 无错误。后台已重启，真实数据第一张卡的下一张导航已通过 API 实测。

### 21.14 固定搭配与单卡字段补充（2026-10-03）

阶段提交：`08a788c feat: edit card collocations in admin`

详情页右侧语法卡片编辑区新增“固定搭配（每行一项）”，读取并保存 `usage.collocations` 数组；空内容保存为 `[]`。左侧完整字段检查新增稳定卡片 ID，因此现在覆盖单张卡片对象的 `id`、`content`、全部 `usages`、`source` 和 `review`。文件级 `schema_version`、`generated_at` 和 `document` 不属于单卡对象，不在单卡详情中重复展示。

验证结果：Python 35 项通过、3 个子测试通过；Node 管理界面测试 4 项通过；`git diff --check` 无错误。

### 21.15 多用法并排知识卡编辑（2026-10-03）

阶段提交：`c81ac28 feat: edit every card usage side by side`

同一语法继续保持一个稳定卡片 ID 和一个 JSON 卡片对象，不拆坏既定数据合同；详情页右侧按 `content.usages` 数量生成独立可编辑知识卡。两个用法显示为知识卡片 1、知识卡片 2，并排排列；窄屏时自动单列。

每张用法卡分别编辑含义、接续、固定搭配、日文例句、中文翻译和注意，保存时按原顺序写回 `usages[0]`、`usages[1]` 等，避免此前只能编辑第一个用法的问题。

验证结果：Python 35 项通过、3 个子测试通过；Node 管理界面测试增加至 5 项通过；`git diff --check` 无错误。

### 21.16 多用法的后台大标题与 App 独立卡展示（2026-10-03）

阶段提交：后台 `1bbb9a1 feat: present usages as distinct learning cards`；App `7fd5234 feat: expand grammar usages into app cards`。

同一语法仍以一个稳定卡片 ID 和一个标准 JSON 对象保存，多个用法继续放在 `content.usages[]`，因此现有导入、审核、导出和数据库结构不需要迁移。

后台详情页右侧会按用法数量并排生成“知识卡片 1”“知识卡片 2”等独立大框；每个大框都重复显示该语法的大标题，并分别编辑含义、接续、固定搭配、例句、翻译和注意。窄屏时自动改为单列。

App 读取标准 JSON 时在展示层展开 `content.usages[]`：每个用法生成一张最终学习卡。展示卡 ID 采用 `${父卡片ID}__usage_${序号}`，同时保留 `parent_id` 和从 0 开始的 `usage_index`，便于以后收藏、学习记录和回溯到后台原始语法卡。这个展开只发生在 App 的读取层，不会反向拆分或破坏标准 JSON。

验证结果：后台 Python 35 项及 3 个子测试通过、后台 Node 5 项通过；App Node 39 项通过；两个工作树的 `git diff --check` 均无错误。

### 21.17 多用法独立等宽编辑卡布局（2026-10-03）

阶段提交：`89d34c9 fix: keep usage editor cards full width`

根据人工审核操作反馈，详情页不再用一个“语法卡片编辑”大框包住并压缩多个用法。左侧完整字段检查保持固定宽度；右侧每个用法本身就是一张完整的 520px 宽编辑卡。

只有一个用法时，第一张编辑卡保持原来的位置和大小；存在第二个用法时，只在第一张右侧追加一张同尺寸卡片，页面的详情工作区提供横向滚动，不缩窄任何一张卡。窄屏设备上再自动改为纵向单列。

每张用法卡均展示并可编辑语法标题、变体、含义、接续、固定搭配、日文例句、中文翻译和注意。语法标题与变体仍是 JSON 卡片级共享字段，因此在任意一张用法卡中修改时，其余用法卡会即时同步，保存后仍只写回一份共享字段，不改变标准 JSON 结构。

验证结果：后台 Python 35 项及 3 个子测试通过；后台 Node 界面测试增加至 6 项通过；`git diff --check` 无错误；本地后台 HTTP 200。

### 21.18 详情页使用完整浏览器可见宽度（2026-10-03）

阶段提交：`8b3a778 fix: use full viewport for card details`

修复宽屏电脑中详情页右侧仍有大量空白、第二张用法卡却被内部横向区域裁切的问题。根因是所有页面共用了 `main` 的 1440px 最大宽度，详情页没有利用侧边栏右侧的剩余浏览器空间。

路由进入卡片详情时会为页面增加 `detail-view` 状态，仅在该状态解除 `main` 最大宽度限制。完整字段检查和多张用法卡现在可使用侧边栏之外的全部可见宽度；知识卡片列表和总览页继续保留原来的最大阅读宽度。

验证结果：后台 Python 35 项及 3 个子测试通过；后台 Node 界面测试增加至 7 项通过；`git diff --check` 无错误；本地后台 HTTP 200。

### 21.19 知识卡片页轻量 JSON 上传导入（2026-10-03）

阶段提交：`7917b7e feat: upload final json from card workspace`

知识卡片页面顶部重新增加“上传并导入”入口，但不恢复独立的“上传资料”和“处理任务”模块。这个入口只接收 Dify 已经生成完成的最终 JSON，并复用既有 `/api/imports/json` 与数据库导入服务，不会调用 Dify 或模型，因此导入动作本身不消耗模型 token。

入口支持一次选择多个 JSON 文件并依次导入。为满足人工总检需求，页面按候选模式导入：缺少字段的卡片也会进入数据库，并转换为待核验问题；不会因为局部空值丢弃整张卡。导入完成后显示新增卡片数、待核验问题数和重复冲突数，并自动重新读取数据库、刷新知识卡片列表。

重复稳定 ID 不会覆盖已有审核结果，而是继续使用既有冲突记录机制。原始 JSON 保持为交换与备份文件；SQLite 数据库是后台审核、编辑、归档与发布的工作数据源。

验证结果：后台 Python 35 项及 3 个子测试通过；后台 Node 测试增加至 10 项通过；`git diff --check` 无错误。

## 22. 扫描 PDF 页码 OCR 新设计（2026-10-03）

### 22.1 已确认的决策

扫描 PDF 采用“用户提供范围和等级 + OCR 自动识别教材印刷页码”的混合方案。

本节是 2026-10-03 新确认的扫描输入合同，对“用户是否输入 N 等级”的决策优先级高于第 21.4 节的旧设计。后续实施和 Dify 对接均以本节为准。

用户每批只需提供：

- PDF 起始页和结束页；
- 该范围属于 `N1`、`N2`、`N3`、`N4` 或 `N5`。

程序逐页渲染图片，裁剪页脚左、中、右候选区域进行 OCR，并利用前后页连续性校验印刷页码。用户输入的 N 等级是权威值，页眉 OCR 只做冲突检查。

完整设计见：

`docs/superpowers/specs/2026-10-03-scanned-pdf-page-metadata-design.md`

### 22.2 三种来源的 JSON 关系

三种来源的最终卡片 JSON 结构不变，前端、后台和学习端继续只消费 `grammar-card-v1.schema.json`。

Dify 之前的中间 JSON 升级为统一的 `ExtractionEnvelope 1.1`。普通 PDF、XMind 和扫描 PDF 使用同一外层：

```json
{
  "envelope_version": "1.1",
  "document": {},
  "extraction_method": "mineru_ocr",
  "blocks": [],
  "warnings": []
}
```

扫描 PDF 只是在每个 `blocks[*].source_context` 中额外填写：

- `level`；
- `pdf_page`；
- `printed_page`；
- `page_image_ref`；
- `page_detection.status/raw_text/confidence/issues`。

普通 PDF 和 XMind 块也保留同样的 `source_context` 外形，不适用字段使用 `null`。XMind 继续通过 `path` 保留树层级。

### 22.3 Dify 扫描分支对接要求

Dify 工作流管理分支需按以下合同调整：

1. 等级只继承 `blocks[*].source_context.level`，不由模型猜测；
2. 最终 `source.page` 继承语法标题首次出现块的 `printed_page`；
3. `pdf_page` 只用于后台溯源，不能写入最终 `source.page`；
4. `page_detection.status = inferred` 时必须生成 `needs_review`；
5. `page_detection.status = unresolved` 时只输出候选卡，不得冒充通过 Schema 1.0 的正式卡；
6. 跨页语法以标题首次出现页为主页；
7. 模型不负责修正或猜测页码；
8. `source.display` 和稳定 ID 继续由本地 Python 层生成。

### 22.4 页码识别状态

- `detected`：本页 OCR 明确识别；
- `inferred`：根据前后页连续性推导，必须复核；
- `unresolved`：无法识别或推导，阻止正式发布；
- `confirmed`：已在后台人工确认或修改。

后台人工核对时需同时展示原始页图、PDF 页序号、印刷页码、识别证据、N 等级和 Dify 卡片字段。

### 22.5 新扫描 PDF 和旧输出

用户已替换本地扫描 PDF 并去除水印。现有旧 OCR Markdown、中间 JSON、Dify 候选卡和人工核对图只用于历史对比，不能作为新 PDF 的验收结果。

实施时必须将输出标识从“文件路径哈希”改为“PDF 内容 SHA-256 指纹”，防止同路径替换文件后新旧结果混用。

### 22.6 当前阶段

本节和独立设计文档已明确数据合同，用户已确认设计。扫描 PDF 按页预处理器已经为页码 79–81 的真实样本生成 `ExtractionEnvelope 1.1`；Dify 扫描分支消费 Envelope、继承来源上下文、区分正式卡/候选卡以及本地生成稳定来源字段的首轮实现也已完成并通过真实样本验证。

仍未完成的是：整本教材批处理验收、普通 PDF/XMind 的完整端到端回归、后台页图对照界面，以及相关工作树的代码评审、提交和合并。因此不能把本阶段描述成全部实施完成。

### 22.7 页脚 OCR 可行性试验

已对当前去水印扫描 PDF 的一个页脚裁剪图运行现有 MinerU 4.0.8。使用 `middle_json`、OCR 模式和 basic tier 后，MinerU 返回独立的 `page_number` 区块，并正确识别出教材印刷页码 `4`，同时保留了该数字的边界框。

结论：不需要另装一套 OCR。后续可直接复用 MinerU 做多区域页脚识别，再由本地程序进行数字合法性和前后页连续性校验。本次只是单页技术验证，不代表整本教材已处理完成。

### 22.8 已编写的实施计划

本地扫描预处理器计划：

`docs/superpowers/plans/2026-10-03-scanned-pdf-page-metadata.md`

Dify 消费 Envelope 1.1、继承来源并区分正式卡/候选卡的计划：

`docs/superpowers/plans/2026-10-03-dify-scanned-page-context.md`

执行顺序以本地预处理器为先。Dify 分支先使用合成 Envelope 1.1 完成测试驱动开发，随后已使用页码 79–81 的真实教材 Envelope 验证；本地扫描预处理器计划仍需继续完成整批验收，Dify 计划已完成首轮核心实现，但尚未完成全部回归、运行手册和合并工作。

### 22.9 Dify 扫描分支真实样本验收（2026-10-03）

输入文件：

`output/scan-n2-pdf-pages-79-81/extraction-envelope-1.1.json`

本次使用本地 Dify 的扫描 PDF 工作流分支处理真实 Envelope 1.1。模型仅负责从 OCR 块中整理语法内容并返回来源块索引；等级、教材印刷页码、`source.display` 和稳定卡片 ID 均由本地确定性后处理继承或生成，模型不能猜测或覆盖这些字段。

最终输出：

`output/scan-n2-pdf-pages-79-81/dify-cleaned-final.json`

验收结果：

- 共输出 8 张正式卡，语法编号 152–159；用户明确排除的第 9 个块未进入结果；
- 等级全部为用户声明的 `N2`，教材印刷页码为 59、60、61；
- 第 60 页为前后页连续性推断值，按合同保留并标记复核；
- 页面 OCR 页眉出现 `N1`，与用户声明的 `N2` 冲突；权威值仍为 `N2`，冲突写入审核问题；
- 8 张卡均为 Schema 1.0 合法正式卡，同时全部为 `review.status = "needs_review"`，原因是上述等级冲突、推断页码或 OCR 字段修正，不代表 JSON 结构失败；
- 没有 `unresolved` 页码，因此没有生成扫描候选文件；
- 最终结果没有残留题号、`△`、真题标签、PDF 页序号或模型内部块索引。

验证结果：JSON Schema 校验通过；8 个稳定 ID 全部唯一；Dify/导出测试 62 项及 3 个子测试通过；`git diff --check` 无错误（仅有 Windows CRLF 提示）。

Dify 扫描分支实现目前位于 `dify-local` 工作树，尚未提交或合并。另有一次新导入的工作流曾在插件服务尚未就绪时显示模型不兼容；插件恢复后可用，本次真实验收使用原有兼容工作流更新扫描提示词完成。后续应清理或明确标记重复导入的工作流，避免人工误选。

### 22.10 reading 分支完成后的兼容性复核（2026-10-04）

`feat/grammar-reading` 已把正式卡片合同升级为 Schema 1.1，并在公共本地处理链中为语法标题和每条日文例句生成 reading。Dify 模型提示词不需要承担 reading 生成；正确边界仍是 Dify 确定 `grammar`、`example.ja` 等内容后，由本地 Sudachi enrichment 生成 reading。

但 `dify-local` 工作树中的独立脚本 `scripts/workflow/export-dify-results.py` 是较早分支上的未提交实现，当前仍固定写出 Schema 1.0，且绕过 reading 分支中的公共 enrichment。2026-10-03 生成的扫描结果 `output/scan-n2-pdf-pages-79-81/dify-cleaned-final.json` 因而仍是历史 1.0 产物：8 张卡均缺少 `content.reading`，8 条日文例句均缺少 `example.reading`。直接使用 Schema 1.1 校验得到 17 个错误（1 个版本错误，加 8 个标题 reading 和 8 个例句 reading 缺失）。该文件仍可作为旧格式清洗结果验收，但不能作为新的 1.1 正式发布文件。

后续整合时需要：

1. 先合并或移植 `feat/grammar-reading` 的 Schema、reading 模块和公共 finalize 逻辑；
2. 将 Dify 独立导出脚本改为调用同一 reading enrichment，输出 `schema_version = "1.1"`，不能在脚本里复制第二套读音算法；
3. 更新 Dify 导出测试和固定样本，覆盖普通 PDF、XMind、扫描 PDF 的标题 reading、例句 reading 和阻断性问题；
4. 用原始 Envelope 与保存的 Dify 候选重新导出页码 79–81 的 8 张卡，再做逐卡读音人工验收；
5. 保留旧 1.0 文件用于历史比对，但文件名或目录需明确标注，避免误导入发布链。

因此，本次复核结论是：Dify 工作流的模型节点本身无需增加 reading；需要更改的是 `dify-local` 的本地导出/校验层，并重新生成此前的真实扫描结果。由于 reading 分支和 Dify 分支尚未合并，当前未在任一分支中直接复制或覆盖对方代码，以免形成两套实现。

### 22.11 Dify 与 reading 整合完成（2026-10-04）

用户确认先完成兼容改造，再进入后台管理页面测试。`dify-local` 分支已先提交原有扫描导出成果 `060936d`，随后合并 `feat/grammar-reading`，解决 README、依赖、候选解析和 finalize 的历史冲突，并以提交 `f72501d` 保存整合结果。

本次没有让 Dify 模型生成 reading。独立 Dify 导出继续先确定语法内容和来源，然后调用公共 `finalize_document`；公共 finalize 使用唯一的 `omedetou_cards.reading` 实现生成 `content.reading` 与 `example.reading`，并输出 Schema 1.1。独立导出校验器改为根据文档自身的 `schema_version` 加载对应 Schema；工作流校验 API 同样不再固定使用 1.0。普通 PDF/XMind 合集导出的版本也升级为 1.1。

真实扫描旧结果已保留，另生成可供后台测试的新文件：

`output/scan-n2-pdf-pages-79-81/dify-cleaned-final-v1.1.json`

新文件包含 8 张卡、8 个标题 reading 和 8 个日文例句 reading，通过 Schema 1.1 校验。reading 组件没有为这批内容产生新的不确定性问题；原有页眉等级冲突、推断页码等复核问题继续保留。使用临时后台数据库调用真实 `/api/imports/json` 接口验收：HTTP 200，导入 8 张、冲突 0、审核问题共 19 条，8 张均进入 `has_issues`，符合后续后台人工测试预期。

测试记录：新增的扫描 Dify 导出测试先在旧实现上因实际输出 `1.0` 而失败，整合后转为通过；合并后的完整项目测试为 145 项及 3 个子测试通过。误运行仓库根目录裸 `pytest` 会收集 `runtime/dify` 的第三方源码测试，正确的项目范围是 `pytest tests`；在当前两个历史虚拟环境依赖分散的情况下，验证时显式使用当前 `src`、reading 工作树的 Sudachi 环境和 Dify 工作树的 PyYAML 包。

## 23. 后台原始资料全链路处理设计（2026-10-03）

阶段提交：`af2d562 docs: design admin source processing pipeline`

用户确认后台需要把现有人工操作链路自动化：原始资料上传、本地解析、中间 JSON、Dify/DeepSeek 清洗、最终 JSON 校验、数据库导入和知识卡片展示。左侧导航将在“知识卡片”下方增加“资料解析”，三种来源使用动态表单。

扫描 PDF 继续严格遵守第 22 节已确认合同：管理员填写 PDF 起止页和 N1–N5 等级；等级是权威值，模型不猜测或覆盖。教材实际印刷页码由本地 OCR 与连续性判断，无法确认时进入待核验。

大 PDF 的去重规则已经明确：原始文件按内容 SHA-256 只保存一份，但每个“资料类型 + 页码范围 + N 等级 + 处理版本”是独立任务。同一个 PDF 可以先处理 1–20 页，再处理 21–40 页，也允许重叠范围；只有全部任务参数完全相同且已有成功结果时才提示复用，管理员仍可明确重新处理。

正式设计文档：

`docs/superpowers/specs/2026-10-03-admin-source-processing-design.md`

设计包括：三种输入表单、串行后台任务、阶段恢复、Dify 本地配置、文件指纹、产物目录、最终自动导入、冲突保护、错误重试、API 草案和验收标准。当前只完成设计，尚未编写实施计划或开始代码开发。

### 23.1 实施计划已编写

阶段提交：`a473324 docs: plan admin source processing pipeline`

实施计划：

`docs/superpowers/plans/2026-10-03-admin-source-processing.md`

计划共 10 个可独立验证的任务，依次覆盖数据库合同、内容寻址文件存储、任务 API、资料解析页面、Envelope/Dify 最终化合同合并、普通 PDF/XMind 适配、扫描 PDF 页码上下文、Dify 安全连接、串行任务恢复与自动导入、三资料端到端验收和操作说明。

实施计划再次固定：同一大 PDF 物理文件只保存一份，但不同页码范围或 N 等级可以创建不同任务；扫描 PDF 必须由管理员填写页码范围和 N 等级。当前仅完成计划，尚未开始生产代码实施。

### 23.2 第一阶段：资料与处理任务数据库合同（2026-10-03）

阶段提交：`de2e123 feat: persist source processing jobs`

后台数据库新增第二次迁移。`source_files` 从带处理含义的 `document_type` 调整为只描述物理文件的 `media_type`；处理类型继续归每个任务所有，因此同一 PDF 可以分别按普通 PDF 或扫描 PDF 方式创建任务。

`processing_jobs` 新增资料标题、管理员声明的 N 等级、处理管线版本、任务指纹和结果摘要。任务指纹建立索引但不设唯一约束，既可以复用完全相同的成功任务，也允许管理员明确重新处理。

新增处理任务请求/返回数据合同和 `ProcessingRepository.find_reusable()`。只有状态为完成或待人工核验、且任务指纹完全相同的记录可复用；失败或仍在运行的任务不会被误当作成功缓存。

验证结果：本阶段数据库/迁移测试 12 项通过；完整 Python 44 项及 3 个子测试通过；前端 Node 10 项通过；`git diff --check` 无错误。

### 23.3 第二阶段：原始资料按内容指纹存储（2026-10-03）

阶段提交：`3ba3d34 feat: store uploaded sources by content hash`

新增 `SourceStore`。上传过程采用分块读取和临时文件，边写入边计算完整内容 SHA-256；读取完整、大小合法并同步到磁盘后，才原子移动到 `data/admin/uploads/<sha256>/source.<ext>` 并写入数据库。

同一内容即使文件名不同也只复用一份物理文件；相同文件名但内容不同会分开保存。普通/扫描资料只接受 PDF，XMind 只接受 `.xmind`。超过大小限制、上传中断或格式不匹配时会清除临时文件，不会留下可被误复用的半文件或数据库记录。

验证结果：本阶段存储测试 8 项通过；完整 Python 52 项及 3 个子测试通过；前端 Node 10 项通过；`git diff --check` 无错误。

### 23.4 第三阶段：资料上传与处理任务 API（2026-10-03）

阶段提交：`1a90678 feat: add source processing APIs`

新增原始资料上传、创建/列出/查看处理任务、失败任务重试和受限产物下载接口。接口只创建排队任务，不会在网页请求中直接运行耗时的 MinerU。

任务请求按来源动态校验：扫描 PDF 必须填写从 1 开始的起止页和 N1–N5 等级；普通 PDF 可选页码范围但不能填写等级；XMind 不能填写 PDF 页码或等级。任务指纹由文件 SHA-256、来源类型、页码范围、等级和管线版本共同生成。

同一大 PDF 的 1–20、21–40 或重叠范围都会生成独立任务；完全相同且已经成功的任务会返回既有结果，`reprocess=true` 时仍可明确重新处理。产物下载只允许已知种类并验证路径位于对应任务目录，不能通过文件名或路径访问任意本地文件。

验证结果：本阶段 API 测试 4 项通过；完整 Python 56 项及 3 个子测试通过；前端 Node 10 项通过；`git diff --check` 无错误。

### 23.5 第四阶段：后台“资料解析”操作页面（2026-10-03）

阶段提交：`cf35245 feat: add source processing workspace`

左侧导航已在“知识卡片”正下方增加“资料解析”。页面提供普通 PDF、扫描 PDF 和 XMind 三种动态上传表单：普通 PDF 可选处理页码范围；扫描 PDF 必须填写从 1 开始的 PDF 页码范围和 N1–N5 等级；XMind 不显示无关页码或等级字段。

提交时页面先上传原始文件，再创建对应处理任务。任务列表显示当前阶段、状态和错误信息；只有失败任务出现“重试”按钮，已经完成或进入待人工核验的任务可直接前往知识卡片。页面可见且存在未结束任务时会自动刷新，无需管理员手动反复刷新。

前端不会要求填写 Dify 密钥，也不会把密钥暴露到浏览器；Dify 连接与本地安全配置继续留在后续阶段实现。

验证结果：完整 Python 56 项及 3 个子测试通过；前端 Node 13 项通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.6 第五阶段：中间 JSON 1.1 与最终卡片合同统一（2026-10-03）

阶段提交：`9702314 feat: unify extraction and finalization contracts`

后台分支已接入 Dify 工作流分支中经过验证的数据合同。普通 PDF、扫描 PDF 和 XMind 的本地解析结果现在统一输出 `ExtractionEnvelope 1.1`，每个内容块都保留完整 `source_context`，即使其中部分字段为空也不会被省略。XMind 提取方式统一标记为 `xmind_tree`。

新增 Dify 候选 JSON 检查和最终卡片合并：拒绝 Markdown 包裹、错误分块编号、模型自行生成的最终卡片 ID 和不符合 Schema 的字段；重复卡片会合并，内容冲突会保留并自动标记为待人工核验；稳定 ID 继续由本地规则生成，最终正式文档保持 Grammar Card Schema 1.0。

扫描 PDF 的来源合同已固定：管理员填写的 N 等级是权威值；PDF 页序号只保存在审核记录中，绝不写入前端展示的教材页码；由相邻页推断出的教材印刷页码可以进入正式卡片但必须待核验；仍无法确认印刷页码的内容单独进入复核候选，不混入正式卡片。

验证结果：卡片合同 27 项及 3 个子测试通过；完整 Python 62 项及 3 个子测试通过；前端 Node 13 项通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.7 第六阶段：普通 PDF 与 XMind 本地资料适配器（2026-10-03）

阶段提交：`028c667 feat: prepare ordinary pdf and xmind sources`

普通 PDF 已接通本地 MinerU 解析适配器。后台会在启动 MinerU 前先读取 PDF 总页数并校验管理员填写的页码范围；超出范围会直接返回中文错误，不浪费时间启动解析。后台使用从 1 开始的页面输入，传给 MinerU 时会自动转换为其从 0 开始的页码格式；未填写范围时处理全部页面。

MinerU 通过安全的参数数组调用，不拼接命令字符串，Unicode 文件名可以正常传递。解析输出必须且只能找到一个 Markdown 文件，否则任务会以可读错误停止。中间 JSON 原子写入任务自己的目录，物理源文件的内容 SHA-256 用于 MinerU 输出身份，不再依赖容易变化的本地文件路径。

XMind 资料直接读取其树结构并生成 Envelope 1.1，不经过 MinerU；资料标题采用管理员在后台填写的标题。普通 PDF 和 XMind 的产物都限制在对应任务目录内。

验证结果：适配器测试 4 项通过；PowerShell 参数合同通过；完整 Python 66 项及 3 个子测试通过；前端 Node 13 项通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.8 第七阶段：扫描 PDF 页码上下文与等级冲突处理（2026-10-03）

阶段提交：`e1c3f2e feat: prepare scanned pdf page context`

扫描 PDF 适配器已接通 MinerU 的 middle JSON 输出。后台只解析管理员填写的 PDF 页码范围，同时为每一页保留页面图像、PDF 页序号、教材印刷页码、页码识别状态和 OCR 证据。页面图像写入对应任务目录，供后续人工核验使用。

教材印刷页码会从 MinerU 的 `page_number` 块或页面底部数字中识别，不限制页脚位于左侧、中间或右侧。如果前后页已识别且中间只缺一页，可以按连续性推断该页；推断值必须标记待人工核验。如果连续缺失两页或更多，不进行冒险推断，保持未识别并进入复核候选。

管理员填写的 N1–N5 等级继续是唯一权威值。若 OCR 页眉识别出不同等级，后台不会覆盖管理员填写值，而是在该页所有内容的 `page_detection.issues` 中记录冲突。PDF 页序号不进入 App 的教材页码字段。

验证结果：扫描页码与适配器测试 3 项通过；完整 Python 69 项及 3 个子测试通过；前端 Node 13 项通过；PowerShell 参数合同通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.9 第八阶段：后台安全连接本地 Dify（2026-10-03）

阶段提交：`8342825 feat: connect admin to local dify workflow`

“资料解析”页面新增 Dify 连接区，可直接粘贴 API 密钥并检测本地服务。密钥使用当前 Windows 用户的 DPAPI 加密后保存在本机；云端部署时可改用 `OMEDETOU_DIFY_API_KEY` 环境变量。后台接口和页面只返回是否配置、能否连接及末四位，完整密钥不会返回浏览器、错误内容或日志。

Dify 客户端会先把 UTF-8 中间 JSON 以 `intermediate.txt` 和 `text/plain` 上传，再以阻塞模式调用工作流，并要求输出非空 `candidate_json`。密钥错误、连接失败、超时、上传失败或缺少输出都会转换为不含密钥的中文阶段错误；原有中间 JSON 会继续保留，便于修复连接后直接重试。

验证结果：Dify 密钥、客户端及接口测试 5 项通过；完整 Python 74 项及 3 个子测试通过；前端 Node 14 项通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.10 第九阶段：串行后台任务、断点恢复与自动导入（2026-10-03）

阶段提交：`f77e871 feat: run and recover source processing jobs`

后台已经把此前独立完成的步骤串成自动任务：本地资料解析 → 保存 Envelope 1.1 → 上传 Dify 并保存候选 JSON → 校验和最终化 → 保存正式 JSON／复核候选 → 导入 SQLite → 在知识卡片页面显示。任务使用单工作线程串行执行，避免同时运行多个 MinerU 任务挤占本机资源。

每个安全阶段的产物都会先原子写入磁盘，再更新数据库阶段记录。任务失败后会保留已完成的中间 JSON、Dify 候选 JSON 和最终 JSON；点击重试时从第一个缺失阶段继续，不会无意义地重复解析或再次消耗 Dify。应用异常退出时，处于解析、生成或校验中的任务会在下次启动时转为可重试失败状态，并保留最近安全阶段。

只有已经配置 Dify 密钥时，新任务才会自动进入队列；未配置时保持等待。保存并检测到有效 Dify 连接后，所有等待任务会自动入队。正式卡片和无法确认印刷页码的复核候选都会导入数据库；导入数量、问题、冲突、正式卡和复核候选数量记录在任务摘要中。

验证结果：任务阶段、断点复用和启动恢复测试 3 项通过；完整 Python 77 项及 3 个子测试通过；前端 Node 14 项通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.11 第十阶段：三资料端到端验收与操作交接（2026-10-03）

阶段提交：`febd911 docs: verify source processing workflow`

已增加三资料端到端自动验收，覆盖普通 PDF、扫描 PDF、XMind 的上传、创建任务、适配器输出、Dify 候选、最终化、SQLite 导入及 `/api/cards` 页面可见性。合成验收共导入 3 张卡片，空字段继续保留，扫描资料的复核提示和教材印刷页码均进入后台。

验收期间修正了 MinerU 运行目录与每个任务输出目录的分离：后台可继续使用主项目 `.venv` 内已安装的 MinerU，但所有解析文件严格写入当前任务目录。工作树运行时会自动识别主项目作为默认 MinerU 运行根目录，也可通过 `OMEDETOU_MINERU_ROOT` 明确配置。

新增操作说明 `docs/admin-source-processing-operator-guide.md`，包含后台启动命令、Dify 密钥设置、三种资料填写方式、扫描 PDF 页码规则、同一大 PDF 多范围处理、状态含义、断点重试、文件位置及数据库／JSON 的关系。README 已更新为当前后台能力。

本机检查确认 `http://localhost/v1` 可响应，主项目 `.venv/Scripts/mineru-kit.exe` 存在。因为后台尚未保存用户的 Dify 工作流 API 密钥，本阶段没有代替用户发起新的真实模型调用；此前批准的扫描样本 79–81 页 N2 真实产物继续作为真实基准，位于 `output/scan-n2-pdf-pages-79-81/`，正式卡 8 张，教材页码 59–61，推断页及 N1/N2 页眉冲突均已标记复核。

最终验证结果：完整 Python 78 项及 3 个子测试通过；前端 Node 14 项通过；PowerShell MinerU 参数合同通过；`git diff --check` 无错误（仅有 Windows 换行提示）。原始资料全链路实施计划的 10 个任务现已全部完成。

### 23.12 Dify 密钥类型提示修复（2026-10-03）

修复提交：`643611f fix: distinguish dify workflow keys`

实际操作中管理员误把 `sk-` 开头的模型供应商密钥填入 Dify 工作流连接区，Dify `/parameters` 返回 401 `Access token is invalid`。后台现在明确要求填写 Dify 工作流“访问 API”页面生成的 `app-` 密钥；输入 `sk-` 或其他类型时直接返回中文说明，不再只显示笼统的无法连接。页面占位文字和辅助说明已同步更新。

验证结果：完整 Python 79 项及 3 个子测试通过；前端 Node 14 项通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.13 MinerU 扫描输出格式兼容修复（2026-10-03）

修复提交：`5ed4a8a fix: use mineru middle json format`

管理员首次通过后台提交扫描 PDF（PDF 第 99–101 页、声明 N2）时，任务在 MinerU 参数校验阶段失败。根因是当前本机 MinerU 4.0.8 的 middle JSON 格式名为 `middle_json`，后台误用了 `middle-json`。现已统一为 MinerU 实际支持的下划线格式，并在 PowerShell 合同测试中固定该参数，避免以后回归。

该次失败发生在本地解析阶段，尚未调用 Dify，不消耗模型额度；原始 PDF 和任务参数均已保留，可直接从后台重试。

验证结果：扫描／普通资料适配器测试 5 项通过；完整 Python 79 项及 3 个子测试通过；PowerShell MinerU 参数合同通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.14 后台 PDF 页码与 MinerU 页码基准修复（2026-10-03）

修复提交：`4578bce fix: keep admin pdf pages one based`

修复 `middle_json` 格式后，首次真实重试成功生成 MinerU middle JSON，但请求的 PDF 第 99–101 页被输出为 `page_idx` 97–99。真实输出证明当前 MinerU 4.0.8 的 `--pages` 参数本身使用从 1 开始的页码，而 middle JSON 内的 `page_idx` 才从 0 开始。后台此前对管理员输入额外减 1，造成整体向前偏一页。

普通 PDF 和扫描 PDF 现在都把管理员按 WPS／PDF 阅读器填写的起止页原样传给 MinerU；读取 middle JSON 时再把 `page_idx + 1` 映射回 PDF 显示页。扫描 99–101 页的参数合同和适配器测试已固定该行为。

验证结果：资料适配器测试 5 项通过；完整 Python 79 项及 3 个子测试通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.15 Dify 候选 JSON 包装兼容修复（2026-10-03）

修复提交：`3074d06 fix: unwrap dify candidate json`

真实扫描任务在 MinerU 成功后进入 Dify，Dify 返回约 69 KB 内容并成功保存候选产物，但输出包含 `<think>...</think>` 推理段和 JSON 代码围栏，后台此前直接从首字符执行 `json.loads`，因此在最终校验阶段报 `Expecting value: line 1 column 1`。

后台现在会先移除 Dify 推理标签和 Markdown 代码围栏，提取首尾 JSON 对象，再把候选产物原子规范化为纯 JSON。重试会直接复用已保存的 intermediate 与 candidate，不会重新运行 MinerU 或再次调用 Dify。

验证结果：候选包装与阶段复用测试通过；完整 Python 79 项及 3 个子测试通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.16 扫描审计字段与最终 App Schema 分离（2026-10-03）

修复提交：`9cd84e4 fix: keep scan audit fields out of final schema`

真实任务成功清理 Dify 候选后，最终 Schema 校验发现中间 Envelope 的 `content_fingerprint`、`declared_level` 和 `requested_pdf_pages` 被带入最终文档的 `document` 对象。Grammar Card Schema 1.0 的文档身份只允许 `title` 和 `type`，因此校验被正确阻止。

后台现在把上述扫描审计信息继续完整保留在 intermediate 和任务记录中，最终 App JSON 的 `document` 只写标题与资料类型。端到端测试已加入带扫描审计元数据的真实合同形态，防止再次回归。

验证结果：三资料端到端测试通过；完整 Python 79 项及 3 个子测试通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.17 空字段卡片保留并转人工复核（2026-10-03）

修复提交：`d8bef5e fix: import incomplete cards for review`

真实扫描候选中第 7 张卡只有接续，`meaning = null`。严格最终 Schema 校验正确识别到该卡不能进入 App 正式 JSON，但此前会因此阻断整个任务，与管理员“即使字段为空也必须进入后台总体检查”的要求不符。

后台现在逐卡校验：合规卡片进入 `final.json`；字段不完整的卡片保留稳定 ID、全部已有字段和来源信息，自动添加例如“含义为空，需要人工补充”的问题提示，写入 `review-candidates.json` 并以候选模式导入 SQLite。单张不完整卡不再阻止同批其他卡片入库。

验证结果：带 `meaning = null` 的扫描端到端测试通过；完整 Python 79 项及 3 个子测试通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.18 扫描教材页码单页 OCR 离群修正（2026-10-03）

修复提交：`8448f87 fix: correct isolated scanned page outliers`

首次真实任务完成导入后复查 intermediate，PDF 第 99–101 页的教材印刷页码被识别为 `179、80、81`。后两页连续，证明第一页 OCR 在 `79` 前误添了 `1`。后台此前只处理“完全缺失一页”，不会处理“识别出数字但与连续页明显冲突”的情况。

页码检测现在会利用连续三页关系纠正单个离群值：`179、80、81` 转为 `79、80、81`，被修正页状态为 `inferred`，并保留原始识别值和“必须人工复核”提示。规则同样覆盖中间页或末页的单个离群值，不跨越多页进行冒险推断。

验证结果：扫描页码检测测试 3 项通过；完整 Python 80 项及 3 个子测试通过；`git diff --check` 无错误（仅有 Windows 换行提示）。

### 23.19 首次后台扫描 PDF 真实验收完成（2026-10-03）

管理员通过后台上传《新日本语能力考试 N1–N5 文法详解》扫描 PDF，选择 PDF 第 99–101 页并声明 N2。经过 23.13–23.18 的真实链路修复后，任务 1 最终状态为 `waiting_review`、安全阶段为 `imported`。

最终结果：共导入 9 张卡片，无重复冲突；8 张为 Schema 1.0 正式卡，1 张因 `meaning = null` 进入复核候选；共生成 20 条审核问题。教材印刷页码最终为 79、80、81，其中 PDF 第 99 页原始 OCR 值 179 已按后续连续页修正为 79，并明确标记 `inferred` 与人工复核；PDF 第 100、101 页分别检测为 80、81。

任务产物位于 `output/admin/generated/jobs/1/`：`intermediate.json`、纯 JSON 的 `candidate.json`、`final.json`、`review-candidates.json` 和扫描页图片。全部 9 张已进入 SQLite，后台 `/api/cards` 当前可见卡片总数为 84。

修正错误来源数据前已备份数据库和旧产物到 `output/admin/backups/task-1-before-page-fix-20261003/`。仅移除并重建本任务首次错误导入的 9 张卡片，没有修改此前卡片；重建复用了已保存 Dify 候选，没有再次调用模型。

### 23.20 连续审核、来源字段编辑与资料批次管理（2026-10-03）

后台已增加完整的导入批次归属：新上传的最终 JSON 会建立“JSON 导入批次”，资料解析任务的正式卡和复核候选会共享同一个“资料解析批次”，并同时关联原始资料。数据库迁移版本为 `0003`，现有 84 张卡片因旧结构无法可靠反推各自页码任务，统一进入明确标记的“历史导入卡片”批次，没有猜测或改写来源。迁移前数据库已备份至 `output/admin/backups/admin-before-import-batches-20261003.sqlite3`。

左侧新增“资料来源管理”，可查看每份资料和每个导入批次的页码范围、声明等级、有效卡片数和未解决问题数。支持删除单张卡片或整批卡片：删除前会在 `output/admin/backups/deletions/` 写入完整 JSON 备份；批次删除只影响该批卡片，不删除原始 PDF，也不影响同一 PDF 的其他页码范围；删除后的相同任务允许重新处理。磁盘中的 Dify `final.json` 保持不变。

卡片详情新增“来源与复核字段”编辑区，可直接修改资料名称、资料类型、N 等级、册、课、印刷页码和来源显示文字。修改进入 SQLite `draft_payload` 并形成卡片版本，`original_payload` 仍作为最初导入快照。补齐等级或页码时，相应缺失问题自动解决；发布到学习端和后续导出使用修改后的版本。

连续审核逻辑已调整：从带筛选条件的列表进入详情时保存当时完整的卡片 ID 队列；点击“审核完成，放入待发布仓库”后仍停留当前详情，状态和提示就地更新；上一张/下一张继续使用进入详情时的待审核／问题／来源／搜索队列，不会因为当前卡状态改变而丢失位置。

启动命令已补充 `--app-dir src`，确保 Uvicorn 加载当前工作树源码。若 Windows DPAPI 保存的旧 Dify 密钥因用户上下文变化无法解密，后台不再整体启动失败，而是正常开放卡片管理并将 Dify 显示为需要重新连接。

实际本地验收：数据库版本 `0003`，卡片数 84，来源管理返回 1 份原始资料和 1 个包含 84 张卡片的历史批次，`/api/health` 返回 `ok`。完整验证为 Python 86 项及 3 个子测试、前端 Node 17 项全部通过。

### 23.21 详情横排、用法合并辅助与删除后连续审核（2026-10-04）

详情页现按“完整字段检查｜来源与复核字段｜知识卡片 1｜知识卡片 2……”同一横排展示，不再把来源编辑区堆叠在知识卡片上方。为保证 1720 px 宽屏上第一张 520 px 知识卡和操作完整可见，来源编辑区调整为 320 px 单列字段；三块区域顶部对齐，后续用法继续横向排列。

多用法语法的每张知识卡右上角新增“移除此用法”。管理员可先把需要保留的含义、接续、搭配、例句和注意合并到目标卡片，再移除多余用法；移除只影响当前页面草稿，点击“保存草稿”后才写入 SQLite。系统禁止移除最后一个用法。若该语法已经发布，学习端继续使用旧发布版本，直到管理员再次发布修改后的草稿。

页面底部“删除这张卡片”继续表示删除整个数据库语法记录。删除后不再返回列表：优先进入冻结审核队列中的下一张，没有下一张时进入上一张，两边都没有时才返回列表；删除卡片 ID 同时从审核队列移除，避免下一次导航回到已删除记录。原有删除备份机制保持不变。

视觉核对使用用户提供的两张截图和真实 `～ていく` 三用法数据，在 1720 × 824 浏览器视口完成。最终测量为完整字段区 `309–829`、来源区 `849–1169`、第一张知识卡 `1189–1709`，移除按钮完整可见。设计 QA 记录在 `design-qa.md`。

验证结果：完整 Python 86 项及 3 个子测试通过；前端 Node 21 项通过；后台 `/api/health` 返回 `ok`；`git diff --check` 无错误（仅有 Windows 换行提示）。

## 24. 语法标题 reading 需求与技术路径（2026-10-04）

### 24.1 已确认的产品需求

每张语法卡需要新增语法标题的标准假名读音，用于学习端展示，并为后续标题朗读提供稳定输入。reading 的目标是标注标题中汉字的读音，同时保留原语法标题的结构。建议字段位于 `content.reading`：

```json
{
  "content": {
    "grammar": "～甲斐があって／甲斐がある／甲斐もなく／甲斐がない",
    "reading": "～かいがあって／かいがある／かいもなく／かいがない",
    "variants": [],
    "usages": []
  }
}
```

固定规则：

- 标题中汉字的读音统一写成平假名，不使用罗马字；原文已经是平假名时保持平假名，原文已经是片假名时保持片假名，不把片假名强制转换成平假名；
- `reading` 是给用户看的标准假名写法，不是 TTS 内部为了自然发音产生的音素或助词变音结果；
- `reading` 应与清理后的 `grammar` 结构对齐，保留 `～`、`+`、`／` 等结构符号；若标题中包含“名詞”等有意义文字，则把汉字转换成平假名并保留其位置，例如 `名詞＋にかかわらず` 对应 `めいし＋にかかわらず`；
- 资料中的语法编号仍由既有标题清洗流程移除，但 reading 生成器不应为了 TTS 再次删改已经确定的语法标题结构；
- 括号中的可选音按自然语法形式展开，例如 `～（よ）うが／～（よ）うと` 对应 `～ようが／～ようと`；
- 多个语法形式继续用 `／` 对齐保留，不把变体错误合并或遗漏；
- 标题旁显示小喇叭时，系统以 `content.reading` 为输入生成临时 TTS 文本；学习端同时向用户显示 reading；
- 日文例句旁也需要预留小喇叭，但例句直接朗读 `example.ja`，本阶段不为例句增加单独的 reading 字段；
- 中文翻译不朗读；
- `reading` 无法可靠生成或未经确认时，卡片进入问题区并阻止发布。

该字段会改变正式数据合同。实施分支需决定将最终卡片 Schema 升级为 1.1，并明确旧 1.0 文件的导入兼容边界；不应无版本说明地直接改变 1.0 合同。

### 24.2 三种资料来源的统一策略

普通 PDF 和 XMind 原资料通常没有语法标题的平假名标注。扫描 PDF 原书虽然在部分汉字上方印有振假名，但当前 MinerU 输出不能稳定保留“汉字—振假名”的结构对应关系。

已检查：

- 旧扫描样本的中间 JSON 只是忠实保存 MinerU Markdown，转换程序没有主动删除振假名；
- 旧 MinerU Markdown 本身已经缺少结构化振假名；
- 去水印新 PDF 的 `middle_json` 也没有稳定保存标题振假名，部分小字会消失、与正文粘连或出现在错误位置；
- 因此不能仅通过修改中间 JSON 输出指令可靠恢复扫描标题读音。

三种来源应使用同一条 reading 生成边界：先由现有流程确定最终 `grammar`，再由本地日语读音组件生成 `reading` 候选。扫描原页和可能识别到的振假名只作为人工复核证据，不作为自动发布的唯一依据。

```text
普通 PDF ─┐
XMind    ─┼→ 中间 JSON → Dify 提取 grammar → 本地 reading 生成器
扫描 PDF ─┘                                      ↓
                                            最终 JSON
                                                ↓
                                            后台人工审核
```

### 24.3 本地日语读音组件

首选方案为在项目 Python 环境中加入开源的 `SudachiPy + sudachidict_core`。SudachiPy 是本地日语词典和形态分析工具，不是生成式大模型。该组件安装在项目 `.venv` 中，由本地 Python 层调用，不配置在 Dify、SQLite、前端或 iPhone 中，也不需要把语法资料上传到第三方读音服务。

建议新增职责单一的模块，例如：

`src/omedetou_cards/reading.py`

该模块负责：

1. 接收已经由上游清洗并确定的 `grammar`，保持其 `～`、`+`、`／` 等结构；
2. 保留并分别处理多个语法形式，并按规则展开括号中的可选音；
3. 使用 SudachiPy 取得汉字部分的词语读音；SudachiPy 通常返回片假名读音，程序只把这些由汉字转换得到的读音改写成平假名；
4. 原标题中已经存在的平假名和片假名保持原样，不把片假名词改写成平假名；
5. 对空结果、未登录词、仍残留未标注汉字、混入异常中文或其他低可信结果生成审核问题；
6. 只写入 reading 候选，不自行把卡片标记为已审核或已发布。

建议处理位置为 Dify 已确定卡片标题之后、最终 Schema 校验和 SQLite 导入之前。Dify 仍负责从复杂资料中识别正确的语法标题；本地工具负责批量、确定性地生成读音，避免大量卡片持续消耗模型调用。必要时可将 Dify 作为本地工具失败后的候选补充，但补充结果同样必须进入人工审核。

### 24.4 后台审核与重新导入

后台详情页需要增加“朗读文字”输入框，与 `content.grammar` 同时展示。管理员可以修改 reading；保存后进入 SQLite 的 `draft_payload` 并生成版本历史。审核完成及发布校验必须检查 reading 是否存在、汉字是否已经得到假名标注、原有片假名和结构符号是否正确保留，以及是否仍有未解决的 reading 问题。

当前后台已支持按导入批次删除，并在删除前保存可恢复备份。现有旧卡片不要求原地批量迁移 reading，可在新分支完成 Schema、生成器、Dify边界、后台字段和测试后：

```text
备份并按导入批次删除旧卡片
→ 使用升级后的三资料流程重新处理
→ 生成带 content.reading 的最终 JSON
→ 重新导入 SQLite
→ 在后台逐卡确认 reading
```

批次删除只删除该批数据库卡片，不会自动删除原始资料、Dify 产物或历史磁盘文件；重新处理时必须避免误用旧的无 reading 最终 JSON。

### 24.5 音频边界

本阶段只实现和审核用户可见的标准 `reading`，不生成或保存音频文件。

后续音频阶段可先使用浏览器／设备系统 TTS，也可评估本地开源 TTS。标题以 `content.reading` 为来源，但在送入 TTS 前应临时生成专用播放文本，删除或替换 `～`、`+`、`／` 等不发音结构符号并加入必要停顿；例句直接朗读 `example.ja`。即使采用开源 TTS，也不能假设模型一定会正确忽略这些符号，显示用 reading 与播放用临时文本必须保持不同职责。

TTS 内部的发音形式不能反写覆盖给用户看的 reading，例如页面书写为 `～はおろか` 时，TTS 可能按实际语音读成 `わおろか`，但页面仍应显示标准写法 `～はおろか`。

如以后要求所有设备使用统一声音，再单独评估 pyopenjtalk、VOICEVOX 或云端 TTS，并决定音频生成、文件存储、缓存、授权和重新生成策略。该工作不属于 reading 新分支的首期范围。

### 24.6 新分支建议的验收范围

新分支至少应覆盖：

- JSON Schema 与合法／非法 reading 样例；
- 普通 PDF、XMind、扫描 PDF 三条路径均产出 reading；
- 标题中的汉字转平假名、原有片假名保留、`～`／`+` 等结构符号保留、括号可选音展开和多个变体的固定回归样本；
- 汉字、多音字、古典表达、OCR 错字和无法转换内容进入人工复核；
- 后台 reading 展示、编辑、保存、版本记录和发布阻断；
- 学习端 API 返回 reading；
- 前端后续可消费 reading，但小喇叭和 TTS 播放可作为独立后续任务；
- 旧批次删除、重新处理和重新导入不会误用旧产物或影响其他批次。

本节仅记录已确认需求和建议技术路径。截至 2026-10-04，SudachiPy、Schema 1.1、reading 生成器、后台字段及前端展示尚未实施，应由新的独立分支完成。

## 25. 语法标题与日文例句 reading 实际完成记录（2026-10-04）

> 本章记录 `feat/grammar-reading` 分支的实际实现结果，不是计划。第 24 章是实施前的历史需求记录，其中“例句直接朗读 `example.ja`、本阶段不增加单独 reading”的描述已被后续确认的新需求替代；实际实现同时为语法标题和每条日文例句保存展示用 reading。

### 25.1 分支、工作树与提交状态

- 工作树：`D:\02日语\おめでどう\.worktrees\grammar-reading`
- Git 分支：`feat/grammar-reading`
- 当前 HEAD：`09354bc0123353e80553c3cb15d0d93a8f3a4026`（`fix: close reading publication review gaps`）
- 实现已提交到该功能分支。
- 截至本记录写入时，**尚未合并到 `main`，也未推送或创建 PR**。
- 本章直接追加到用户指定的主工作树交接文档；由于主工作树原先已有未提交修改，本次没有在功能分支中覆盖或提交主工作树的交接文件。

### 25.2 JSON 与 Schema 的最终决定

保留 Schema 1.0 文件和校验能力，不改写旧合同；新增完整的 `schemas/grammar-card-v1.1.schema.json`。新处理链路和新发布结果声明 `schema_version: "1.1"`。

Schema 1.1 在原有完整卡片结构上新增并要求：

```json
{
  "schema_version": "1.1",
  "cards": [
    {
      "content": {
        "grammar": "～甲斐があって",
        "reading": "～かいがあって",
        "variants": [],
        "usages": [
          {
            "example": {
              "ja": "努力した甲斐があって、合格できた。",
              "reading": "どりょくしたかいがあって、ごうかくできた。",
              "zh": "努力有了回报，终于通过了。"
            }
          }
        ]
      }
    }
  ]
}
```

- `content.reading` 是必填非空字符串。
- `example.ja` 为非空字符串时，`example.reading` 必须是非空字符串；`example.ja` 为 `null` 时，reading 必须为 `null`。
- 没有汉字的标题或例句仍写入 reading，内容保持原样；只是跳过 Sudachi 分词调用。标题中的可选音括号仍按已确认规则展开。
- 旧 1.0 JSON 仍可导入后台，但会生成缺少 reading 的阻断问题，不能按 1.1 正式发布。旧数据库中已经存在、但没有 reading 的 `published_payload` 不会被学习端接口冒充为 1.1 返回。

### 25.3 reading 生成与人工复核

新增 `src/omedetou_cards/reading.py`，使用本地 `SudachiPy + sudachidict_core`：

- 只把由含汉字 token 得到的片假名词典读音转成平假名；原文已有的平假名、片假名和 `～`、`＋`、`／` 等结构符号保留。
- 标题支持 `～（よ）うが／～（よ）うと` 到 `～ようが／～ようと` 的可选音展开，多形式保持原顺序和分隔关系。
- 标题和每条例句独立判断是否含汉字；无汉字时不调用 Sudachi，但正常生成 reading 字段。
- 未登录词、残留汉字、选定的多音字、古典表达、混合片假名与汉字 token、结构不一致、OCR 控制／替换字符、拉丁字母异常文本，以及 CJK 扩展区汉字无法可靠转换时，均生成阻断性审核问题，不静默猜测。
- reading 是用户可见的标准书写读音；没有加入音频生成、播放或 TTS 专用符号清理。

### 25.4 三种资料路径的实际接入

普通 PDF、XMind、扫描 PDF 都在 Dify 确定最终卡片字段后调用同一个 reading enrichment；之后才执行 Schema 1.1 校验和 SQLite 导入。扫描 PDF 的复核候选也经过相同 enrichment，扫描原页振假名没有被作为自动读音来源。

处理结果中的 reading 问题以 `reading:<问题代码>: <说明>` 写入 `review.issues`，带问题的卡片进入复核候选。候选导入和严格 JSON 导入都会把已有审核警告持久化成 SQLite 阻断问题，避免严格导入清空 reading 警告。

自动化测试已覆盖三种资料类型都会产出 reading；本分支没有重新运行真实 Dify、MinerU 或真实教材批次，因此不能把“真实三资料重新处理完成”写为已完成。

### 25.5 后台、版本历史与学习端 API

- 后台详情页已增加语法标题 reading 和每条日文例句 reading 的查看、编辑字段；无日文例句时显示空值并保存为 `null`。
- 保存 reading 会写入 `draft_payload` 并新增 `draft` 版本；审核完成和发布继续生成 `review_complete`、`publish` 版本。
- reading 缺失、字段关系非法或仍有阻断问题时，不能完成审核或发布；审核完成接口现在以 HTTP 409 返回可操作错误，不再产生 500。
- 学习端 `/api/learning/cards` 返回 Schema 1.1 卡片及 reading；每个旧发布 payload 必须通过 1.1 校验后才会出现在响应中。
- 没有编写旧数据库记录的复杂迁移工具；现有旧卡可以继续按导入批次删除后，用新链路重新处理。

### 25.6 测试与真实结果

最终验证在上述工作树、HEAD `09354bc` 上执行：

```powershell
.venv\Scripts\python.exe -m pytest -q
node --test frontend/tests/*.test.js
powershell -ExecutionPolicy Bypass -File tests/parse-file-pages.ps1
git diff --check
```

真实结果：

- Python：`104 passed, 1 warning, 3 subtests passed in 12.24s`。
- 前端 Node：`22 passed, 0 failed`。
- PowerShell 页面参数合同测试：`PASS`。
- `git diff --check`：退出码 0；仅显示 Windows 下 LF 将转换为 CRLF 的提示。
- 唯一 pytest warning 是既有的 Starlette/httpx TestClient 弃用提示，不是 reading 功能失败。
- 独立代码审查先发现 5 个发布边界问题；修复提交 `09354bc` 后复核确认全部关闭，结论为本次 reading 范围可合并。

测试覆盖包括：汉字转平假名、原平假名／片假名保留、结构符号、可选音展开、多形式顺序、多音字／古典表达／OCR／OOV／扩展汉字／异常拉丁文本复核、三资料路径 enrichment、Schema 1.0/1.1 合法与非法样例、后台编辑保存和版本历史、发布阻断、学习端返回 reading，以及旧无 reading JSON 和旧发布 payload 的隔离。

### 25.7 尚未完成与已知风险

尚未完成：

- 未重新处理真实普通 PDF、XMind 和扫描 PDF 批次，未对新 reading 做逐卡人工语言验收。
- 当前运行数据库中的旧测试卡后来已由管理员删除，不再需要迁移；新资料直接按 1.1 重新处理。
- 未实现音频生成、播放、小喇叭或 TTS 临时文本清理。
- 未在真实浏览器中进行新的交互截图验收；后台字段行为由 API、服务层和前端 Node 测试验证。

已知风险：

- 多音字和古典表达的保守规则列表不是日语语言学全集；未命中列表但语义依赖上下文的读音仍需要管理员在最终审核中确认。
- 含拉丁字母的日文文本目前保守地进入复核；合法产品名或缩写也需要人工确认。
- 既有扫描候选中，若 payload 保留不属于最终 Schema 的 `audit` 字段，补齐页码后仍可能因该字段无法发布。该问题在本分支审查中确认属于 reading 改动之前的既有边界，本分支未扩大范围修复，不能声称所有历史扫描候选均已验证可发布。

### 25.8 Reading 后台接入复核与任务版本隔离（2026-10-04）

用户已在后台删除此前上传的测试卡片，明确这些数据只用于早期测试，不需要迁移或补写 reading。后续验收直接使用新上传资料，并以 Schema 1.1 重新处理。

复核发现 Reading 已将最终卡片合同升级为 1.1，但后台资料处理任务的 `PIPELINE_VERSION` 仍为 `1.0`。由于任务指纹包含该版本号，如果继续沿用旧值，相同文件、页码范围和等级可能复用早期不含 reading 的成功任务。`feat/grammar-reading` 已将任务版本改为 `1.1-reading-v1`，并增加 API 回归断言。升级后旧 1.0 任务不会被自动复用；同一份原始文件仍可继续按新的页码范围建立独立任务。

Dify 职责复核结论：

- Dify 模型节点只负责从 Envelope 中提取 `grammar`、`example.ja` 等内容，不负责生成 reading；
- 标题和例句 reading 统一由本地 `omedetou_cards.reading` 与公共 `finalize_document` 生成，没有在后台和 Dify 导出层维护两套读音算法；
- 后台“资料解析”是管理员日常上传入口；`dify-local` 的独立导出脚本主要用于工作流调试、历史产物重导出和离线验收，不应再建设成第二套日常管理入口；
- Dify 服务中曾重复导入过一个工作流，交接记录尚未证明其已删除。正式测试时只使用当前能够输出 `candidate_json` 的既有兼容工作流及其 `app-` 密钥；重复或模型不兼容的工作流应删除或明确标记为停用，避免管理员误选。

因此，Dify 数据处理步骤本身没有多做；多出来的是一个历史重复导入的 Dify 工作流，以及面向调试的独立导出入口。两者不能替代后台自动处理链，也不应让模型重复生成 reading。

本次修改后的完整验证结果：Python `104 passed`（另有 3 个子测试通过和 1 个既有弃用 warning）、前端 Node `22 passed`、PowerShell MinerU 页码参数合同 `PASS`、`git diff --check` 无错误。

### 2026-10-04 资料上传结果摘要

资料上传工作域已完成 XMind 多课次选择和资料来源文档看板。相同逻辑资料的多个文件版本与导入批次归入同一标题；失败任务、未形成批次的空任务和没有有效记录的看板不展示，删除最后一个导入批次后看板同步消失，但原始文件和 SHA-256 来源记录仍按安全合同保留。

真实运行数据库核验只展示 `第三册第10课语法.pdf`：任务 3、批次 2、6 张卡、0 个问题／冲突。本次没有重新运行 MinerU、调用 Dify 或生成新卡片，也未进行逐卡人工内容核验。

验证结果：资料看板 Python `7 passed, 1 warning`；前端 Node `22 passed, 0 failed`；`git diff --check` 通过。此前该共享未提交工作树的完整 Python 回归仍有 3 项 Reading／处理管线环境或夹具失败，等待后台总控整合时重新验证。

当前状态：分支 `feat/local-admin-backend`，HEAD `f333801`，本次为**未提交工作树修改，尚未进入后台总控，等待后台总控整合**。

详细交接：`docs/backend/handoffs/source-upload.md`

### 2026-10-04 Dify 对接结果摘要

Dify 对接已修复普通 PDF 工作流在资料类型分流后断路、成功运行却返回空 `outputs` 的问题，并收紧候选 `review.status`，禁止模型输出最终态 `approved`。后台实际使用 `app-` 类型密钥调用应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`；其正式发布版本现为 `#3`，End 节点输出变量保持为 `candidate_json`。本次没有修改 pypdf、MinerU、Envelope、PDF 上传、reading、稳定 ID、扫描等级或教材页码逻辑。

真实资料验证使用 `ordinary_pdf`“第三册第10课语法”、任务编号 3。输入为 6 个块且 0 警告的 Envelope 1.1，最终得到 6 张正式卡、0 张复核候选、0 个问题、0 个冲突；Dify 模型调用用时 11.879 秒、4,832 tokens。产物保存在 `output/admin/generated/jobs/3/` 的 `intermediate.json`、`candidate.json`、`final.json`，首次非法候选另存为 `candidate-approved-regression.json`。尚未完成人工逐卡语言核验。

验证结果：Dify 工作流测试 29 项通过、3 个子测试通过；卡片合同和工作流合并回归 86 项通过、6 个子测试通过；`git diff --check` 通过。

当前状态：分支 `dify-local`，当前 HEAD `f72501d`；本次为未提交工作树修改，尚未进入后台总控，等待后台总控整合。共享交接和状态看板已写入 `feat/backend-coordination` 工作树，也仍为未提交工作树修改。

详细交接：`docs/backend/handoffs/dify-integration.md`

### 2026-10-04 移动端语法知识卡真实 API 接入摘要

移动端语法知识卡分支 `feat/mobile-grammar-card` 已将产品默认数据源从本地 Schema 1.0 快照改为正式相对路径 `GET /api/learning/cards`。请求集中在功能数据获取层，展示组件不直接发起请求，也没有写死后台地址。本机开发增加零第三方依赖的 Node 开发服务器：继续从原项目路径提供静态页面，并把 `/api/*` 转发到 `http://127.0.0.1:8766`；该地址只存在于开发代理配置中，不改变生产请求代码或接口结构。

学习端读取边界现在要求 Grammar Card Schema 1.1，标准化层保留 `content.reading` 和 `example.reading`，但页面只展示语法标题 Reading，不输出例句 Reading；`source` 和 `review` 同样保留但不在卡片正文显示。底层单一卡片的 `content.usages[]` 只在展示层展开，每张展示卡保留 `parent_id`、从 0 开始的 `usage_index` 和稳定展示卡 ID，不反向修改标准 JSON。加载中、合法空数据和请求失败已有功能内语义状态，真实接口失败时不会回退到模拟数据。

此前本文件“学习端真实 API 接入前确认”记录的 0 张发布卡是当时的真实历史状态；用户完成后台发布后，2026-10-04 再次实查已为 HTTP 200、Schema 1.1、14 张已发布卡片。通过开发代理打开 `http://127.0.0.1:4173/frontend/`，页面实际显示 `01 / 14`，标题 Reading、例句 Reading、方向键切换和切卡内容更新均已验证。当前联调仅限本机浏览器，没有修改后台 CORS、监听地址、防火墙或后台代码，也没有开展 iPhone 同 Wi-Fi 联调。

本轮没有改变移动端配色、原卡片结构方案或既有设计说明。根据后续用户反馈，页面继续采用 320–430 CSS px 自适应宽度和设备可视高度；语法标题改为始终单行，每个标题都计算可用宽度上限，短标题保持原字号，可能溢出的标题按字符数缩小。真实标题 `～(よ)うではないか` 和 `～う・ようと思う` 已加入右侧裁切回归。标题 Reading 缩小到与“变形”内容相同的 `0.77rem`，“变形”标题与内容改为顶部对齐，例句 Reading 不再输出。Reading 右侧新增小喇叭预留按钮，携带 Reading 但在公共音频方案落地前保持禁用，没有开始浏览器 TTS 或音频生成。

后续页面微调在日文例句句尾增加同款小喇叭预留按钮，按钮携带 `example.ja`，仍保持禁用且没有开始音频播放。接续标题与内容现统一为 `0.77rem`、`500` 字重和 `1.35` 行高，并按首行顶部对齐。旧实现会把 `/`、`／` 自动变成换行；该规则已移除，因为真实接续本身经常包含斜杠。现在仅实际换行符或字段字符串中的 `\n` 触发换行。

最新视觉反馈将例句小喇叭调整为与日文例句最后一行文字中线对齐。含义正文改为允许任意字符断行，不再为中文标点强制保留成组空间，以便优先排满当前行；这只改变排版，不截断或删除含义内容。

2026-10-05 移动端补充支持“注意”字段换行：后台传入的实际换行符或字面量 `\\n` 均由展示层渲染为换行，不把 `/` 或 `／` 当作换行标记。整张卡片原有前端手势保持不变：左滑进入下一张、右滑返回上一张、首尾循环，并在切卡后复位阅读位置；例文深绿色面板内部的左右滑动仍只切换“例文／注意”，不会冒泡触发整卡切换。完整移动端 Node 回归为 `60 passed, 0 failed`。

例文语法高亮的样式应由前端负责，但准确范围需要后台／正式 Schema 配合。推荐在 `example` 增加 `highlights[]`，每项包含 `kind: "grammar"`、Unicode code point 半开区间 `start`／`end` 和用于一致性校验的 `surface`。前端只负责按标注安全切分并渲染粉红色下划线；不应直接用语法标题猜测，因为 `～`、括号、接续占位和例句中的活用会造成漏标或误标。该建议仅记录于功能文档，当前没有自行修改 Schema 1.1 或后台。

功能状态和数据边界已写入 `docs/frontend/features/card-learning.md`；前端总控计划维护的架构、数据合同、设计系统和总状态公共文件在本分支核对时尚未建立，后续建立后还需再次对齐。

实现和文档目前位于 `D:\02日语\おめでどう\.worktrees\mobile-grammar-card`，尚未合并到 `main`，也未覆盖该工作树原有未提交内容。最新验证为移动端 Node 测试 `55 passed, 0 failed`；实时代理复查仍返回 Schema 1.1 和 14 张卡片。

### 2026-10-04 学习端真实 API 接入前确认

后台 `main@944a821` 的正式学习端入口仍为 `GET /api/learning/cards`，本机实际地址为 `http://127.0.0.1:8766/api/learning/cards`。接口返回完整 Grammar Card Schema 1.1 文档，只读取 SQLite 中未归档记录的 `published_payload`，逐张通过 1.1 校验后输出；草稿修改不会提前泄漏到学习端。多用法继续保存在单一卡片的 `content.usages[]`，由移动端决定是否展示为多张学习卡。

2026-10-04 实查 `main/data/admin/admin.sqlite3`：13 张 `PENDING_REVIEW`、2 张 `HAS_ISSUES`、0 张含正式发布快照，因此真实接口返回 HTTP 200、`schema_version: "1.1"` 和空 `cards: []`。接口当前没有分页、搜索、筛选、来源过滤、鉴权、CORS 或稳定业务错误模型。无已发布卡片不是接口错误，但会阻塞非空真实数据联调；需要先在后台完成至少一张 Schema 1.1 卡片的人工审核和发布。

当前后台绑定 `127.0.0.1:8766`，只能从本机访问。iPhone 同 Wi-Fi 联调需要改为 `--host 0.0.0.0`，允许 Windows 私有网络 TCP 8766 入站，并使用电脑局域网地址（本次检查为 `192.168.67.48`，可能变化）。如果移动前端从独立端口或域名加载，还必须增加受限 CORS 白名单或开发代理。

验证结果：学习端边界测试 7 项通过；Schema、Reading 和协作文档测试 24 项及 3 个子测试通过；前端 API 基础测试 1 项通过。准确合同已写入 `docs/backend/contracts/learning-api.md`。本轮没有修改移动端代码，也没有合并任何分支。

### 2026-10-06 移动端固定卡面切换与真机视口说明

根据最终反馈，整卡切换的外框动画、内容动画、动画状态和等待时间均已删除；手势完成后直接替换内容。左右方向、手势阈值、首尾循环和阅读位置复位均未改变，例文／注意面板自身的内部切换也不受影响。页面继续使用 `viewport-fit=cover`、`100svh` 和上下 `safe-area-inset`；手机浏览器底部工具栏属于浏览器界面，不是页面留白，进入正式 App/WebView 后视口会占用工具栏释放的高度，仅保留设备必要安全区。完整移动端 Node 回归为 `65 passed, 0 failed`。

## 后台分支协作入口

后台开发已拆分为后台总控、卡片审核、资料上传、资料解析、Dify 对接、Reading 审核和学习端接口七个工作域。该拆分只影响开发协作，用户仍使用同一个后台管理页面。

- 后台共同阅读入口：`docs/backend/README.md`
- 后台整合状态：`docs/backend/integration-status.md`
- Codex 分支提示词：`docs/backend/branch-prompts.md`
- 公共合同：`docs/backend/contracts/`
- 各职责详细交接：`docs/backend/handoffs/`

本文件继续保留全项目历史并供前端、移动端和其他分支阅读。详细后台记录以后进入 `docs/backend/handoffs/`；只有影响公共 JSON、学习端或其他项目分支的后台里程碑，才在本文件追加摘要。

### 2026-10-04 资料解析结果摘要

资料解析已修复普通 PDF 任务因后台启动环境找不到 `pdfinfo.exe` 而出现的 `[WinError 2]`。PDF 页数现在由项目 Python 依赖 `pypdf` 读取；页面重试能够进入 MinerU 并保存安全中间产物，任务阶段和页码合同未改变。

验证结果：完整 Python 94 项通过，另有 3 个子测试通过；页码合同测试 PASS；真实普通 PDF“第三册第10课语法”任务 3 共 2 个 PDF 页，MinerU 4.0.8 成功生成 6 块 Envelope 1.1。任务随后因 Dify 未输出 `candidate_json` 停止；该后续故障已由 Dify 对接工作域修复并另行记录。

当前状态：分支 `feat/local-admin-backend`，基线/HEAD `f333801`；当前为未提交工作树修改，尚未进入后台总控，等待后台总控整合。

详细交接：`docs/backend/handoffs/source-processing.md`

### 2026-10-04 例句语法高亮阶段摘要

`feat/example-grammar-highlights` 已将 Dify surface 候选、后台 UTF-16 唯一定位、Schema 1.2、人工编辑、数据库版本、发布阻断和学习 API 合同贯通；等待后台总控整合、正式 Dify 发布与移动端消费接入。

### 2026-10-05 例句语法高亮后台整合摘要

后台总控已审核 `feat/example-grammar-highlights@c02ddac`，补交一处既有 PowerShell 测试参数修复 `7c74661`，并通过 `3f4969b` 合入 `main`。正式合同现为 Schema 1.2：Dify 只输出 `grammar_matches[].surfaces`；后台生成 UTF-16 code unit 半开区间；分离语法以同一 group 的多个范围表示；旧 1.0/1.1 数据只补空高亮并产生人工复核阻断，不自动猜测。

合并后验证为 Python 190 项及 20 个子测试通过、后台 Node 26 项通过、9 个 PowerShell 合同和 MinerU 安装测试通过；后台 `/api/health` 实测为 `ok`，学习接口返回 Schema 1.2。现有数据库的旧发布快照均未冒充新格式，因此学习接口当前返回 0 张卡。

正式 Dify YAML 和三资料真实链路尚未完成：本机只剩停止的 `docker-desktop` WSL 数据发行版，Windows Docker Desktop 程序与 `docker.exe` 已不存在，`http://localhost/` 拒绝连接。需要先恢复 Docker Desktop 并确认原 Dify 数据可用，再导入发布新版 YAML并分别验证普通 PDF、XMind、扫描 PDF；完成前后台整合状态为 `merged_pending_external_validation`。

### 2026-10-04 Reading 审核结果摘要

Reading 审核已完成 Schema 1.1、本地 Sudachi 读音生成、语法标题与日文例句 reading 的后台展示和编辑、草稿版本历史，以及缺失 reading 时的审核完成和发布阻断。Dify 继续只负责正文提取，不重复生成 reading；旧 Schema 1.0 数据可以进入后台修订，但不能作为 1.1 正式发布。

验证结果：Python 104 项通过，另有 3 个子测试通过和 1 个既有弃用 warning；后台前端 Node 22 项通过；`git diff --check` 通过。本分支没有重新处理真实普通 PDF、XMind 或扫描 PDF，也没有完成逐卡语言人工核验。

当前状态：分支 `feat/grammar-reading`，已提交实现至 `09354bc`；任务管线版本 `1.1-reading-v1` 及其测试仍为未提交工作树修改，状态为 `ready_for_integration`，等待后台总控整合。

详细交接：`docs/backend/handoffs/reading-review.md`

### 2026-10-04 后台功能代码总整合摘要

后台总控已将资料上传、资料解析、Dify 对接和 Reading 审核的代码整合到 `main`。整合以 `dify-local` 为汇总载体：先保存资料上传／解析提交 `5fcca43`、Reading 收尾提交 `a20ecdf` 和 Dify 收尾提交 `b362aad`，再依次形成合并提交 `23be2b7`、`b4a96aa`，最终由 `67dc4c6` 合入 `main`。

冲突处理保留了双方功能：XMind 可按课次选择并为每课建立任务；PDF 页数使用项目内的 `pypdf`；Dify 工作流继续输出 `candidate_json`；语法标题和例句 reading 在后台可展示、编辑，并参与审核完成与发布校验。依赖锁文件已按合并后的 `pyproject.toml` 重新生成。

最终在 `main` 验证：Python `159 passed`，另有 6 个子测试通过；后台前端 Node `23 passed`；`git diff --check` 通过。测试未调用新的真实 Dify 模型任务，也不代表知识卡片内容已经完成人工语言核验。

### 2026-10-04 后台 Reading 页面运行实例修复

代码整合后，8766 端口仍由旧 `local-admin-backend` 工作区启动。浏览器取得的旧 `app.js` 没有 reading 表单，且新上传的 XMind 卡片仍按旧 Schema 保存，因此页面看不到“语法 reading”和“例句 reading”。`main` 源码本身已经包含这两个字段，问题出在运行实例而非页面实现。

已停止旧实例，将其 `data/admin` 数据库、上传文件、加密 Dify 配置以及 `output/admin` 产物复制到 `main`；旧工作区中的原文件继续保留作为备份。后台现在从 `main/src` 启动并继续使用迁移后的数据库。旧 Schema 卡片会显示空 reading 字段并进入人工复核；重新处理的新资料会由本地 Reading 流程生成读音。

为避免后台环境覆盖 MinerU，项目保留根目录 `.venv` 作为 MinerU 4.0.8 环境，后台改用独立的 `.venv-admin`。README 和后台操作说明已改成从项目主目录、使用 `--app-dir src` 启动，不再引用任何功能工作区。

### 2026-10-04 Dify XMind 候选合同增量摘要

Dify 对接发现并修复 XMind 候选偶发把 `extraction_method` 同时写入 `source` 和 `review` 的问题。候选合同没有放宽：该字段仍只能存在于 `review`；提示词已明确归属，候选解析边界只清除 `review` 以外的重复非法同名字段。没有修改 XMind 解析、Envelope、上传、reading、稳定 ID、扫描等级或教材页码逻辑。

真实验证使用 XMind“综合2 1 第一课”、任务 5 的原 Envelope。正式 Dify 应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428` 已发布版本 `#4`，密钥类型 `app-`，End 输出仍为 `candidate_json`。回归成功输出 9 张候选卡，9 个 `review.extraction_method` 均为 `xmind_direct`，`source` 中错误字段为 0；运行耗时 73.216 秒、25,640 tokens。尚未在主后台完成最终导入，也未逐卡人工核验。

验证结果：定向测试 13 项通过、6 个子测试通过；卡片与工作流回归 89 项通过、9 个子测试通过；项目 `tests/` 完整回归 157 项通过、9 个子测试通过。裸 `pytest -q` 会误收集 `runtime/dify/` 的上游测试并因缺少其开发依赖产生 118 个收集错误，因此正式项目测试命令为 `pytest tests -q`。

当前状态：此前 Dify 代码已通过 `67dc4c6` 整合到 `main`；本次增量位于 `dify-local`，HEAD `b4a96aa`，为未提交工作树修改，状态 `ready_for_integration`，等待后台总控再次整合并重启主后台。

详细交接：`docs/backend/handoffs/dify-integration.md`

### 2026-10-04 Dify 普通 PDF 候选／最终边界增量摘要

Dify 对接已修复普通 PDF 候选因 `source.display: null` 和待审核卡 `meaning: null` 导致整批 Schema 校验失败的问题。提示词现在区分必填与可空文本；候选边界只接受已标记 `needs_review` 且带 issue 的空 meaning，最终卡合同仍保持严格，空 display 则复用共享来源规则重建。没有修改 PDF 解析、MinerU、Envelope、上传、reading、稳定 ID、扫描等级或教材页码逻辑。

真实验证使用任务 8“【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】”的原 ordinary PDF Envelope。正式 Dify 工作流已发布 `#5`（应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`、`app-` 密钥、End 输出 `candidate_json`），输出 9 张候选、0 个空 display、1 个合规待审核空 meaning；运行成功，耗时 67.925 秒、22,066 tokens。离线最终边界得到 8 张最终卡和 1 张复核候选；尚未在主后台导入，也未完成人工逐卡语言核验。

验证结果：测试先行修复后定向测试 17 项通过、9 个子测试通过；项目 `tests/` 完整回归 161 项通过、12 个子测试通过。当前分支 `dify-local`，HEAD `b4a96aa`；代码与共享文档均为未提交工作树修改，状态 `ready_for_integration`，等待后台总控整合、重启并重试任务 8。

详细交接：`docs/backend/handoffs/dify-integration.md`

### 2026-10-04 Dify 普通 PDF 重复用法增量摘要

Dify 对接已修复普通 PDF 把同一语法的多条例句拆成多个重复 usage 的问题。提示词现在明确只有不同含义才能生成多个 usage；候选清理会把含义、接续、搭配和注意完全相同、仅例句不同的 usage 合并，并按原顺序保留日中例句。另增加窄范围裸英文双引号修复，避免模型生成不可解析的 `candidate_json`。没有修改 PDF 解析、MinerU、Envelope、上传、reading、稳定 ID、扫描等级或教材页码逻辑。

真实验证使用任务 7“第三册第10课语法”的原 ordinary PDF Envelope。正式工作流 `#7`（应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`、`app-` 密钥、End 输出 `candidate_json`）输出 6 张卡、6 个 usages、0 个重复用法；“〜たことになる”只保留一个 usage，两组日中例句完整保留。Dify 运行 30.058 秒、9,587 tokens。尚未在主后台重试导入，也未逐卡人工核验。

验证结果：定向测试 20 项通过、9 个子测试通过；项目 `tests/` 完整回归 164 项通过、12 个子测试通过。当前分支 `dify-local`，HEAD `b4a96aa`；代码与交接为未提交工作树修改，状态 `ready_for_integration`，等待后台总控合入、重启并重试任务 7。

详细交接：`docs/backend/handoffs/dify-integration.md`

### 2026-10-05 Dify 普通 PDF 单例句修复摘要

Dify 对接已修正普通 PDF 在一个用法中同时保留两组例句的问题。普通 PDF 提示词现在要求每个 usage 只保留第一组日文例句和对应中文翻译；候选清理也会截断已拼接的后续例句，并去除后续例句的高亮候选。XMind 和扫描 PDF 的既有候选清理行为不变，Schema、数据库和后台页面均未修改。

验证结果：定向测试 26 项及 12 个子测试通过；完整 Python 回归 192 项及 20 个子测试通过；后台前端 Node 26 项通过。本次没有重跑真实 PDF、MinerU 或 Dify，没有新任务、模型 token 或人工逐卡核验结果；旧 SQLite 卡片需在整合、发布工作流后重试或重新处理才会更新。

当前状态：分支 `dify-local`，代码提交 `8a37a45`；状态 `ready_for_integration`，等待后台总控合并、发布新 Dify DSL 并完成真实普通 PDF 回归。

详细交接：`docs/backend/handoffs/dify-integration.md`

### 2026-10-05 Dify 普通 PDF 单例句后台整合结果

后台总控已把 `8a37a45`、`e54ef97` 整合到 `main`，正式 Dify 工作流发布为 **#9**。主后台重启后，用“第三册第10课语法”建立新任务 15：Schema 1.2、6 张卡、6 个 usages、0 问题、0 冲突；Dify Success，34.748 秒、10,435 tokens。最终 JSON 的 6/6 usage 中，日文例句、reading 和中文翻译均只保留第一组，高亮 surface 全部属于保留例句。旧 SQLite 草稿与发布快照不会自动改写，既有卡片仍需重新处理或人工调整；真实语言内容仍由用户逐卡验收。

### 2026-10-05 卡片审核独立编辑结果摘要

卡片审核已取消同一详情中各知识卡片的语法标题、语法 reading 和变体联动。管理员可把第二张单独改为 `～得ない`；保存时后台按这三项自动拆成独立卡片，未改变 Schema 1.2、Dify 或学习端发布合同。原卡已发布快照继续保留，新卡需单独审核和发布，数据库不需要迁移。

验证结果：独立审查修复后，定向卡片 API 与版本测试 28 项通过；完整 Python 200 项及 20 个子测试通过；后台前端 26 项通过；`git diff --check` 通过。本次未运行真实 PDF、MinerU、Dify 或真实数据库浏览器冒烟，也未新增任务和人工语言核验结果。

当前状态：基线 `main@cfed3d0`，分支 `feat/card-usage-splitting`，实现提交 `c8d1503`、审查修复 `af3e848`；状态为 `ready_for_integration`，等待后台总控整合，尚未进入主分支。

后台总控整合结果：该分支已合入 `main`。合并后 Python 200 项及 20 个子测试、后台 Node 26 项通过；隔离浏览器使用 Schema 1.2 双用法卡，把第二项改为 `～得ない`／`～えない` 后成功拆成独立卡片，来源正确继承且新卡未自动进入学习 API。正式数据库没有被测试写入；实际知识内容仍由用户逐卡审核并分别发布。

详细交接：`docs/backend/handoffs/card-review.md`

### 2026-10-26 接续练习知识卡底部按钮移除

- 功能／页面：接续练习中的当前错题知识卡和上一题知识卡复习页；直接在本地 `main` 的现有未提交接续练习改动上调整，开始 HEAD `5ac8019b3921fea37fba5a0b258946f003e71858`。
- 修改范围：`frontend/app.js`、`frontend/tests/connection-learning.test.js`、`docs/frontend/features/connection-practice.md` 和本交接文档；未修改知识卡 Schema、正式 API、学习记录或奖励规则。
- 已实现：移除复习知识卡底部的“继续练习／下一题”按钮；左上角箭头在当前错题复习时执行 `resume-connection`，在历史卡复习时执行 `continue-current-connection`，均返回当前题而不退出练习。
- 测试：先增加两条真实流程断言并确认因顶部仍是 `exit` 且底部按钮仍存在而失败；实现后 `node --test tests/connection-learning.test.js` 为 `17 passed, 0 failed`，完整前端 `node --test tests/*.test.js` 为 `447 passed, 0 failed`。
- 浏览器验收：从正式产品学习首页进入 N2 接续练习，先答错“～がきっかけで”再答对进入知识卡；确认底部按钮消失，左上角显示“返回当前题”，点击后回到原题，控制台 `0 error / 0 warning`。
- 状态：已实现、已自动测试、已浏览器验收；本次差异尚未单独提交，因为 `frontend/app.js`、接续练习测试及相关文档原本已有同一功能正在进行的未提交修改；未发布，375px／390px／430px 和 iPhone Safari 真机未重复验收。

### 2026-10-26 知识卡片叠层装饰移除

- 功能／页面：学习端知识卡片；直接在本地 `main` 修改；收尾验证基于 HEAD `ff2f567e621df86e3a1730845dcaa84730e5bb18`。
- 修改文件：`frontend/components/page-shell.js`、`frontend/tests/page-shell.test.js`、`docs/frontend/features/card-learning.md` 和本交接文档。
- 已实现：移除主卡片后方两张纯装饰 `.stack-card` 节点，因此卡片顶部、右侧和底部不再露出粉色／灰绿色装饰边；保留主卡片尺寸、内部滚动、左右切卡、退出和进度结构。
- 数据合同／正式 API：未改变；继续使用正式学习卡片接口与既有等级、学习进度逻辑。
- 测试：先新增页面结构回归并确认因仍存在 `.stack-card` 而失败；实现后 `node --test tests/page-shell.test.js tests/layout-contract.test.js` 为 `26 passed, 0 failed`。仅应用本次代码与测试差异的临时干净工作树执行 `node --test tests/*.test.js` 为 `438 passed, 0 failed`。当前主工作区同一命令为 `435 passed, 4 failed`，失败均来自未提交的接续练习工作：`connection completion reports first answer false` 两种认证分支及 `wrong connection answer retries its original result` 两种收尾分支，不属于本次回归，未擅自修改。
- 浏览器验收：从 `http://127.0.0.1:4173/frontend/?v=remove-card-stack#/learning` 进入知识卡片，确认三处装饰露边消失；尚未重复 iPhone Safari 真机验收。
- 状态：已设计、已实现、已完成专项／隔离完整自动测试和本机浏览器视觉验收；实现提交 `10669b7`，已直接提交到本地 `main`；未发布。

### 2026-10-23 个人中心与账号已合入 main

经用户明确授权，`feat/personal-center` 已合入本地 `main`，整合提交为 `7481ae91512d38ef9f8d9fe1f187ac708289aa9c`，保留同时期主线拼图改版及卡片编辑器成果。已包含邮箱账号、单会话认证、账号数据库/API、学习数据归属、个人中心主页与设置、安全及注销流程、本地后台用户管理；拼图新增日统计绑定当前账号，修复预览资源白名单对新拼图模块的阻断。

该干净整合提交验证为前端438项、Python568项及20个子测试全部通过。主工作区原有接续练习、卡片审核说明等未提交修改独立保留，不纳入本次功能提交；临时保管备份位于 `.tmp/personal-center-merge-20261023/`。功能分支、工作树及验收证据保留。状态为已提交、已合并，未发布、未部署；真实数据库未迁移，生产邮件、真机/辅助技术及删除运营验收仍待完成。当前细节以 `docs/frontend/features/personal-center.md`、`docs/backend/handoffs/account-management.md` 和各整合看板的最新记录为准。

原未提交内容恢复时的两处接续冲突已协调，修改仍保持未提交。当前叠加WIP的前端435项通过、4项旧接续测试与先答对才继续的新交互不一致，未改写或提交相关测试；冲突协调临时专项6项通过。该待办归属接续练习WIP，不能宣称当前脏工作区完整测试通过，也不影响上方已提交干净整合版本的验证结论。原始补丁与autostash保留以便追溯。

同日根据验收反馈补充：后台例句高亮现在以管理员手填的 UTF-16 起点／终点为唯一标准，原文片段自动派生且只读，旧 surface 错误不再阻止上方划线；分组提示与有效范围预览分离。前端完整测试 `219 passed, 0 failed`。仍在 `fix/card-editor-ux-fixes` 分支等待 8777 验收，未合入 `main`。

同日用户完成 8777 验收并明确授权合并，`fix/card-editor-ux-fixes@fb0a07a` 已快进进入本地 `main`，状态更新为 `integrated`。整合后完整前端 `220 passed, 0 failed`，完整 Python `368 passed, 20 subtests passed`。主工作树原有未提交修改均已保留；正式 8766 需重启或确认加载静态版本 `2026-10-23-card-editor-ux-3`。

### 2026-10-06 学习首页三功能与含义练习整合摘要

工作树 `D:\02日语\おめでどう\.worktrees\app-learning-shell`、分支 `feat/app-learning-shell` 已把 `main@c07215d` 的含义练习基线整合到 App 外壳；阶段提交为 `3833cde`。当前状态：已设计、已实现、已测试、已提交；尚未合并回 `main`，尚未发布。

学习首页现使用五只羊选择并持久化 N1–N5，功能区采用左一右二：左侧高按钮进入知识卡片，右侧上下进入含义练习与接续练习。学习页底栏使用半透明虚化背景融合乡野画面，切换其他页面后仍保持约 50px 的稳定高度。接续练习仅为明确占位，不代表功能已实现。

含义练习复用公共等级与卡片请求缓存，进入后直接使用已选等级，不再出现第二次等级选择；退出返回学习首页且等级保留。为避免可复用模块导入时抢占 App 根节点，独立 HTML 的自动挂载已拆到 `meaning-practice-entry.js`。数据合同未改变：仍只读取相对路径 `GET /api/learning/cards` 的 Schema 1.2 已发布数据，没有修改后台、数据库、Dify、Schema 或发布规则。

验证命令 `node --test frontend/tests/*.test.js`：146 项通过、0 项失败；`git diff --check` 通过。浏览器实测 N2 直接进入 5 题含义练习、无等级选择、退出后 N2 保留、接续占位可达；学习页底栏计算高度 49.6px、背景虚化为 `blur(14px)`，非学习页高度同为 49.6px。人工 iPhone Safari 与 375/390/430px 多尺寸验收尚未记录。下游依赖仍包括接续练习规则、音频方案、奖励与学习记录。

### 2026-10-06 App 学习外壳阶段摘要

App 公共学习外壳已在工作树 `D:\02日语\おめでどう\.worktrees\app-learning-shell`、分支 `feat/app-learning-shell` 实现，设计提交为 `16dce8f`，计划提交为 `4ef25ff`，实现提交为 `425ecef`。当前状态为：已设计、已实现、已自动测试、已提交；尚未合并、尚未发布，移动端人工验收尚未记录。

实际完成三项底部导航、默认学习首页、N1–N5 共享等级、首次默认 N3、本地记忆、公共占位页和 Hash 路由；知识卡片按共享等级的 `source.level` 筛选，进入后隐藏底部导航，左上角退出返回学习首页，并保留既有滑动、内部例句／注意切换和阅读位置复位。接口失败提供显式重试。

数据合同未改变：继续只请求相对路径 `GET /api/learning/cards`，只接受 Grammar Card Schema 1.2 和已发布卡片；未修改 Schema、后台、数据库、Dify 或发布规则。多用法仍只在 App 标准化层展开，审核字段不进入学习页面。

自动验证命令 `node --test frontend/tests/*.test.js`，结果为 103 项通过、0 项失败。本机浏览器冒烟已验证默认 N3、切换 N2、加载 5 张 N2 卡、沉浸页隐藏底部导航、退出返回和刷新后保留 N2，控制台无警告或错误。尚未完成 375px、390px、430px 和 iPhone Safari 的人工验收，因此不能写为视觉验收完成。含义练习、拼图奖励、“我的”、音频和长期学习记录仍未实现；下游功能必须复用公共路由、唯一等级状态、API 获取层和视觉令牌。
### 2026-10-07 接续练习生产线摘要

独立分支 `feat/connection-exercise-backend` 新增 usage 级接续练习生产线：候选选择、独立 Dify 工作流、本地形态与 Schema 校验、人工审核、不可变版本和发布快照、来源变化自动下线，以及 `GET /api/learning/connection-exercises`。知识卡 Schema 1.2 不变；新数据使用 Connection Exercise Schema 1.0 和数据库迁移 0005。

当前状态为 `ready_for_integration`，正式 Dify 应用和真实数据库浏览器冒烟仍需总控环境完成。详细合同、迁移、部署、五类语言样本与整合要求见 `docs/backend/handoffs/connection-exercises.md`。

### 2026-10-08 学习端接续练习与预生成音频整合摘要

工作树 `D:\02日语\おめでどう\.worktrees\app-learning-shell`、分支 `feat/app-learning-shell` 已取得 `main@715efa8` 的接续练习生产线和预生成音频能力，功能提交为 `9a83a0e`，并于 2026-10-08 通过合并提交 `8abd02f` 合回 `main`。当前阶段为已设计、已实现、已测试、已提交、已合并；尚未发布。

学习端保留公共 App 外壳和 N1–N5 唯一范围状态。`#/learning/connection-practice` 已由占位改为最小答题闭环，读取 `GET /api/learning/connection-exercises` 的 Connection Exercise 1.0 已发布快照，并以 `source.card_id` 关联 `GET /api/learning/cards` 展示卡的 `parent_id` 和 `source.level`。当前 Schema 不含等级，无法关联的练习不会进入任何等级；未改变后台 Schema 或发布规则。

知识卡及练习详情统一消费后台投影的标题／例句已发布 MP3，并由 App 级播放器保证单实例播放、切卡／切面板／离开路由停止。前端不生成 TTS。接续练习页面仅完成数据、路由和交互骨架，具体视觉尚未定稿；学习记录、错题、奖励与真机 iPhone Safari 验收仍未完成。

验证证据：前端 `node --test` 全量 170 项通过、0 项失败；后台定向 `pytest` 8 项通过，存在 1 条 `httpx`／Starlette 上游弃用警告。浏览器实测 N2 接续练习在正式接口空列表时显示对应等级空状态并可返回；随后进入知识卡仍加载 5 张 N2 卡。当前本机接口有 9 张已发布卡片、0 条接续练习、0 个标题或例句已发布音频，因此真实答题和真实播放没有伪报为浏览器验收完成，分别由自动测试覆盖。人工设备为桌面内置浏览器；iPhone Safari 尚未验收。

### 2026-10-06 语法含义四选一练习实施摘要

`feat/grammar-meaning-practice` 已从 `main@1481b5a` 实现独立的语法含义四选一练习。正式页面固定展示 N1–N5，但只消费 `GET /api/learning/cards` 的 Schema 1.2 已发布数据，不用模拟卡掩盖空等级或接口失败。

实现把等级筛选、`card_id + usage_index` 题目标识、同等级优先及跨等级补足的唯一干扰项、不可变答题状态机和页面渲染分离。首次答对直接推进；前三次答错留在原题；曾错后答对或第四次作答都会进入完整知识卡；复习页直接复用现有 `renderGrammarCard()`，点击“继续练习这个语法”后返回同题、重置次数并重排选项。会话只保存在页面内存，没有修改 Schema、数据库或后台接口。

独立入口为 `/frontend/meaning-practice.html`。真实 API 验收时共有 6 张卡，2 张 N2、4 张等级为空。浏览器使用这些正式发布文本验证了错后答对进入知识卡、同题重答、选项重排、复习后完成、整轮完成及第四次错误强制复习；随后自审发现空等级卡不能作为“其他等级”干扰项，已补回归测试并收紧过滤。按最终严格合同，当前 N2 的 2 张卡会因全库合法等级唯一含义不足而全部跳过，因此真实非空端到端验收仍受数据量阻塞；页面会显示稳定的内容不足状态。

最终验证为前端 Node `123 passed, 0 failed`，项目 Python `200 passed, 20 subtests passed`，`git diff --check` 无错误。

后续验收反馈调整了答题反馈：移除“这个语法是什么意思？”和答错后的独立文字提示；答错时仅当前选项胶囊显示选中态及 `×`，下一次选择会清除旧标记；答对时当前胶囊显示选中态及 `√`，短暂停留后继续原有自动推进或复习流程。该调整不改变次数、第四次强制复习或完成判定。

随后按验收意见补充学习提示与历史回看：第一次答错起，在语法和下移后的四个选项之间展示当前用法的正式日文例句；reading 右侧增加禁用态小喇叭占位，等待后续语音模态。顶部改为左侧退出图标及已完成进度、右侧最近完成的语法标题；标题可打开复用的完整知识卡，底部“继续练习”原样返回当前题，不修改题目状态或选项顺序。首题尚无历史时显示禁用的“暂无上一题”。浏览器以 5 张 N2 验收映射验证了错题提示、`1 / 5` 进度、上一题知识卡和无损返回；该映射不写入正式数据。

本轮最终回归为前端 Node `127 passed, 0 failed`、项目 Python `200 passed, 20 subtests passed`，`git diff --check` 无错误。

详细实现、测试和真实验收记录见 `docs/frontend/features/grammar-meaning-practice.md`。尚未完成的范围包括公共 App 导航和共享等级状态、高保真练习视觉、奖励卡、长期学习记录、错题本、账户和跨设备同步。

### 2026-10-07 后台 Reading／例句高亮缓存修复

后台正式数据库中的 reading 与 Schema 1.2 高亮数据均未丢失；页面缺字段的根因是浏览器继续使用无版本号的旧静态组件。现已给后台静态资源加入统一版本参数，并让首页返回 `Cache-Control: no-store`。真实卡页面已确认展示语法 reading、例句 reading、高亮预览及 UTF-16 高亮编辑字段；完整 Python 回归为 `202 passed, 20 subtests passed`。本次未修改卡片数据、发布快照、Schema、Dify 或资料解析结果。详细记录见 `docs/backend/handoffs/card-review.md`。

### 2026-10-05 卡片独立编辑运行实例修复

卡片独立编辑代码已经整合到 `main`，但 8766 端口仍由整合前启动的旧后台进程提供静态文件，导致浏览器继续加载带字段联动的旧 `app.js`。已停止旧进程并从主目录使用 `.venv-admin` 重新启动后台。

现场验证：后台健康检查返回 `ok`；实时脚本已不含 `data-shared-field`、已包含 `/split-draft`，OpenAPI 已加载拆分保存端点。本次没有修改数据库、Dify、解析逻辑或公共合同；旧浏览器标签需要强制刷新后再编辑第二张卡片。

详细交接：`docs/backend/handoffs/card-review.md`

### 2026-10-07 本地开源 TTS／预制音频设计状态

本地开源 TTS 工作域已完成首轮架构确认，基于 `main@c07215d` 建立独立分支 `feat/local-tts-evaluation`。目标是以日语发音准确和地道为最高优先级，使用本地开源模型预先生成语法标题与日文例句音频；模型评估通过前不修改 Grammar Card Schema、SQLite、学习 API 或前端播放器，也不删除现有设备 TTS。

已用统一文本完成两轮本地盲听，用户于 2026-10-07 选定 AivisSpeech Engine 1.2.0 的“にせ / Normal”男声（第二轮候选 B，ACML 1.0）。标题仍以 `content.reading` 为来源，合成前由独立适配层处理 `～`、`+`、`／` 等结构符号，不回写原始 Reading；例句以 `example.ja` 合成。设计与评估记录见 `docs/tts/design.md`、`docs/tts/model-evaluation.md`；实施计划见 `docs/superpowers/plans/2026-10-07-local-open-source-tts.md`。当前只完成声音选型与可复现评估工具，尚未修改 Grammar Card Schema、SQLite、学习 API 或前端播放器，也尚未批量生成正式音频。

### 2026-10-08 本地预制音频实施摘要

`feat/audio-management` 已实现卡片发布后建立待生成资产、AivisSpeech 串行生成与重试、ffmpeg 转码、后台试听审核／发布／回滚、学习 API 已发布音频投影，以及学习端单实例播放器。标题来源仍为 `content.reading` 并在独立层处理结构符号，例句来源为 `example.ja`；Schema 1.2 和卡片发布快照不存音频 URL。当前状态仅为 `ready_for_integration`，尚未合并 `main`；真实引擎批量生成、逐条发音审核和 iPhone Safari 验收仍需后台总控执行。

2026-10-08 后台音频页进一步改为整卡工作流：行内不再提供驳回、通过或发布，卡片顶部可从 AivisSpeech 已安装声音中选择并重新生成整卡，随后统一整卡通过和发布；状态不完整时事务整体拒绝，不产生部分发布。真实 Engine 1.2.0 与 FFmpeg 9.0.2 已在隔离运行库生成 3 条音频，当前失败为 0；功能分支仍为 `ready_for_integration`。

旧数据库兼容已补齐：服务启动时会幂等扫描既有已发布卡片并补建缺失的待生成音频资产，不要求重新发布卡片。独立运行副本实测 6 张已发布卡补建为 12 条资产；AivisSpeech 当时未启动，因此没有生成正式音频。

2026-10-08 音频后台按实际使用流程进一步收敛：待生成分类只显示真正待生成的卡片，支持勾选、全选、生成所选和一键生成全部；任务信息移至右侧面板，移除 ID／批次筛选及“已过期”展示。换声音或修改文本重新生成时会删除被替换的未发布记录与文件；已发布旧音频在新版本发布成功后删除，不再提供历史回滚。状态仍为 `ready_for_integration`，尚未合并 `main`。

用户已于 2026-10-08 完成本地后台验收，确认上述精简后的音频生成与管理流程可用，并明确授权合并到 `main`。验收时 AivisSpeech 正常连接，旧过期／归档音频已清理；合并前功能提交为 `eacdef9`，完整回归为 Python 243 项及 20 个子测试、前端 Node 137 项通过。最终 `integrated` 状态以主分支合并后回归、迁移和 8766 主后台重启结果为准。

后台总控已于 2026-10-08 通过 `cedefd2` 将本地预制音频管理合并到 `main`。整合同时保留了接续练习生产线及既有 Reading／高亮缓存修复；为避免两个功能都占用迁移编号 `0005`，音频迁移顺延为 `0006_audio_assets.py`。合并态完整回归为 Python 314 项及 20 个子测试、前端 Node 141 项通过。音频管理正式状态更新为 `integrated`。

正式主后台随后完成重启和迁移：SQLite 当前 Alembic 版本为 `0006`，音频三表已建立；AivisSpeech 健康检查通过并返回 3 个审核声音，12 条正式卡片音频处于待生成，接续练习接口仍正常。后台入口继续为 `http://127.0.0.1:8766/#/audio`。

### 2026-10-08 拼图奖励与学习日设计阶段

拼图奖励工作域已在独立工作树 `D:\02日语\おめでどう\.worktrees\puzzle-rewards`、分支 `feat/puzzle-rewards` 上完成正式架构设计，设计基线为 `main@715efa8`。设计文档：`docs/superpowers/specs/2026-10-08-puzzle-rewards-design.md`。

已确认规则：含义练习和接续练习按用户、练习类型及 N1–N5 等级保存可跨天轮次；北京时间当天累计完成 30 道有效题记为学习日；完成任一等级的一整轮练习时检查奖励；所有等级和两种练习共用每日一块上限。月度拼图固定 `5 × 5`，从尚未获得的块中随机发放，当月 25 块集齐后停止发放。获得拼图日使用实圈并自动视为学习日，普通学习日使用细圈。

后台将在侧边导航新增独立“拼图”栏目，提供指定月份的图片上传、正方形裁剪、5×5 切分、稳定凹凸边生成、双模式预览、草稿和发布；学习端当前月显示真实凹凸边，历史月显示规则缺块图，并在图片上融合月历。用户提供的正方形风车麦田图将作为首期本地人工验收素材，原文件尚未复制或提交。

本阶段状态仅为 `designed`：尚未建立数据库迁移、练习进度持久化、图片工具、奖励 API 或学习端正式页面；未执行数据库迁移，未修改 Grammar Card Schema 1.2，未合并到 `main`，也未发布。此后 `main@f3f3f24` 已通过 `8abd02f` 合入 App 公共导航与共享范围，拼图分支已同步该基线；学习端实现应直接替换现有 `#/rewards` 占位页。

### 2026-10-08 拼图奖励、学习日与后台图片工具实施摘要

工作树 `D:\02日语\おめでどう\.worktrees\puzzle-rewards`、分支 `feat/puzzle-rewards` 已基于包含 App 外壳的 `main@f3f3f24` 实施拼图奖励。阶段提交依次为 `20d5154`（数据层）、`108b786`（图片生成）、`5c289c7`（练习进度）、`1c4e082`（奖励判定）、`759834a`（后台拼图栏目）、`68b2303`（学习 API）、`493164e`（学习端拼图页）、`d2ee0bc`（两种练习接入）。当前状态为已设计、已实现、分阶段自动测试、已提交；尚未合并、尚未发布。

数据库迁移 `0007_puzzle_rewards` 新增本地学习用户、冻结练习轮次及题目、学习日、月度拼图与不可变版本、25 块清单、用户月份进度和奖励记录。含义／接续练习按类型和 N1–N5 分开续做，但共享北京时间自然日的 30 题学习日统计、每日一块上限和每月 25 块上限；重复题目完成、整轮完成及响应丢失重试不会重复发放。月份未发布时结果固定为 `month_unavailable`，不会在之后补发；获得奖励日写为学习日。

后台新增顶级“拼图”栏目和管理 API，支持按月份上传 PNG/JPEG/WebP、像素／路径校验、EXIF 方向处理、方形裁剪、原子生成 1000px 主图、缩略图、25 个 WebP 区域及互补凹凸边清单、预览、发布锁定、停用和发放记录。用户提供的 `d32424c4-4763-4753-9538-f82a363fa45a.png` 已在忽略的测试目录完成真实生成：原图 1254×1254，生成 1000×1000 主图和 25 块；原文件未修改、未复制进 Git。

### 2026-10-08 拼图素材与月份配置拆分

根据后台人工验收，拼图管理改为明确的两步流程：顶部入口只上传图片到可复用素材库，不要求名称或月份，也不会创建拼图月份；管理员在下方选择一张素材后，才配置拼图名称和生效月份，并生成 5×5 共 25 块。新增迁移 `0008_puzzle_assets`，让已运行过 `0007` 的验收数据库可无损升级并保留已有月份拼图。已实现、已完成定向自动测试；仍在 `feat/puzzle-rewards` 工作树，尚未合并、尚未发布。

后台后续人工验收将两步界面收拢为一张统一列表：上传入口仍只保存素材，但新素材会直接成为列表行；名称、月份、生成、发布、替换图片和发放摘要都在该行完成，不再显示独立素材选择区、配置区、月份卡区或底部发放表。未来月份允许改名、换月和换图；当月允许改名、换图但禁止换月；历史月份完全锁定。换图复用原拼图版本 ID 和稳定的 `r1c1` 至 `r5c5` 位置，只更新图像资源，不改变用户已有奖励记录。

同日第二轮人工验收将统一列表改为带单一表头的管理表格，字段为图片、名称、生效月份、是否发布、发放记录和操作；各行不再重复字段标题，替换图片按钮移到缩略图下方。未配置素材和未来月份可在确认后删除；当月和历史月份禁止删除，以保护已领取拼图和打卡记录。完整回归为 Python 346 项及 20 个子测试、Node 177 项通过。

同日第三轮人工验收移除无实际管理用途的“发放记录”列；图片下方只保留替换文件选择，名称、月份和待替换图片由右侧同一个“保存”动作提交。未来月份支持发布后取消发布并可再次发布；当月禁止取消发布。删除不再依赖浏览器弹窗，改为同一按钮行内二次确认，接口错误会直接显示在该行；所有操作按钮保持单行排列。

随后真实验收发现保存、取消发布和删除均返回 500。服务日志确认根因是本机精简 Windows Python 不含 IANA `tzdata`，`ZoneInfo("Asia/Shanghai")` 在月份权限判断阶段抛错，测试中的固定月份注入此前掩盖了该运行环境差异。月份判断已改为不依赖外部数据库的固定 UTC+8 时区，并新增“系统无时区数据库”回归测试；修复后完整回归为 Python 348 项及 20 个子测试、Node 178 项通过。

后续真实验收发现替换图片后后台缩略图仍显示旧图。图像文件已正常重新生成，根因是版本目录与 URL 不变，浏览器命中了不可变长缓存。管理 API 与学习 API 现以当前源图路径作为稳定版本参数；每次替换后缩略图、主图及 25 个拼图块 URL 都会变化，未替换时地址保持稳定。定向回归为 3 项通过，完整回归为 Python 348 项及 20 个子测试、Node 178 项通过；该分支仍未合并、未发布。

学习端用正式相对 API 替换 `#/rewards` 占位页，提供当前月凹凸显示、历史月规则方格缺块、月份切换、加载／未开放／失败重试、学习日细圈、奖励日实圈和累计天数。含义练习及接续练习直接继承学习首页等级，进入时恢复未完成题，整轮完成页显示实际奖励结果。Grammar Card Schema 仍为 1.2，Connection Exercise 仍为 1.0；拼图资源和奖励状态通过独立学习 API 投影，前端不读取 SQLite、草稿或本地模拟数据。

分阶段真实验证包括：数据迁移 5 项、图片／既有存储 25 项、练习与既有学习 API 22 项、奖励与迁移 14 项、后台拼图与静态资源 14 项、学习拼图与既有学习 API 20 项、拼图页面 18 项、练习接入 46 项，均通过。上述定向批次存在重叠，最终全量回归为 `python -m pytest -q`：341 项及 20 个子测试通过；`node --test frontend/tests/*.test.js`：177 项通过；`git diff --check` 通过。人工只检查了生成后的真实风车主图；尚未记录 375px、390px、430px 或 iPhone Safari 页面验收，因此视觉状态不得标为已验收。

风险与下游：当前无正式账号，使用稳定本地默认用户；跨设备同步需账户合同后另做。发布版月份被锁定，若需替换必须另行设计版本迁移，不允许直接覆盖。该分支尚未合入 `main`，也未迁移正式 SQLite、重启 8766 服务或发布页面。

### 2026-10-08 拼图奖励合并 main

用户明确授权后，`feat/puzzle-rewards@615617b` 已通过合并提交 `cdc6259` 合入 `main`；后续纳入同时进行的音频批量布局，并以 `375bf2b` 更新后台导航断言、`517ea8c` 统一静态资源版本。合并态完整回归为 Python 364 项及 20 个子测试、Node 185 项通过。主后台已在启动时将 SQLite 迁移到 `0008`，8766 后台与 4173 前端均已从最新 `main` 重启。当前主库中尚无月度拼图配置，因此学习端会如实显示“本月拼图尚未开放”；功能已合并但尚未配置正式月份素材。

### 2026-10-09 拼图奖励学习端页面改版

- 功能：拼图奖励当月／完成月视觉与交互；工作树 `D:\02日语\おめでどう\.worktrees\puzzle-page-polish`；分支 `feat/puzzle-page-polish`。
- 基础提交：`6fe1c263b1c4c04b97566f71eadf51c6d30d0c28`；阶段实现提交：`1930c80`、`29fdd48`、`9fac4b5`；文档提交将在本段所在提交完成。
- 修改文件：`src/omedetou_admin/api/learning.py`、`tests/admin/test_puzzle_learning_api.py`、`frontend/app.js`、`frontend/components/puzzle-rewards.js`、`frontend/data/puzzle-rewards.js`、`frontend/lib/puzzle-week.js`、`frontend/styles/app.css`、对应前端测试和前端专项文档。
- 实际完成：顶部月学习天数与品牌口号、渐隐分隔线；周栏标识／按钮／左右滑动；奖励日期和拼图块双向定位；当天接续与含义练习摘要；当前月凹凸拼图及缺片阴影；历史月月历叠图；未集齐历史月强遮罩；完整月清晰图；未开放、加载与失败状态保留。
- 数据合同：向后兼容扩展 `/api/learning/puzzles/{month}` 的日历项 `date`、`meaning_completed`、`connection_completed`、`piece_id` 和拼图项 `acquired_date`；未修改 Grammar Card、Connection Exercise、后台发布规则或正式数据。
- 正式 API：相对路径 `/api/learning/puzzles/current`、`/api/learning/puzzles/{YYYY-MM}`、`/api/learning/puzzles/months`，由开发代理转发。
- 测试：拼图学习／练习 API定向测试 `7 passed`；拼图组件与周模型 `10 passed`；前端完整 `node --test frontend/tests/*.test.js` 为 `192 passed, 0 failed`；`git diff --check` 通过。
- 浏览器：从 `http://127.0.0.1:4174/frontend/#/learning` 通过公共底部导航进入 `#/rewards`，使用独立工作树前端和正式应用 API；375、390、430 CSS px 均无横向溢出，底部导航高度保持约 61.11px，浏览器控制台 0 错误／0 警告。
- 验收边界：正式库尚无月度拼图配置，因此浏览器真实验收只覆盖“本月拼图尚未开放”；可用当月、完整历史月和未集齐历史月由自动化测试覆盖。iPhone Safari 真机尚未验收。
- 状态：已设计、已实现、已自动测试、已提交到功能分支；未合并、未发布。等待用户验收后再决定后续动作。

同日根据页面验收反馈继续调整：顶部学习日、数字和品牌口号统一使用公共主题粉；周栏改为“月火水木金土日”，移除灰色底板并重新压缩间距，今日粉色点贴近数字；周栏滑动仍切周，拼图区域滑动则在已配置月份间切换。主后台 8766 已返回正式 2026-10 拼图配置，当前用户为 0/25。为了展示用户要求的当月打卡、奖励块和未集齐上月月历，新增只在显式 `?puzzlePreview=1` 下启用的前端隔离数据，不修改 API、SQLite 或正式后台数据。随后按第二轮反馈移除页面内层白色底板、月份胶囊按钮和“开发预览数据”文字，月份仍通过拼图滑动切换；奖励内容区改为固定一屏，390×668 实测 `clientHeight = scrollHeight = 607px`，无内部纵向滚动。浏览器已验证从 2026-09 拼图左滑回到 2026-10；375、390、430 CSS px 无横向溢出，底栏高度一致，控制台无错误或警告。本轮仍未合并、未发布。

同日第三轮验收按新参考图重排：移除月份行的“当月/完成月”，只保留左侧 `2026 · 十月` 与右侧 `5/25`；拼图展示比例改为正方形，紧接月份行，图例收在拼图右下方。后端仍提供每块 `flat/tab/blank` 的互补边拓扑和规则方形图片切片，前端负责把边数据绘制成具体凸起／凹口；本轮未改变 API、数据库或正式数据。完整前端测试 `199 passed, 0 failed`；浏览器在 375×844、390×844、430×844 均为单屏无内部纵向滚动，控制台 0 错误、0 警告；iPhone Safari 真机仍未验收。状态：已设计、已实现、已测试；提交将在本阶段收尾后记录；未合并、未发布。

同日第四轮验收把拼图接缝改为参考图所示的圆润细颈凸块／凹口：前端为每块按后端 `flat/tab/blank` 数据生成 `objectBoundingBox` SVG 裁剪路径，外圈保持平边，相邻边继续由后端拓扑保证互补；未修改 API 或拼图发放逻辑。页面新增统一的 `--puzzle-content-width`，使月份、进度、拼图和右侧图例精确对齐，并以响应式行距增加呼吸感。完整前端测试 `201 passed, 0 failed`；375×844、390×844、430×844 的内容区均为 `clientHeight = scrollHeight = 783px`，390px 下月份行、拼图、图例边界均为 `19.2–371.2px`，控制台 0 错误、0 警告。iPhone Safari 真机尚未验收；本轮未合并、未发布。

### 2026-10-10 拼图接缝与周栏反馈调整

- 功能／页面：学习端拼图奖励页；工作树 `D:\02日语\おめでどう\.worktrees\puzzle-page-polish`；分支 `feat/puzzle-page-polish`；基础提交 `6fe1c263b1c4c04b97566f71eadf51c6d30d0c28`；阶段提交将在本段所在提交完成。
- 修改文件：`frontend/lib/puzzle-mask.js`、`frontend/styles/app.css`、`frontend/app.js`、`frontend/tests/puzzle-rewards.test.js`、`docs/frontend/features/puzzle-rewards.md`、`docs/frontend/frontend-design-system.md`、`docs/frontend/frontend-status.md` 和本交接文档。
- 实际完成：默认拼图接缝收细；点击已获得块后才显示较粗白色选中边、抬升和当日摘要。周栏学习日细圈和奖励日实心圈统一为主题粉，今日点上移紧贴数字。另修复周栏／拼图滑动容器过早捕获指针导致子按钮点击被重定向的问题，横向滑动逻辑保持不变。
- 数据合同／正式 API：未改变数据合同、数据库、正式数据或后台发布规则；继续使用相对路径 `/api/learning/puzzles/current`、`/api/learning/puzzles/{YYYY-MM}`、`/api/learning/puzzles/months`。
- 测试：先新增默认细接缝／选中粗边、统一周标记、今日点和不捕获点击的回归测试；`node --test frontend/tests/*.test.js` 最终为 `204 passed, 0 failed`。浏览器在 `http://127.0.0.1:4174/frontend/?puzzlePreview=1&v=feedback12#/rewards` 实测拼图点击选中、摘要展示、点击空白取消，控制台 0 错误／0 警告。
- 服务与验收：2026-10-10 已从本工作树恢复 4174 前端，并恢复 8766 正式后台；页面已在内置浏览器重新打开。当前改动不改变既有单屏尺寸约束；375×844、390×844、430×844 的上一轮单屏结果继续有效，但 iPhone Safari 真机仍未验收。
- 状态：已设计、已实现、已自动测试、已完成内置浏览器交互验收；将在本阶段提交；未合并、未发布。未经用户明确授权不合并 `main`、不删除工作树、不发布、不修改正式后台数据。

同日下一轮反馈继续上移今日圆点，并把月份标题、进度缩小到与“学习日／获得拼图”图例一致的 `.72rem`。浏览器测量确认此前逻辑容器边界虽一致，但拼图块的 `-14%` 凹凸绘制边距令实际轮廓左右各超出约 10px；现将当月拼图主体缩放为共享宽度的 94.7%，配合 2.65% 顶部补偿，使可见拼图轮廓、月份行和图例在 430px 视口下共同落在 `259.2–611.2px`。页面仍为单屏，内容区 `607px = 607px`；拼图专项 `20 passed`，前端完整测试 `206 passed, 0 failed`。未改变 API、数据库或业务逻辑。

同日再按截图反馈放大拼图到周栏完整宽度，并继续上移今日点。根因排查确认：一是前端把每张规则方形 piece 图拉伸到带外扩凹凸的按钮，导致接缝处图像取景不连续；二是仅用于 `?puzzlePreview=1` 的边生成器在第二行后可能让纵向相邻边同为 `tab` 或同为 `blank`。当前月渲染现统一使用正式 API 已有的 `master_url`，按扩展块尺寸补偿5×5背景位置；预览算法改为全网格严格互补，曲线按相邻坐标镜像，并为每块绘制连续 `.55px` 默认细缝。未修改 API Schema、数据库、奖励或发布逻辑。浏览器验证选择／取消、摘要、0控制台错误；375、390、430px 均单屏无横向溢出，430px 周栏、月份、拼图、图例共同对齐 `16.2–414.2px`。拼图专项 `25 passed`，前端完整测试 `211 passed, 0 failed`；iPhone Safari 真机仍未验收。

### 2026-10-10 拼图奖励页面统一画布与选中摘要（验收反馈）

- 功能／页面：学习端“拼图奖励”当月与完成月。
- 工作树／分支：`D:\02日语\おめでどう\.worktrees\puzzle-page-polish`；`feat/puzzle-page-polish`。
- 基础提交：`6fe1c263b1c4c04b97566f71eadf51c6d30d0c28`；本轮开始 HEAD：`062ff608eb9c929f68501e375eb2b8fefaefb626`；实现阶段提交：`c5361b0`。
- 修改文件：`frontend/components/puzzle-rewards.js`、`frontend/styles/app.css`、`frontend/tests/puzzle-rewards.test.js`、`docs/frontend/frontend-status.md`、`docs/frontend/features/puzzle-rewards.md`、`design-qa.md`、本交接文档。
- 已设计／已实现：月份标题与进度分别对齐拼图左右边界；当月、完成月统一为完整共享宽度、正方形比例和 `1.15rem` 圆角；既有互补拼图接缝保持不变。点击奖励日／拼图仍抬升对应块，摘要去掉日期并改为拼图下方的单行练习内容，不再覆盖图片。
- 数据合同／正式 API：未改变数据合同、数据库、奖励规则或正式数据；继续使用 `/api/learning/puzzles/*` 相对路径及返回的 `master_url`、日历和拼图项。`?puzzlePreview=1` 仅用于隔离视觉状态验收。
- 已测试：拼图专项 `node --test frontend/tests/puzzle-rewards.test.js` 为 `25 passed, 0 failed`；前端完整测试 `node --test tests/*.test.js`（允许本机临时回环测试端口）为 `211 passed, 0 failed`。受限环境内首次执行仅 `dev-server.test.js` 4项因回环连接 `EACCES` 失败，放行同一命令后全部通过，确认不是产品回归。
- 浏览器验收：从 `http://127.0.0.1:4174/frontend/?puzzlePreview=1#/rewards` 实际点击拼图，并左右滑动切换当月／2026-09 完成月。375×844、390×844、430×844 均为单页无纵向滚动；摘要位于画布下方且单行。430px 下月份行、当月／完成月画布、下方信息行均为 `16.2–414.2px`，两种画布均 `398×398px`、计算圆角 `18.4px`。
- 未完成／风险：iPhone Safari 真机尚未验收；正式库实际学习记录随用户数据变化。未修改已确认的 SVG 接缝路径，但 Safari 真机仍需确认裁切与选中抬升效果。
- 状态：已实现、专项及完整前端测试通过、浏览器已验收、实现阶段已提交；未合并、未发布。

### 2026-10-10 拼图奖励历史月预览扩充与透明遮罩

- 功能／页面：学习端“拼图奖励”历史月隔离预览。
- 工作树／分支：`D:\02日语\おめでどう\.worktrees\puzzle-page-polish`；`feat/puzzle-page-polish`。
- 基础提交：`6fe1c263b1c4c04b97566f71eadf51c6d30d0c28`；本轮开始 HEAD：`7ac1ad5a6fb7a032e0950e9b592161d665575abe`；实现阶段提交：`259f6b2`。
- 修改文件：`frontend/data/puzzle-preview.js`、`frontend/assets/rewards/puzzle-preview-2026-09.png`、`frontend/styles/app.css`、`frontend/tests/puzzle-rewards.test.js`、前端状态／功能文档、`design-qa.md`、本交接文档。
- 已设计／已实现：九月 `11/25` 使用用户提供的羊群风景图；新增八月 `0/25` 未集齐和七月 `8/25` 部分集齐状态；四个月份可沿用既有拼图画布滑动切换。未集齐历史月用 `.52` 半透明保护层和轻微 `3px` 模糊显示本月图片，图上日历底板为 `.62` 半透明，不再显示近乎空白的实色块。
- 数据合同／正式 API：未改变数据合同、数据库、奖励规则、正式 API 或正式数据；新增月份和图片仅服务显式 `?puzzlePreview=1` 隔离预览。
- 已测试：拼图专项 `node --test frontend/tests/puzzle-rewards.test.js` 为 `26 passed, 0 failed`；前端完整测试 `node --test tests/*.test.js` 为 `212 passed, 0 failed`。
- 浏览器验收：从十月画布连续右滑至九月、八月和七月，实际确认月份分别为 `11/25`、`0/25`、`8/25`，九月新图可辨认，日历底板透明且标记可读。375×844、390×844、430×844 均无横向或纵向溢出，画布宽分别为 `343.2px`、`358.4px`、`398px`，圆角均为 `18.4px`；控制台 `0 error / 0 warning`。
- 未完成／风险：所用图片为开发预览临时资产，正式月份图片仍由后台配置；iPhone Safari 真机尚未验收。
- 状态：已实现、专项及完整前端测试通过、三宽度浏览器验收通过、实现阶段已提交；未合并、未发布。

### 2026-10-10 未集齐历史月逐块显示修订

- 功能／页面：拼图奖励历史月未集齐状态。
- 工作树／分支：`D:\02日语\おめでどう\.worktrees\puzzle-page-polish`；`feat/puzzle-page-polish`。
- 本轮开始 HEAD：`5d301386c5cb840695d38bf6184682d4a4e4aa1c`；实现阶段提交：`0957388`。
- 修改文件：`frontend/components/puzzle-rewards.js`、`frontend/styles/app.css`、`frontend/tests/puzzle-rewards.test.js`、前端状态／功能文档、`design-qa.md`、本交接文档。
- 已实现：未集齐历史月不再使用覆盖整张图片的统一蒙层，而是像当月一样渲染 25 个带互补接缝的拼图块；已获得块清晰，未获得块使用同款浅色蒙层。完成月仍显示完整原图，图上日历继续使用 `.62` 半透明底板。
- 数据合同／正式 API：未改变。继续消费正式 `pieces[].edges`、`acquired`、`acquired_date` 与 `master_url`；未修改数据库、奖励规则或正式数据。
- 自动测试：新增历史月逐块数量、完成月无蒙层以及逐块样式回归；拼图专项 `26 passed, 0 failed`，前端完整测试 `212 passed, 0 failed`。
- 浏览器验收：九月 `11/25` 实测 25 块中 11 块清晰、14 块遮罩并使用羊群图片；七月 `8/25` 实测 8 块清晰、17 块遮罩。日历保持半透明且标记可读，两页均无纵向溢出。
- 未完成／风险：iPhone Safari 真机尚未验收；正式历史月效果仍取决于后台实际图片和拼图块数据。
- 移动端回归：375×844、390×844、430×844 均无横向或纵向溢出，画布宽分别为 `343.2px`、`358.4px`、`398px`；控制台 `0 error / 0 warning`。
- 状态：已实现、专项及完整前端测试通过、浏览器与三宽度验收通过、实现阶段已提交；未合并、未发布。

### 2026-10-23 历史月无接缝与印刷日历试验

- 功能／页面：学习端“拼图奖励”历史月；工作树 `D:\02日语\おめでどう\.worktrees\puzzle-page-polish`；分支 `feat/puzzle-page-polish`。
- 基础提交：`6fe1c263b1c4c04b97566f71eadf51c6d30d0c28`；本轮开始 HEAD：`acbaccd1a91e18a097cc14220ada42843204b838`；当前为未提交验收改动。
- 修改文件：`frontend/components/puzzle-rewards.js`、`frontend/styles/app.css`、`frontend/tests/puzzle-rewards.test.js`、`docs/frontend/features/puzzle-rewards.md`和本交接文档。
- 已实现：移除历史月“尚未集齐”标签；日历移除白色底板、阴影、圆角和背景模糊，直接透明叠印在图片上；历史月的 5×5 已获得／未获得分区去掉凹凸裁切与接缝，当月接缝保持不变。
- 数据合同／正式 API：未改变。继续使用相对路径 `/api/learning/puzzles/*`；未修改数据库、奖励规则、发布规则或正式数据。
- 测试：先增加历史月无接缝、无标签、透明日历回归断言并确认失败；`node --test frontend/tests/puzzle-rewards.test.js` 为 `26 passed, 0 failed`；`node --test tests/*.test.js` 首次在受限环境因回环端口 `EACCES` 仅4项失败，允许本机临时端口后为 `212 passed, 0 failed`。
- 浏览器验收：`http://127.0.0.1:4174/frontend/?puzzlePreview=1&v=feedback12#/rewards`，从十月画布右滑到九月 `11/25`；确认无“尚未集齐”标签、无拼图接缝，日历直接叠印在图上。本轮尚未重复 375px、390px、430px 和 iPhone Safari 真机验收。
- 状态：已实现、已自动测试、已在内置浏览器查看九月效果；未提交、未合并、未发布。

同日继续调整历史月纹理：已获得块恢复较细的拼图轮廓纹理，未获得块不渲染轮廓 SVG，仍为平滑蒙层；25/25 历史月也显示全部 25 块纹理。不改变数据合同或正式 API。拼图专项 `26 passed, 0 failed`，完整前端 `212 passed, 0 failed`；内置浏览器已查看九月 `11/25` 状态，页面已保留在该月供用户验收。本轮仍未提交、未合并、未发布。

随后修正“纹理”实现：已获得块使用与当月一致的原凹凸裁切路径、接缝和 `master_url` 背景位置补偿，不再只是方块内部的线条；未获得块仍无裁切、无接缝。新增测试分别核对 8/25 时仅 8 个 clip path 和 25/25 时 25 个 clip path；拼图专项 `26 passed, 0 failed`，完整前端 `212 passed, 0 failed`。九月 `11/25` 已在内置浏览器查看；未提交、未合并、未发布。

同日根据截图修复已获得切割边界的遮挡差异。根因是凹口会透出画布底色，而旁边未获得方块使用另一层浅色蒙层。现在未完成历史月先铺满连续的 `master_url` 浅色保护底图，未获得单元自身透明，已获得凹凸块再覆盖其上，使凹口、凸口周围和相邻未收集区域遮挡完全一致。拼图专项 `26 passed, 0 failed`，完整前端 `212 passed, 0 failed`，九月 `11/25` 已浏览器验证；未提交、未合并、未发布。

### 2026-11-02 学习首页教材面板与四入口（待验收）

当前 `main` 工作区基础及当前 HEAD 均为 `5ac8019b3921fea37fba5a0b258946f003e71858`，保留原有未提交修改，本轮未提交、未合并、未发布。学习首页改为单本教材面板及综合／卡片／含义／接续四个并排入口。教材标题从正式卡片 API 的 `source.display` 读取，封面为 CSS 占位，数量为该 display 下唯一语法数。当前正式数据的 display 是页级来源（浏览器实际显示「N2语法第81页」），用户将来调整后台提取为书名。本轮按用户确认仅完成 UI：N1–N5 圈可多选预选，但不改变现有练习范围；进度、计划、修改教材、综合练习明确待接入。卡片、含义、接续保留原路由和共享等级逻辑，加载／失败／空数据有明确状态。未修改后台数据与正式合同。

自动验证：`node --test frontend/tests/*.test.js`，`463 passed, 0 failed`。真实浏览器验收路径：`http://127.0.0.1:4173/frontend/#/learning`；375×667、390×844、430×932 CSS px 下首屏无纵向溢出、导航高度 61.11px，N2 预选圈可切换，卡片和含义入口分别进入原 N3 空数据页。iPhone Safari 真机、非零安全区及教材筛选／真实进度尚待接入或验收。详细说明见 `docs/frontend/features/app-learning-shell.md`。

同日经用户明确授权，`feat/puzzle-page-polish` 已以快进方式合并到本地 `main`，合并后 HEAD 为 `c3cbbc55114e6579b7a9f770705ef1edc635ac7b`。合并前发现 `main` 存在其他功能的未提交修改，其中包含与本功能共同涉及的 `frontend/styles/app.css`；先验证这些修改可在合并结果上无冲突恢复，再短暂保管并原样恢复，未把它们纳入本功能提交。状态：已设计、已实现、已测试、已提交、已合并；未发布，iPhone Safari 真机仍未验收；功能工作树和分支暂予保留。

### 2026-10-23 卡片审核结果摘要

卡片审核已修复拆卡保存后第二张卡在页面上看似消失的问题，并改进例句高亮人工编辑：拆分成功后保留当前上下文、提供新卡入口且阻止旧版本重复保存；UTF-16 范围可自动回填原文片段、实时预览并显示具体错误。没有修改 Dify、PDF 解析、Reading 生成、数据库结构或公共 API／发布合同。

验证结果：完整 Python `368 passed, 20 subtests passed`，其中卡片 API／导入版本定向 `29 passed`；后台前端完整测试 `218 passed, 0 failed`。独立审查发现的两项重要边界均已修复。未重新处理真实资料或调用模型。隔离验收后台运行于 `http://127.0.0.1:8777/`，使用正式 SQLite 副本，不影响正式 8766 和正式数据库。

当前状态：分支 `fix/card-editor-ux-fixes`，实现提交 `210abc9`；等待用户验收和后台总控整合，尚未合入 `main`。

详细交接：`docs/backend/handoffs/card-review.md`

### 2026-10-26 知识卡片音频交互调整

- 修改学习端共用喇叭 SVG：喇叭主体与内／外声波拆分，播放时仅两道声波错峰呼吸，不再显示粉红背景色块；标题和例句共用该反馈。
- 例句句尾按钮保持原图标大小，透明点击范围扩大到 `2rem × 2rem`，改善手机触控命中。
- 例句按钮原先点不动的根因不是后台音频，而是横滑面板在 `pointerdown` 时立即捕获指针，截断了内部按钮的正常点击。现已取消过早指针捕获，水平滑动阈值和例句／注意切换保留。
- 核查正式数据：`～がきっかけで` 的标题和例句分别投影 `/api/audio/public/37`、`/api/audio/public/38`；例句资产为 `PUBLISHED`，文件存在、大小 `85029` bytes、记录时长 `6121ms`，本机媒体组件可解码。数据库还有同卡同槽位的新一轮 `PENDING` 资产，正式学习接口仍只返回已发布资产。
- 未修改后台、数据库、正式 API、Schema 或音频生成／发布规则。音频／卡片控制器专项测试 `103 passed, 0 failed`；完整前端为 `436 passed / 4 failed`，失败均来自工作区原有接续练习测试与当前“答错后先重答”实现不一致。浏览器刷新后实际点击例句按钮，`playing` 与 `aria-pressed` 均持续为 `true`。


## 2026-11-11 产品与系统调查报告索引

已新增 [产品与系统报告入口](product-report/README.md)，调查日期2026-11-11，依据当前 main 工作树（含既有未提交修改，HEAD db1fc0aa8595ed44f4b59f98a70a0f0fc7342190）、代码、只读运行检查及隔离测试。覆盖产品与用户流程、管理后台、各类资料生成链路、SQLite与文件/浏览器存储、Reading/高亮/接续/音频、系统接口、本地启动和真机边界，并记录历史文档冲突、验证范围与私人教材材料账号到期注销的外键失败。此次仅新增报告与本索引，保留原文；未修改业务代码、正式数据库或运行配置，未提交、合并或发布。
