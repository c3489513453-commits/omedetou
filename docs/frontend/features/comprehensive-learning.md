2026-11-05 四个学习入口统一完成页、接续答对推进与点击详情调整待验收：新增components/practice-complete.js作为公共结束页，综合／知识卡片／含义／接续全部复用“練習は終わりました”与粉红“おめでどう”、唯一“返回首页”按钮，沿用上一轮居中样式。各入口进入结束页播放一次现有完成提示音，重绘不重复播放，遵守声音开关与音量。知识卡片最后一张继续向前滑动（手从左到右，或键盘ArrowRight）进入结束页，取代绕回第一张，下一次从首页进入重新从第一张浏览；不新增辅助卡片计入教材轮次的规则。综合当前可学队列结束也使用统一结束页，仍保留后台finished／missing及教材轮次判定；缺题未完成教材时不新建轮次。真正整轮完成后，用户再次从首页点击综合，调用既有restart=true正式接口开始下一轮，避免取消结果页重开按钮后无法继续学习。

2026-11-05 拼图综合日期统计：综合state JSON新增study_dates按上海日期记录真正完成的unit IDs，restart保留；API /api/learning/puzzles/{month}新增calendar[].grammar_completed（当天去重）、month_grammar_completed（本月去重）、grammar_statistics_complete。只统计综合双阶段通过，不汇总辅助题数。旧记录无日期时返回null，前端显示“—”；study_dates_unknown_through标记历史缺口截至日期，后续月份不沿用未知日期假数据。学习天数继续复用learning_days_total，奖励规则不变。详见项目总交接2026-11-05拼图日期统计条目。

正式接续defer模式首次干净答对显示450ms正反馈后自动保存、进入下一题；答错仍停留题面提示，随后答对进入详情并自动播放标题音频。点击详情非内部控件区域（或Enter／空格）回同一道已作答题面；点击题面非控件区域或中间语法框可查看详情，保留未答前看详情视为提示的规则。详情和作答页均复用connection-swipe-card手势：向右为下一题，向左回看上一已完成题的作答页面；未答详情右滑回本题，已答需复习详情／题面右滑将此语法放队尾等待干净重答，首次错误归属保留。回看详情点击返回对应历史作答页，不提交答案；详情音频、例文等控件不触发卡片切换。完成保存失败、错题保存失败和认证处理保持原检查，未直接写入正式用户记录。

