2026-11-05 学习首页替换最新“组 5.png”：本次同名源文件已更新，与此前试用图内容不同；原样复制到frontend/assets/learning/pink-pastoral-2026-11-05-v2.png（6,495,987字节，SHA256 fc7edf22b224c76b4e911431dcf0bea8e713dd814eec1086584de8382e244181），学习首页路由指向新文件。保留旧素材，布局、裁切方式、底部导航及拼图／我的背景不变。修改frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/layout-contract.test.js及本说明／项目总交接。node --test frontend/tests/*.test.js为524通过、0失败（.tmp/home-background-v2-full.txt），git diff --check通过。375/390/430px及Safari真实视觉未复验；刷新正式学习首页可验收。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它修改，未提交、未合并、未发布。

2026-11-05 学习首页恢复上一个背景：路由背景从soft-pink-pastoral-2026-11-05.png切回pink-pastoral-2026-11-05-v2.png（此前用户提供的“组5”粉色田园插画），保留两份素材，其它布局／样式及其它页面不变。修改frontend/styles/app.css、frontend/index.html缓存版本、frontend/tests/layout-contract.test.js及本说明／总交接。node --test frontend/tests/*.test.js为529通过、0失败（.tmp/restore-pastoral-full.txt），git diff --check通过。新一轮375/390/430px及Safari实景未复验，刷新/#/learning可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 学习首页更换简洁粉色田园背景：原样复制用户新图至frontend/assets/learning/soft-pink-pastoral-2026-11-05.png（942300字节，SHA256 ca0adf9b8be77e82df25dfc47bd8cbfe8675e61755c3d0a6b79b8fa267baa68c），仅学习首页路由背景改为新图；原封面框／透明度／等级／羊入口／底部导航布局和原cover缩放定位保持不变，个人页封面与拼图背景仍使用原图。修改frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/layout-contract.test.js及本说明／总交接，保留全部旧图片。完整node --test frontend/tests/*.test.js为529通过、0失败（.tmp/soft-pink-background-full.txt），git diff --check通过。375/390/430px及Safari本轮新图实景未复验，刷新/#/learning可验收。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 教材圆角、等级条等高与个人统计纯色修订：书籍封面仅在前端cover-art容器增加.35rem圆角并沿用overflow:hidden，图片文件／像素不改；教材组合框和状态框圆角由radius-lg缩至radius-md，透明度仍.68。等级底条外高与选中圆均为1.75rem（28px），取消额外内边距，圆圈居中；按钮可见高度随条调整，通过透明伪元素保留约44px纵向点击范围。羊下名称改米白，选中状态仍由羊轮廓显示，不增加文字胶囊或阴影。

个人首页三项统计恢复粉红数字、深色说明，所有统计字重400；移除个人页新增文字阴影，昵称也取消额外粗体，昵称米白及位置按此前要求保留，邮箱保持深色。菜单原有普通样式不变。修改frontend/styles/app.css、personal-center.css、frontend/index.html两份样式缓存版本、frontend/tests/layout-contract.test.js，以及学习外壳／个人中心说明和本总交接；无业务或数据修改。node --test frontend/tests/*.test.js为529通过、0失败（.tmp/ui-corners-and-colors-full.txt），git diff --check通过。390px本地公共组件fixture渲染已检查：.tmp/ui-corners-colors-learning-390.png、ui-corners-colors-personal-390.png，等级条和圆圈同高、封面圆角正常、统计无描边阴影；这不是正式API真实账号验收，375/430及Safari本轮未复验。正式路径/#/learning和/#/me刷新可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留全部其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 学习首页合并教材胶囊与羊下功能名称：封面与信息区改为同一个圆角外框，原rgba(255,253,246,.68)透明度保持；封面／右侧信息取消独立背景、边框和阴影。按参考图右侧依次排列书名与“切换”、Round及真实完成数量与“修改计划”、灰绿进度、整条浅底等级条；选中等级为灰绿小圆，保留多选／禁用状态，扩展纵向点击区域，键盘焦点仍清晰。右上浮动粉色标签按真实完成状态显示“待开始／进行中／本轮完成 · 第x轮”，主页将正式综合API的finished字段传入展示，不改变业务进度。切换教材／修改计划继续禁用并以aria-label说明尚未开放，未伪造可用操作或已设计划。长标题仍两行显示并保留完整title，进度比例处理零总量及边界。

下方四个功能继续整个button承载图片与文字及原路由，DOM中羊图片在前、名称在后，去除名称胶囊背景与错落位移，名称在羊下方对齐，图片仍保留普通／选中描边，选中名称使用灰绿，无默认选中。综合／卡片／含义／接续路径、教材和等级记忆、加载／失败／空数据状态继续复用原实现。状态框增加单列布局避免错误消息被两栏挤窄。

修改frontend/components/learning-home.js、frontend/styles/app.css、frontend/app.js（仅传递finished用于展示）、frontend/index.html缓存版本；frontend/tests/app-shell.test.js、layout-contract.test.js；本功能说明和项目总交接。新增目标先失败（.tmp/learning-combined-panel-red.txt），完整node --test frontend/tests/*.test.js为529通过、0失败（.tmp/learning-unified-book-full.txt），git diff --check通过。公共组件测试数据Chrome iframe渲染375/390/430px×844（.tmp/learning-unified-book-375.png／390.png／430.png），另375×667长书名／大数值／Round100／多等级选中／功能选中检查（.tmp/learning-unified-book-long-375.png），首屏布局正常、名称均在羊下方。它们是组件视觉回归，不代替真实API账号全流程验收；Safari真机仍待验收。正式路径http://127.0.0.1:4173/frontend/#/learning。无后端代码、数据合同或正式记录修改；D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 头像米白外圈与教材灰绿强调色：个人首页头像4px外圈从纸灰背景令牌改为米白--color-surface-card（#FAF7F1），增强背景交界辨识；学习首页教材信息的进度填充、已选等级按钮背景／边线及键盘焦点统一为主题灰绿--color-accent-deep（#606E68），替换原#173C33／#28543B高饱和深绿，保持米白选中文字。小羊功能按钮及其它页面配色不变。修改frontend/styles/personal-center.css、app.css、frontend/index.html两份样式缓存版本、frontend/tests/layout-contract.test.js及本说明／总交接。node --test frontend/tests/*.test.js为527通过、0失败（.tmp/book-sage-avatar-cream-full.txt），git diff --check通过。此次为局部配色，未新增测试或改业务／数据；真实账号及Safari、375/390/430px颜色实景未复验，刷新学习／我的可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 底部导航选中态改粉红并上移横线：选中图标及其下划线使用--color-accent-celebration（#AA7479），横线bottom从.15rem改为.8rem，靠近图标；导航高度、隐藏文字占位、点击区域和无胶囊背景保持原样。修改frontend/styles/app.css及frontend/index.html缓存版本，更新本说明／总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-pink-full.txt），git diff --check通过。真实浏览器控制不可用，375/390/430px与Safari实景未复验；学习／拼图／我的导航切换可验收。D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0a；保留已有修改，未提交、未合并、未发布。

2026-11-05 底部导航仅展示图标：隐藏“拼图奖励／学习／我的”可见文字，以visibility:hidden保留文字原占位，导航高度、图标坐标、点击区域、选中下划线和安全区域不变；按钮增加aria-label保留读屏名称，文字占位aria-hidden。所有主页面复用公共外壳同步生效。修改frontend/components/app-shell.js、styles/app.css、index.html缓存版本及本说明／总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-icons-only-full.txt），git diff --check通过；无真实浏览器控制，375/390/430px及Safari实景未复验。验收路径三个主页面底部导航切换。D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0a；保留已有改动，未提交、未合并、未发布。

2026-11-05 三个主页面底部导航统一底色、恢复下划线：学习／拼图／我的共用米白--color-surface-card不透明底色，移除学习页面特有覆盖规则，防止不同页面背景透出造成导航色差。选中项保持无胶囊底色，图标／文字使用灰绿色--color-accent-deep并加粗，恢复底部2px短下划线，以currentColor同步选中颜色；烟花继续单色跟随。导航高度、安全区域和路由未改。修改frontend/styles/app.css、frontend/index.html缓存版本、frontend/tests/layout-contract.test.js及本说明和总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-unified-full.txt），git diff --check通过。浏览器自动化当前不可用，375/390/430px及iPhone Safari实景未复验；验收路径在学习／拼图／我的三个主入口切换，检查米白底色一致、无胶囊和灰绿下划线。D:/02日语/おめでどう，main，基础与当前HEAD仍db1fc0a，保留其他未提交修改；未提交、未合并、未发布。

2026-11-05 底部导航单色与轻量选中态：学习烟花改用原SVG作为CSS遮罩，以currentColor跟随旁边图标和导航文字颜色，原素材不改写，保留-webkit-mask兼容Safari。未选中使用--color-ink-secondary，选中使用更深--color-ink-primary及加粗文字，拼图／我的线条图标选中适当加粗。移除所有导航选中项的胶囊底色和底部装饰线，只以图标／文字深浅区分；导航本身背景、高度、安全区域和路由保持原样。修改frontend/components/app-shell.js、frontend/styles/app.css、frontend/index.html缓存版本、frontend/tests/app-shell.test.js、layout-contract.test.js及本说明／总交接。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-quiet-full.txt），git diff --check通过。浏览器自动化当前不可用，375/390/430px和iPhone Safari实景未复验；验收路径：首页／拼图／我的之间切换，查看烟花单色、加深选中态与无底色胶囊。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a，保留其它未提交修改；未提交、未合并、未发布。

2026-11-05 底部导航学习图标替换：原样复制用户提供烟花.svg到frontend/assets/common/learning-fireworks.svg（已核对内容一致），公共app-shell.js的学习导航改用该SVG图片，保留原图红黄配色、原导航标签／路由／选中底框和可访问名称。图片沿用导航尺寸并轻微补偿源文件留白；其它书本图标不变。修改frontend/components/app-shell.js、frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/app-shell.test.js及本说明和总交接，新增上述SVG。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/nav-fireworks-full.txt），git diff --check通过。浏览器控制当前不可用，375/390/430px及iPhone Safari实景待验收；正式路径首页及拼图／我的页面底部导航均可查看。D:/02日语/おめでどう，main，基础与当前HEAD仍db1fc0a，保留既有修改；未提交、未合并、未发布。

# App 学习外壳

2026-11-05 学习主页试用用户新背景：将C:/Users/LENOVO/Desktop/组 5.png原样复制为frontend/assets/learning/pink-pastoral-trial-2026-11-05.png（5087749字节；SHA256 37295BC3CD9AA6B5256AF3387FA74E5D5D26772CB7A8010A566CA739C3997A8E与原图一致），只替换学习路由当前生效的background-image，保留旧素材、位置与铺满规则，拼图／我的纸纹、颜色、布局、交互和数据不变。frontend/index.html更新app.css版本号使手机刷新获取新样式；frontend/tests/layout-contract.test.js同步当前首页背景资源断言。完整node --test frontend/tests/*.test.js在允许本机测试服务连接后514通过；首次受限运行13项EACCES，本机权限运行后全部通过，日志.tmp/home-background-trial-2026-11-05.txt。本轮浏览器控制工具不可用，未做375/390/430px产品截图及iPhone Safari真机验收，不以独立模拟页代替。用户刷新正式学习主页可直接试用。无后端修改／未重跑后端／未改教材和学习数据。本轮改动图片、app.css、index.html、layout-contract.test.js与本条两份文档。现有D:/02日语/おめでどう的main工作树，基础和当前HEAD db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它既有未提交修改；未提交／合并／发布。


2026-11-03 修复首页教材加载失败（手机与电脑来源冲突）：先在真实首页复现，临时诊断确认进度POST返回403 csrf_failed；教材GET正常返回schema1.2／8张且normalizeDocument通过。后端当前OMEDETOU_PUBLIC_ORIGIN为http://192.168.66.117:4173，电脑使用http://127.0.0.1:4173，原单来源比较误拒绝电脑请求。新增Settings.additional_public_origins／OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS精确白名单：默认空列表、逗号配置、去重／去末尾斜杠，拒绝通配符、路径、账号信息、非HTTP(S)与无效端口；auth_context仅把原单来源相等改为显式集合匹配，原Cookie／请求头／数据库令牌hash／登录校验全部保留，未配置IP和端口仍403，无CORS放开或代理Origin改写。桌面启动脚本启动后端时自动添加其自身预览来源，避免手机配置时电脑预览再次失败。正式服务保留手机公开来源，并显式增加127.0.0.1:4173，8766仍只监听loopback；重启后端生效，没有直接改教材或学习记录。调试日志已移除。先补测试确认旧实现本机来源403，再实现。后端专项41通过；完整.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/textbook-load-full -p no:cacheprovider为579 passed、20 subtests passed，184.99秒，日志.tmp/textbook-load-backend-full.txt。完整node --test frontend/tests/*.test.js513通过，日志.tmp/textbook-load-frontend-full.txt。前端测试初次出现当前并行视觉修改导致的旧背景／封面断言失败，仅将断言同步为当前pastoral-study背景／accent-celebration封面，不改变实际视觉代码。代码修改src/omedetou_admin/config.py、auth_context.py、scripts/start-omedetou.ps1；测试修改tests/admin/test_auth_api.py、test_mail_service.py、frontend/tests/desktop-launcher.test.js、layout-contract.test.js；文档frontend/README.md、app-learning-shell.md及本交接文档。正式验收：后端重启后电脑旧会话被手机登录替换；使用此前授权账号重新登录一次，首页成功显示蓝宝书Round1 5/8、四入口启用，后续手机再次登录替换电脑，停止重复登录，账号单设备规则保持。没有清空或代答。截图.tmp/textbook-load-restored.png（真实已加载页面，430px外壳，原视口1280x720裁剪）。375/390/430px视口复查因当前活跃标签与viewport能力绑定不同未完成；不把宽度1280的返回记录宣称手机宽度实测。iPhone Safari真机待用户手机刷新验收，手机／本机来源并用由认证专项测试覆盖。工作树D:/02日语/おめでどう，main，基础与当前HEAD db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改，未提交／合并／发布。


2026-11-03 首页色样深玫瑰／学习实色导航：用户80x21纹理色样RGB中位数127/55/61，取#7F373D；仅学习路由新增--color-learning-selection，应用到小羊常态淡描边／选中加粗描边、选中标签、等级选中态与键盘焦点、教材进度填充。不改全局色令牌、现有粉色田园背景／封面，也不改变其它页面。学习底部导航恢复var(--color-surface-card)实色，实际rgb(250,247,241)且无透明；拼图／我的保留原半透明规则。修改frontend/styles/app.css、frontend/tests/layout-contract.test.js及本条两份文档。修改前完整前端512项为510通过2失败，失败为旧pink-hills背景断言和旧绿色封面断言，与当前并行修改后的pink-pastoral背景／玫瑰封面不符；保留实际页面代码，仅同步旧断言名称及现有样式。新深色／实色导航断言在实施前确认失败。最终node --test frontend/tests/*.test.js513通过，日志.tmp/home-accent-full.txt，基线.tmp/home-accent-baseline.txt。本轮无后端修改／未重跑后端。正式浏览器375/390/430px测得变量#7f373d、羊描边该色65%透明度、底部导航rgb(250,247,241)、横向溢出0。首页当前显示教材加载失败；浏览器只读打开正式/api/learning/cards返回schema1.2及8张卡，离线normalizeDocument校验成功，但首页进度加载未恢复。未使用模拟数据，未修改进度或教材；因此选中状态／教材进度条的完整真实交互与截图尚未验收，iPhone Safari真机未测。未强行重新登录或清空状态。工作树D:/02日语/おめでどう，main分支，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它未提交修改；未提交／合并／发布。


2026-11-03 学习恢复原背景／导航透出纹理：仅学习首页恢复到上一次纸纹替换前的frontend/assets/learning/pink-hills-background.png；拼图和我的继续使用用户提供的common/paper-texture-background.png，布局／业务／数据不变。底部导航的卡片色不透明度由92%降至60%，去除原18px背景模糊，使底层插画或纸纹自然透出；导航按钮、选中态、点击区域、高度和安全区规则不变。修改frontend/styles/app.css、frontend/tests/layout-contract.test.js以及本条两份文档。先验证新背景／导航回归断言失败，再实施；完整node --test frontend/tests/*.test.js为511通过，日志.tmp/learning-restore-nav-full.txt。正式首页375/390/430px均恢复pink-hills背景、导航透明度0.6／backdrop-filter:none、导航高度61.1125px、横向溢出0；底部导航切换奖励和我的仍读取paper-texture背景、导航高度相同，控制台无error/warn。截图.tmp/learning-restored-background-390.png与.tmp/rewards-texture-nav-390.png。iPhone Safari真机未测；本轮无后端修改／未重跑后端，未产生作答记录或修改后台资料，首页进度仍Round1 5/8。现有main工作树D:/02日语/おめでどう，基础与当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，保留其它既有未提交修改；未提交、合并或发布，页面停在学习首页供验收。


2026-11-03 三个主页面通用纸纹背景：将用户提供的C:/Users/LENOVO/Desktop/图层 28.png原样复制到frontend/assets/common/paper-texture-background.png，1798775字节，SHA256 45815D7D3F2E13F939AAB6603F782CDA75A48322FF46E42CE3800E225142C89F，与来源一致。frontend/styles/app.css在现有公共导航外壳与学习外壳上共用此背景，cover／center／no-repeat，不改变卡片、底部导航、路由或学习记录；保留原图与已有其它背景资产。frontend/tests/layout-contract.test.js替换旧草地背景断言为共享纸纹回归断言，先验证失败再实施。完整前端node --test frontend/tests/*.test.js为511通过，日志.tmp/shared-paper-full.txt。本轮无后端修改／未重跑后端。正式入口学习→底部拼图→我的→学习，三个页面在375/390/430px中均读取同一背景、横向溢出0，控制台无error/warn。当前十一月拼图尚未发布，真实空态下检查背景，没有使用模拟数据。截图.tmp/shared-paper-learning-390.png、.tmp/shared-paper-rewards-390.png、.tmp/shared-paper-me-390.png。学习进度仍Round1 5/8，未作答或修改正式数据。iPhone Safari真机未测。修改文件为新增图片、app.css、layout-contract.test.js以及本条两份文档；D:/02日语/おめでどう现有main工作树，保留其它任务既有未提交修改。本轮未提交／合并／发布，浏览器保留学习首页供验收。


2026-11-03 教材首页视觉微调待验收：信息框圆角由--radius-md（20px）改为--radius-sm（12px）。蓝宝书原图不修改，增加独立封面叠色容器，以--color-ink-primary深绿为底，原图grayscale(1) contrast(1.4)后screen混合，isolation:isolate限制合成范围，保留原版封面文字与图案。修改frontend/components/learning-home.js、frontend/styles/app.css和layout-contract回归测试；相关基线31项通过，新断言先失败，完整node --test frontend/tests/*.test.js为478通过、0失败。375/390/430px正式API首页圆角均12px，封面底rgb(23,60,51)，无横向溢出，导航61.11px，控制台无error/warn。iPhone Safari真机未测，CSS混合效果仍需真机确认。截图.tmp/book-green-corners-390.png。工作树D:/02日语/おめでどう，main，基础与当前HEAD均db1fc0a；本轮未提交、未发布，原有工作区改动保留，未修改后台数据。

2026-11-03 用户授权本地整合到main：教材入口、book_title、综合轮次、辅助教材筛选、独立卡片简览／详情及共用进度条归入本轮提交。原有接续答题行为调整、音频动画与点击修复、桌面预览／启动脚本保留在工作区，不混入提交。进度数字移除浅色胶囊底形，只保留数字。

2026-11-03 本轮进度条与位置微调：知识卡片、综合、含义和接续顶部统一复用 `frontend/components/learning-progress.js`，18px细圆角轨道、深绿填充，数字叠放在轨道右侧的浅底区域，提供读屏进度值。综合仍以教材已完成数／总数显示，不改练习计数与流程。首页分开的封面和信息框整体向上移动 `.65rem`（10.4px），四只羊和底栏位置不变。正式入口四条路径及375/390/430px均检查无横向溢出；前端475通过，控制台无error/warn，Safari真机未测。

2026-11-03 首页配色微调：教材进度填充改为 `--color-ink-primary` 深绿色，保留圆角端点；未选中的N等级圈透明底色直接透出信息框背景，保留淡边线，选中仍为深绿底白字，禁用提示不变。375/390/430px正式页面无溢出，计算样式确认填充rgb(23,60,51)、未选中rgba(0,0,0,0)、边线rgba(23,60,51,.14)；完整前端473通过，控制台无error/warn。

2026-11-03 教材信息文字层级：书名、进度条、元信息共用左边线；书名深绿加粗，“修改”采用弱化的浅底圆角按钮并与书名垂直居中。轮次、完成数量、计划三列在基线上排列，数量以更深色和稍大字号突出，计划靠右弱化；计划字号和小羊标签的既有关系保留。半透明背景、分开的封面与信息框、142px高度不变。375/390/430px浏览器左边线差0px，无页面溢出、无控制台错误，完整前端473通过。

2026-11-03 三个辅助入口的教材范围已统一：卡片、含义、接续共用“当前教材＋所选N等级”；未选圈时包括整本教材的无等级内容，等级多选取并集。公共 `learning-scope.js` 按教材记忆等级选择，刷新可恢复，卡片位置也按教材和筛选区分。含义题只从当前范围出题，不足的干扰项可从同教材其他等级补充，不借用其他教材。接续仅列出当前范围内正式已发布题，缺题不模拟。综合仍按完整教材计轮次。实际浏览器：不选圈为卡片8、含义8、接续5；选N2后均4，卡片刷新仍为4，退出再进正常。旧的N3单等级练习会话保留，新教材范围会话不复用它。详情见公共数据合同。完整前端469通过；后台575通过及20子测试。

2026-11-03 标签与默认描边微调：四个小羊标签字号与“计划未设定”统一为 `.58rem`，浏览器实测均为9.28px；所有羊默认使用1px半透明深绿轮廓，选中时加深并加粗为2px，保留标签高亮。375/390/430px无横纵向页面溢出，控制台无error/warn；完整前端466/466通过。点击区域和70%图片尺寸保留。

2026-11-03 后续视觉修正：封面与信息恢复为两个独立半透明面板，中间8.8px留白，高度142px；删除“综合学习计入教材轮次；缺接续题的语法待补齐后学习”说明。小羊图片宽度改为所在入口的70%，保持完整按钮点击区。首次加载四个入口均未选中；点击某项仍进入原功能，返回首页后仅该项标签深绿、羊轮廓深绿描边。同一页面会话内保留选择，刷新或账号切换重置，未增加持久化等级或导航状态。正式浏览器375/390/430px无页面溢出，按钮约87–101px宽、78–84px高，底栏61.11px。综合选择／退出／轮廓及刷新重置已实测；完整前端466通过、0失败。真机Safari待验收。

2026-11-03 封面与小羊入口：使用用户提供的蓝宝书原图 `frontend/assets/learning/lanbaoshu-cover.png`；封面和信息区合为同一个142px高、68%米白不透明度的圆角教材面板，无背景模糊。四个入口用已有 `paper-sheep.png`，分别保留综合／卡片／含义／接续标签及原路由，综合标签深绿强调；整个小羊和标签均为按钮点击区。375/390/430px×812浏览器实测无页面溢出，四个按钮点击区约87–101px宽、93–102px高，底栏61.11px。综合实际点击进入原接续学习位置并可退出；前端完整465/465通过。真机Safari待验收。封面目前仅绑定名称为“蓝宝书”的教材，其余教材保持中性占位，未增加上传功能。

2026-11-03 综合入口现已接通：用户后续明确要求先完成可验收功能，取代此前“综合暂不开放”的状态。缺接续题只限制对应语法进入队列，仍保留教材分母；已具备题目的内容可直接验收。首页正式读取综合 Round／完成数。详细行为与验收见 `comprehensive-learning.md`。

2026-11-03 学习首页视觉与综合学习定义：教材封面及右侧信息面板同步缩至 142px，高度比此前 188px 少 46px，保留标题、进度、说明和分类圈。综合学习以 `book_title` 的全部唯一语法为一轮，**包括没有 N 等级的卡**。每条语法顺序是含义题 → 无论答对或答错均展示该语法知识卡片 → 接续题；两种练习都答对才算这条语法完成。答错后继续下一项目，错项稍后再出现直到答对，重现须隔开其他内容，避免即时记忆。卡片／含义／接续单独入口不推进综合轮次。当前正式“蓝宝书”9 张已发布卡中 4 张缺已发布接续题，按用户选择暂不开放综合，待题目补齐后再实现并接入会话与进度；不把缺题卡或无等级卡排除在分母外。拼图目标另为每天累计 30 条，跨功能计数方式待明确。

2026-11-02 教材进度口径：用户明确规定“一轮”仅由综合学习完成同一教材全部等级的语法产生；卡片、含义、接续是辅助学习，不推进教材轮次。综合入口尚未实现，当前首页显示“综合待开放 · 0 / 当前教材语法数”，进度条为 0，不将已有辅助练习记录误算为教材完成。拼图目标为每天累计 30 条语法；跨功能去重及卡片完成事件待用户确认后实施。

2026-11-02 教材字段补充：正式卡片 `source.book_title` 表示教材名称，区别于页／课级 `source.display` 和导入任务标题 `source.document_title`。后台现有 25 张卡和 15 个解析任务已统一设为“蓝宝书”，12 份已生成的最终 JSON 也已补齐，修改前均有备份。首页优先按 `book_title` 聚合，旧卡缺失时暂按 `display` 回退。后台新建资料解析任务要求填写教材名称，卡片审核可编辑该值。教材／分类筛选练习、计划和真实进度仍待接入。

更新时间：2026-10-08
分支：`feat/app-learning-shell`
实现提交：`3833cde`
合并状态：未合并

## 用户成果

用户默认进入乡野学习首页，首次使用 N3，可通过五只羊选择并在本机记住 N1–N5。知识卡片、含义练习与接续练习采用左一右二布局并读取同一等级；三者进入沉浸页面。接续练习已接入正式发布接口和最小答题闭环，具体视觉仍待后续验收调整。

## 依赖与边界

依赖主分支的知识卡片、含义练习、Connection Exercise 1.0、预生成音频和两个学习端接口。不修改后台 Schema、发布规则、奖励、账户或学习记录。

## 验收

- 空地址和未知地址回到 `#/learning`；
- 等级默认 N3，合法选择可恢复，存储异常不阻断使用；
- 三项底部导航顺序和状态正确；
- 知识卡按 `source.level` 筛选，并保留原滑动、内部面板与滚动复位；
- 卡片页无底部导航，退出后等级不丢失；
- 含义练习直接继承共享等级，不出现二次等级选择，退出后等级不丢失；
- 接续练习继承共享等级，读取已发布快照，按稳定卡片 ID 关联等级并完成答题、反馈、解析与本轮完成；
- 标题与例句只播放后台已发布音频；切卡、切换面板和离开页面停止播放；
- 全局空、当前等级空、失败和重试状态明确；
- 完整前端自动测试通过；
- 合并前补充真实移动端尺寸人工验收记录。

2026-10-06 本机浏览器冒烟已验证：学习首页默认 N3；切换 N2 后进入知识卡片得到 5 张当前等级卡片，底部导航隐藏，左上角退出有效，刷新后仍保留 N2，页面控制台无警告或错误。此记录不替代 375px、390px、430px 与 iPhone Safari 验收。

2026-10-30 学习首页入口视觉调整（当前 `main` 工作区，未提交）：知识卡片、含义练习、接续练习改为三张并排的米白手绘面板，顶部以 CSS 麻绳串联。入口置于可横向滑动的轨道，后续新增入口可延续同一排列；原 `data-route`、共享等级和底部导航不变。自动测试覆盖轨道结构与横向布局。正式浏览器当前因既有账号会话被替换而跳转登录页，待用户登录后完成 375/390/430px 与真机 Safari 验收。

同日后续视觉需求已取代上述悬挂式入口：等级羊群下新增“书籍”区，按 N1–N5 展示不同的示意来源，横向滑动浏览，使用“更多”展开全部。封面为 CSS 占位方框，Round/数量为明确标注的示意信息；单选状态只用于 UI 预览，**没有接入正式来源筛选，也不改变卡片或练习题范围**。三个学习入口改为书籍区下方的并排练题按钮，保留原路由。正式教材身份目前没有稳定来源筛选合同，后续需与后台明确 `document_title` 与用户上传来源的稳定 ID、进度统计及筛选合同，再接入业务。

浏览器验收补充：本机正式入口登录后在 375×667、390×844、430×932 CSS px 检查了首页；书籍轨道可横滑，“更多”可展开，N1–N5 切换后示意书名随等级变化，N2 选中项在切至 N3 再返回后保留。三个练题入口分别加载正式卡片/题目，拼图奖励入口加载真实奖励页；底栏测得 61.11px，控制台无 error/warn。完整 Node 前端回归 463 项通过、0 失败。iPhone Safari 真机、非零安全区、正式来源筛选和进度数据仍未验收或接入。

同日书籍区二次视觉调整：移除包裹整组书籍的底板、边框和阴影，四张占位封面保持独立排列；书名与示意进度从每张封面内部移至封面下方的统一半透明信息带，随当前选中来源更新。375/390/430px 本机浏览器检查无页面纵向溢出，书籍仍可横向滑动，底栏高度一致，控制台无 error/warn。完整前端测试 464/464 通过；来源筛选和真机 Safari 状态不变。

同日遮罩位置微调：半透明信息带上移，与书籍封面底部重叠约 26 CSS px，文字仍位于独立的信息带中；375/390/430px 无首页纵向溢出，底栏约 61px，控制台无 error/warn。

同日信息带质感调整：移除 `backdrop-filter` 模糊，仅保留 `rgba(255,253,246,.68)` 半透明底色；正式页面计算样式确认模糊为 `none`，完整前端测试 464/464 通过。

同日信息带位置与形状调整：信息带下边缘与书籍封面下边缘精确对齐，圆角为 0。375/390/430px 浏览器测得下边缘差 0px，首页无纵向溢出。

同日横向中心线调整：前三本封面与下方三个练题按钮使用相同列宽和间距；375/390/430px 浏览器实测中心差不超过 0.02px，与底部导航对应入口中心差约 1px。第四本仍通过横向滑动或“更多”访问。

同日学习首页按用户参考图完成视觉更新：使用移除日历、水印和原羊群后的乡野拼贴底图；N1–N5 由五只可点击的羊表示，选中项使用深绿色标签和轮廓；知识卡片为左侧深绿高按钮，右侧为粉色含义练习和赭色接续练习。含义练习已整合为共享等级沉浸路由。完整 Node 回归为 146 项通过；浏览器实测 N2 直接开题、退出后等级保留、接续占位和底栏固定高度均正常。

2026-11-02 当前学习首页设计取代上述羊群与书架预览：从正式卡片 API 的 `source.display` 汇总当前教材名称、唯一语法数量和可选等级；由于现有 `display` 实际是页级来源，标题暂按原值展示，待后台提取调整为书名后再完善教材切换。教材面板包含占位封面、禁用的“修改”、待接入进度、轮次／数量／计划说明及 N1–N5 多选预选圈。当前预选仅改变首页视觉状态，**不筛选卡片、含义或接续练习**；练习继续使用已有共享等级与正式 API。下方改为综合／卡片／含义／接续四个并排入口；综合尚无业务路由，保持禁用。旧书架标题、封面轮播和羊群均已从首页结构移除。加载、失败、空数据时练习入口禁用，失败可重试。完整前端测试 `463 passed, 0 failed`；375×667、390×844、430×932 本机浏览器首屏无纵向溢出，底栏 61.11px；卡片与含义入口实际到达既有 N3 空数据页。iPhone Safari 真机与非零安全区仍待验收。
# 2026-11-05 教材切换

学习首页的“切换”打开已发布教材选择面板，当前项有明确标记。教材选择按账号保存在本机；刷新和直接进入学习路由会恢复有效选择，教材下架时回退有效教材。等级多选仍按教材保存；卡片、含义、接续使用所选教材和等级，综合使用所选教材整本。首页进度只读取当前教材正式综合轮次，切换不传重开参数。选择面板的卡数按父卡去重，首页进度按正式语法用法单元返回值显示。
# 2026-11-09 教材封面入口

首页当前教材封面可进入整本教材语法列表（已学、未学、收藏），含义逐条揭示，支持错次降序和按列表顺序浏览详情。详见 [交接](../handoffs/textbook-grammar-list-2026-11-09.md)。浏览不创建练习会话、不改变轮次或学习完成状态。


2026-11-11：首页今日目标圆圈由16px缩至12px，描边1px，完成勾选同步缩至约9.6px，保留文字居中。空圈／勾选两态390px浏览器实测通过，相关前端2项通过；样式版本20261111-daily-goal-marker，未改数据。