本轮代码文件：frontend/components/practice-complete.js（新增）、meaning-practice.js、connection-practice.js、frontend/app.js、frontend/lib/comprehensive-app.js；测试文件frontend/tests/app-controller.test.js、connection-learning.test.js、comprehensive-render.test.js。相关功能文档与项目总交接同步更新，既有样式／数据合同／后端无修改。新增目标行为先失败（.tmp/all-completion-red.txt、comprehensive-end-red.txt、comprehensive-reentry-red.txt）；更新旧结果文案及已取消的手动推进断言，仍验证错误保存／最终保存失败重试及不重复写入；最终node --test frontend/tests/*.test.js为523通过、0失败（.tmp/four-end-final.txt），git diff --check通过。真实产品浏览器控制当前不可用，375/390/430px及iPhone Safari、实际音效未复验，不以测试数据或独立展示页冒充验收。验收路径：首页分别进入四个入口→完成当前内容→统一结束页→返回首页；接续另检查首次答对推进、错后答对详情、点击往返、详情左右滑动与队尾重练。页面内队尾／回看顺序不跨刷新持久化，仍按后台待答项恢复。工作树D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留已有未提交修改，未提交、未合并、未发布。

# 教材综合学习

2026-11-03 译字留白／接续详情／答题音效：翻译圆圈维持17px、中线对齐不变，内部“译”字号由13.6px降到11.2px，约44px点击区不变。共享音频播放器新增feedback方法，使用本地生成的轻柔正确升音／错误降音WAV，服从声音总开关与音量，切换路由会停止；综合、独立含义和独立接续接入，历史回看不播放答题音效。综合含义／接续作答后选项着色并显示√/×，停顿700ms后保存／继续；保存锁阻止重复点击。知识卡滑动不播放答错音。综合接续语法气泡接入详细语法卡，详情复用右侧剪影与正式卡片；未作答看详情右滑回原题，不跳过题目或写进度。独立接续原有点击详情和答错提示／答对停留流程保留。新增资产frontend/assets/audio/answer-correct.wav、answer-wrong.wav（各15404字节，24000Hz单声道）；dev-server仅增加这两份音效白名单与audio/wav类型，重启本机4173预览生效。变更涉及frontend/styles/app.css、frontend/app.js、frontend/lib/audio-player.js、frontend/lib/comprehensive-app.js、frontend/dev-server.mjs及audio-player／app-controller／connection-learning／comprehensive-render／layout-contract／dev-server测试和本条两份说明文档。先验证新行为测试失败再实现；完整`node --test frontend/tests/*.test.js`511通过，日志`.tmp/answer-feedback-full.txt`。本轮后端未改动、未重跑。真实预览两份音效均HTTP200且audio/wav；综合当前含义答对后观察到选项锁定与短暂停顿，随后可学进度5/8（其中3条仍等待接续补题），没有重置账号。独立接续点击语法气泡已进入详情且右滑回原题；综合详情与700ms先反馈后提交由专项测试覆盖。继续检查独立接续答错时，正式账号被另一设备登录，跳转登录页，错题保存未确认成功；未强制重新登录或绕过认证，之后的真实答错音效／多宽度检查未完成。iPhone Safari真机未测；没有宣称真人听音验收通过。基础与当前HEAD为db1fc0aa8595ed44f4b59f98a70a0f0fc7342190，main工作树D:/02日语/おめでどう，保留其它未提交修改。本轮未提交／合并／发布。


2026-11-03 综合统一仅右侧卡片剪影：公共renderCardStage支持neighbors:'next'，原有布尔配置行为不变；综合知识卡简览／详情、含义题、接续题及其回看统一传入单侧配置，即使综合含义当前只有一题也显示右侧剪影。左侧装饰节点不渲染，不展示未来题目内容。独立知识卡与辅助练习保持原样。修改`frontend/components/page-shell.js`、`frontend/components/meaning-practice.js`、`frontend/components/connection-practice.js`、`frontend/lib/comprehensive-app.js`、`frontend/tests/comprehensive-render.test.js`以及综合说明和本交接文档。先验证旧实现的三阶段／详情剪影断言失败，再实现；完整前端`node --test frontend/tests/*.test.js`505通过，日志`.tmp/comprehensive-right-only-full.txt`。本轮无后端修改，未重跑后端。真实API综合接续页面375/390/430px均left=0/right=1、无横向溢出，未作答向右滑动仍停留原题，进度1/8不变；控制台error/warn为空。未答题或直接写入后台数据。截图`.tmp/comprehensive-right-only-390.png`。知识卡／含义及回看由组件回归测试覆盖；iPhone Safari真机未测。页面保留待答接续题供验收。工作树`D:/02日语/おめでどう`、分支main，基础与当前HEAD仍为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`。保留所有原有未提交修改；本轮未提交／合并／发布。


2026-11-03 综合双向回看／翻译按钮对齐：`frontend/lib/comprehensive-app.js`在本次页面会话内保存成功提交后的已访问阶段快照，知识卡、含义与接续均支持手指从右往左回看、从左往右返回后续页面；当前未答练习不能靠右滑跳过。历史题选项禁用，保留所选状态，继续当前学习时只提交当前项目，进度保持服务端当前值；知识卡查看详情不推进进度。队列末尾完成页也可回看。回看列表仅存在于本次挂载，刷新／退出重进后恢复服务端当前进度，不恢复本地历史；不新增数据合同或后台历史表。保存失败不加入历史。`frontend/styles/app.css`把翻译圆钮由26.4px缩到17px，译字与翻译文字同为13.6px，与首行19.72px行框中线相差约0.01px；伪元素保留约44.2px点击范围。综合翻译开关同步aria-expanded及标签。共享接续卡片同步样式。新增`frontend/tests/comprehensive-render.test.js`回看／回到当前／禁用历史作答／无重复保存测试，`frontend/tests/layout-contract.test.js`更新翻译尺寸对齐断言；均先验证旧实现失败。完整前端`node --test frontend/tests/*.test.js`505通过，日志`.tmp/comprehensive-back-translation-full.txt`；本轮无后端改动，未重跑后端。正式综合验证：当前接续作答后下一知识卡；从接续向左回到刚做过的含义且选项禁用，向右返回原接续，进度保持1/8。375/390/430px翻译按钮均17px、首行中线对齐、无横向溢出，控制台无error/warn，截图`.tmp/comprehensive-translation-aligned-390.png`。验收产生1次接续正确与1次含义正确的正常学习记录，没有直接编辑正式数据；当前停在待作答接续供用户验收。iPhone Safari真机未测。修改文件为上述两个代码文件、上述两份测试及综合说明／总交接文档。工作树`D:/02日语/おめでどう`，分支main，基础与当前HEAD为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`，保留原有未提交修改；本轮未提交、合并或发布。


2026-11-03 综合知识卡默认简览与相邻剪影：`frontend/lib/comprehensive-app.js`复用renderGrammarPreview、renderGrammarCard和renderCardStage，新语法知识卡阶段默认只显示名称、读音／播放及粉色释义；点击卡片或Enter/空格在简览和详情间切换，音频按钮与例文面板不触发切换。两种状态使用知识卡浏览公共外框和相邻卡剪影。保留右滑继续，不增加继续按钮；查看详情不写入进度、不重播读音。`frontend/styles/app.css`增加综合卡框的纵向触摸滚动与键盘焦点样式；`frontend/tests/comprehensive-render.test.js`增加默认简览、两侧剪影、点击切换、无保存／无重播回归断言。先验证旧实现测试失败，再实施；完整前端`node --test frontend/tests/*.test.js`为504通过，日志`.tmp/comprehensive-preview-full.txt`。本轮没有后端代码改动，未重跑后端；上一轮完整后端577及20子测试通过。正式API页面在375/390/430px中简览及详情均有2个相邻剪影、无横向溢出，切换前后进度均0；控制台error/warn为空。截图`.tmp/comprehensive-preview-390.png`与`.tmp/comprehensive-detail-neighbors-390.png`，验收路径：首页→综合→简览→点击语法标题看详情→再点击返回简览。页面保留简览状态，未替用户滑动或作答以推进进度。iPhone Safari真机未测。工作树`D:/02日语/おめでどう`、分支main、基础与当前HEAD为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`，保留其它既有未提交修改，本轮未提交／合并／发布。


本次最终验证：完整前端`node --test frontend/tests/*.test.js`为503通过；完整后端`.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/card-first-pytest -p no:cacheprovider`为577 passed、20 subtests passed（196.66秒）。后端专项6通过；日志`.tmp/card-first-full-frontend.txt`、`.tmp/card-first-full-backend.txt`。工作树`D:/02日语/おめでどう`、分支main、基础与当前HEAD仍为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`。本轮代码与测试改动为`frontend/app.js`、`frontend/lib/comprehensive-app.js`、`src/omedetou_admin/comprehensive.py`、`frontend/tests/app-controller.test.js`、`frontend/tests/comprehensive-render.test.js`、`tests/admin/test_comprehensive.py`，以及本条所在三份说明文档。未提交、未合并、未发布。


2026-11-03 含义自动读音／综合知识卡前置：含义题每次进入新语法自动播放标题音频，即使autoplay_title_audio设置关闭，仍遵循sound_enabled和volume；同题选项反馈重绘不重复播放。综合通过onPresent复用音频播放器。新语法顺序改为知识卡→含义→接续；知识卡右滑继续，不新增继续按钮。服务端introduced保存已展示卡片，错项队尾只重做未通过项目；兼容原来的知识卡中途进度，不清空已通过记录。缺接续题的语法仍等待补题。先补回归测试，旧实现含义自动播放及新学习顺序均失败，再实施修改。完整前端503通过，后端综合专项6通过。正式页面：综合知识卡右滑→含义的播放按钮aria-pressed=true；独立含义首次进入与下一语法均观察到播放状态，作答与右滑正常；375/390/430px综合含义无横向溢出，控制台无error/warn。当前账号原已通过接续，因此综合含义通过后正常保留完成进度；新建完整顺序由后端接口测试覆盖。截图`.tmp/card-first-comprehensive-390.png`、`.tmp/meaning-autoplay-next-390.png`。iPhone Safari真机未测，浏览器首次播放仍受系统媒体策略约束。测试通过正常学习接口产生作答／知识卡继续记录，没有直接编辑正式教材数据。本轮未提交／合并／发布。


本次最终验证：完整前端502通过；完整后端`.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/comprehensive-tail-pytest -p no:cacheprovider`为576 passed、20 subtests passed（213.38秒），日志`.tmp/comprehensive-tail-python-full.txt`；`git diff --check`无补丁错误。

2026-11-03 综合详情与重练调整：移除知识卡阶段底部“继续学习／继续答题”按钮，复用辅助卡片手势，手指从左往右滑动或聚焦卡框后按右方向键继续；音频和例文内部横滑保持原交互。服务端错误项目直接排到待练队列末尾，取消时间和项目间隔门槛，兼容旧保存队列。专项后端5通过，完整前端502通过；正式API详情在375/390/430px无继续按钮、无横向溢出，原生右滑已进入下一待练项目，控制台无警告／错误。截图`.tmp/comprehensive-no-continue-390.png`。真机Safari未测。本轮未提交／合并／发布。

2026-11-03 顶部复用公共top-bar.js，与知识卡片相同的返回图标／进度条／图层图标，移除右上角上一语法可见文字。含义新两栏卡牌也用于综合含义阶段；综合三阶段继续显示教材进度，接续答题业务不变。完整前端489通过，正式API三种手机宽度验收通过。详见本次项目完整交接记录。

2026-11-03 综合的含义、知识卡片、接续三阶段顶部统一共用圆角进度条；通过显式参数保留教材完成数／总数，避免单题含义组件误显示0/1。正式当前接续阶段为2/8，在375/390/430px均无横向溢出。辅助含义／接续及其复习顶部同步使用同一组件，业务和记录未变。完整前端475通过，Safari真机未测。

验证记录：`node --test frontend/tests/*.test.js` 为 464/464；`.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/comprehensive-pytest-full2 -p no:cacheprovider` 为 573 passed、20 subtests passed。最后并发／完成快照调整后专项16/16，末张知识卡继续之前禁止下一轮的保护专项4/4。`git diff --check` 无补丁错误。三个阶段均已在375/390/430px核对无横向溢出；知识卡继续按钮和接续选项均在视口内。控制台无error/warn。未提交、未合并、未发布。

2026-11-03：路由 `#/learning/comprehensive`，从学习首页“综合”进入。复用正式学习卡、含义选项生成器、知识卡片组件、接续题组件、音频与设置；三个辅助入口保留独立会话。

每个教材轮次包含正式 API 返回的全部语法用法，包括无 N 等级的卡。顺序是知识卡 → 含义题 → 接续题；含义与接续答错均停留当前题，允许继续作答；含义答对才进入接续，接续答对才进入下一条语法。该用法的含义与接续均答对后计入教材进度。答错不改变队列顺序，也不增加完成数。旧进度中的 due/after 字段不再阻挡重练。缺正式接续题的语法暂不进题目队列，仍保留在总量内，补题后重新进入时会补入；不将部分可学内容完成误报为全教材完成。

服务端保存每个用户、教材的当前轮次、队列、知识卡阶段、已通过项目和版本号。刷新或退出后重进可恢复，重复／旧版本提交返回 409，前端提供重新加载恢复。全教材完成后可显式开始下一轮。已完成轮次的内容快照不会因新增卡片被重新打开；下一轮采用新教材内容。清空学习数据和账号删除同时清理综合记录。

首页从正式综合服务读取 Round、已完成数和进度条；计划和教材选择编辑尚未实现。N 等级圈仍为预选 UI，本轮综合始终按全教材运行。综合不调用单项练习的整轮发奖函数；每日 30 条的拼图新规则仍需另行完成跨功能计数合同。

验收路径：正式首页 → 综合 → 选择含义 → 知识卡 → 向右滑动 → 接续题。早期真实数据验收曾采用错题队尾重练；2026-11-09 已改为错题原地重答，隔离接口与浏览器验证含义/接续连续答错、刷新恢复、答对推进。该 1/8 是本轮浏览器验收操作产生的账号学习记录。375/390/430px 含义题均无横向溢出，选项点击高度至少 52px；iPhone Safari 真机尚未验收。


## 2026-11-10：未就绪与完成状态分开

截图中的「当前可学内容已完成 0/1」实际是含义题无法凑齐三个不同干扰项。旧备用分支误用了完成标题且没有正式结果页布局；另一个无 task 的分支也未检查 finished，可能将待补齐内容误显示为祝贺结束。

改为仅在无任务且服务端 finished 为真时显示共享祝贺页并播放完成音效。含义选项不足、内容变更、未结束但暂无任务以及加载/保存失败使用符合现有配色的暂停页：说明原因、显示已完成数量、提供返回首页与重新加载。不会跳题、提交通过、增加完成进度或重开轮次。重新加载通过 App 清除教材及接续缓存并重新挂载，从服务端恢复进度，同时重新读取教材内容。

验证：新增不足选项、未结束无任务、重试刷新内容三个回归用例；原有完成与滑动测试保留。前端完整 632 项通过（`.tmp/comprehensive-paused-node-final.txt`）。Chromium 手机尺寸检查暂停页不庆祝、按钮完整显示、重试不重开轮次、首页操作正常、真实完成保留祝贺页，脚本错误 0、数据库写入 0；截图 `.tmp/comprehensive-paused-mobile.png` 与 `.tmp/comprehensive-finished-mobile.png`。仅前端修改，无服务重启或正式数据改动。


### 后续用户调整：统一结束页

按最新要求，含义选项不足或暂无任务时直接复用其它练习的共享祝贺结束页，只保留返回首页，不展示原因、数量和重新加载。仅调整呈现，仍不提交答题通过、不调用完成回调、不更改进度或轮次。实际加载/保存错误保留重试能力。完整前端 632 项通过；Chromium 检查共享结束页、单个首页按钮、无原因提示及正常返回，进度写入 0。资源版本 20261110-comprehensive-ending。

## 2026-11-10：综合每日语法批次与每轮错次

每日计划按同教材、规范化语法标题去重计数，不按用法卡数计数；同语法的全部用法仍须完成各自启用的学习环节，才算完成一条语法。服务端在原 ComprehensiveRound.state JSON 中增加 grammar_keys、daily_progress（上海日期、当天开始时已完成语法基线、当天完成语法）、daily_batch、daily_goal（保存计划）及 wrong_grammars；不需要数据库迁移。既有 passed、introduced、learned_units、number 与 study_dates 保留。

开始接口新增 new_batch（默认 false）：初次进入会建立计划批次；完成本批后停在共享结束页；用户重新从首页点击综合，传 new_batch:true，按相同保存计划量再选剩余语法，轮次不变。日计划末尾不足时按剩余语法封顶，完成数增长不会缩小当日目标。只有整本本轮真正完成后才允许 restart:true。失败后重新加载传 new_batch:false，不会把失败恢复误当作追加练习。原 total/completed/finished 仍是用法总数、用法完成数、整轮完成；新增 grammar_total/grammar_completed/grammar_remaining、round_finished、batch_total/batch_completed/batch_finished、daily_target/daily_completed/daily_goal_reached 与 daily_plan_goal。学习教材目录保留 daily_goal 供原计划编辑器使用，daily_target 为按当天基线封顶的实际目标；首页使用 daily_target、grammar_* 显示空圆圈／达标勾选、今日完成／目标、教材剩余数量。读取教材目录不建立或推进批次。

综合含义或接续出现第一次错误时，将该语法的规范化分组键写入本轮 wrong_grammars，并在同一乐观版本检查事务中写入一条规范化代表用法的 UserWrongAnswer。连续错答、其它环节或其它用法再错均不再加数；下一轮可再加一次。知识卡浏览的 correct:false 表示继续，不记错误；旧版本或其它用户请求不会写错次。辅助练习原有错次规则保持独立。教材列表继续使用原 source card 身份，收藏／详情不变，既有错次排序可直接读取唯一代表记录。

隔离验证覆盖同名三用法去重、连续与跨环节错误、旧版本重放、下一轮再计数、卡片滑动不记错、每天目标与额外批次、日期跨天、末尾不足封顶，以及旧教材增补／日期保留。浏览器使用正式生产组件和模拟进度响应验证 390px 空圆圈→勾选、批次共享结束页、返回后显式加练且轮次不变，脚本错误 0、服务端写请求 0；截图 .tmp/daily-goal-unchecked-390.png、daily-goal-checked-390.png、daily-batch-finished-390.png、daily-extra-batch-390.png，报告 .tmp/daily-learning-browser-report.json。未重启主服务，未改正式账号数据。
