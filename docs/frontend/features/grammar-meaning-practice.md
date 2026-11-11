2026-11-05 含义／接续选项区底色统一：从用户最新参考图提取选项区浅暖灰#EDE9E6，更新公共--color-surface-neutral，并让含义与接续的答案区域共同使用该令牌（综合对应阶段同步生效）。选项按钮仍为图中米白#FAF7F1，选中／正误反馈保持原样。修改frontend/styles/tokens.css、app.css及frontend/index.html样式缓存版本；未改答题逻辑或后端。node --test frontend/tests/*.test.js为523通过、0失败（.tmp/answer-surfaces-full.txt），git diff --check通过。当前无真实浏览器控制，375/390/430px及Safari未复验；正式路径学习首页→含义／接续可刷新查看。工作树D:/02日语/おめでどう、main，HEAD仍db1fc0a，保留既有修改；未提交、未合并、未发布。用户授权此类调整直接推进，无需另行确认。

2026-11-06 最新：含义答案使用自然高度，长选项向上借用题干空间，不再出现答案滚动条；375×667／390×844／430×932验证完整显示。未归档材料随任意所选等级一起练习。完整前端570通过，详见 [最新交接](../../backend/handoffs/material-levels-and-practice-stability-2026-11-06.md)。

2026-11-06：答错后答对展示详情，向右滑动直接完成当前题并进入下一题；最后一题进入完成页，不再强制排回队尾重做，首次答错记录保留。566项前端测试通过，真实浏览器右滑与末题保存已验证。详见 [本轮反馈修复](../handoffs/practice-feedback-and-cover-upload-2026-11-06.md)。

2026-11-05 统一结束页返回按钮上移：将结束页底部留白由max(1rem,安全区)增至max(3rem,安全区)，常规预览按钮上移约32px，不再贴底；四个入口共用，保留按钮大小、返回行为和完成音效，短屏仍可滚动。修改frontend/styles/app.css、frontend/index.html缓存版本及本说明／总交接。node --test frontend/tests/*.test.js为529通过、0失败（.tmp/completion-button-spacing-full.txt），git diff --check通过。375/390/430px及Safari真实画面本轮未复验，刷新进入结束页可查看。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0a；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 四个学习入口结束页参考样式重排：公共practice-complete.js新增柔和圆角双层烟花徽章（复用用户learning-fireworks.svg，以主题灰绿单色遮罩显示，小粉色星点）、小号结束说明、粉红大字“おめでどう”、鼓励语与品牌落款。米白页面使用细微点状纹理；信息组居中，唯一“返回首页”宽按钮独立放在页面底部，保留安全区，短屏／大字号可纵向滚动。鼓励语采用“今日も一歩前へ。よく頑張りました！”，不在缺乏计划／目标数据时声称已完成当日目标。四个入口通过既有公共组件同步生效，保留现有完成音效、选项退出动作及正式保存逻辑，无额外领奖／数据写入。

修改frontend/components/practice-complete.js、frontend/styles/app.css、frontend/index.html样式缓存版本、frontend/tests/meaning-practice-render.test.js及本说明／完整交接。新增结构要求先失败（.tmp/completion-redesign-red.txt）；完整node --test frontend/tests/*.test.js为527通过、0失败（.tmp/completion-redesign-full.txt），git diff --check通过。用公共结束组件本地fixture在361×615（对应参考比例）、375/390/430×844的iframe生成Chrome截图.tmp/completion-redesign-361.png／375.png／390.png／430.png；检查徽章、文字和底部按钮布局。组件视觉检查不代替正式API真实账号流程验收，iPhone Safari仍未实测。真实路径学习首页→任一四个入口→结束页→返回首页。D:/02日语/おめでどう现有main工作树，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留其它未提交修改，本轮未提交、未合并、未发布。

2026-11-05 四个学习入口统一完成页、接续答对推进与点击详情调整待验收：新增components/practice-complete.js作为公共结束页，综合／知识卡片／含义／接续全部复用“練習は終わりました”与粉红“おめでどう”、唯一“返回首页”按钮，沿用上一轮居中样式。各入口进入结束页播放一次现有完成提示音，重绘不重复播放，遵守声音开关与音量。知识卡片最后一张继续向前滑动（手从左到右，或键盘ArrowRight）进入结束页，取代绕回第一张，下一次从首页进入重新从第一张浏览；不新增辅助卡片计入教材轮次的规则。综合当前可学队列结束也使用统一结束页，仍保留后台finished／missing及教材轮次判定；缺题未完成教材时不新建轮次。真正整轮完成后，用户再次从首页点击综合，调用既有restart=true正式接口开始下一轮，避免取消结果页重开按钮后无法继续学习。

正式接续defer模式首次干净答对显示450ms正反馈后自动保存、进入下一题；答错仍停留题面提示，随后答对进入详情并自动播放标题音频。点击详情非内部控件区域（或Enter／空格）回同一道已作答题面；点击题面非控件区域或中间语法框可查看详情，保留未答前看详情视为提示的规则。详情和作答页均复用connection-swipe-card手势：向右为下一题，向左回看上一已完成题的作答页面；未答详情右滑回本题，已答需复习详情／题面右滑将此语法放队尾等待干净重答，首次错误归属保留。回看详情点击返回对应历史作答页，不提交答案；详情音频、例文等控件不触发卡片切换。完成保存失败、错题保存失败和认证处理保持原检查，未直接写入正式用户记录。

本轮代码文件：frontend/components/practice-complete.js（新增）、meaning-practice.js、connection-practice.js、frontend/app.js、frontend/lib/comprehensive-app.js；测试文件frontend/tests/app-controller.test.js、connection-learning.test.js、comprehensive-render.test.js。相关功能文档与项目总交接同步更新，既有样式／数据合同／后端无修改。新增目标行为先失败（.tmp/all-completion-red.txt、comprehensive-end-red.txt、comprehensive-reentry-red.txt）；更新旧结果文案及已取消的手动推进断言，仍验证错误保存／最终保存失败重试及不重复写入；最终node --test frontend/tests/*.test.js为523通过、0失败（.tmp/four-end-final.txt），git diff --check通过。真实产品浏览器控制当前不可用，375/390/430px及iPhone Safari、实际音效未复验，不以测试数据或独立展示页冒充验收。验收路径：首页分别进入四个入口→完成当前内容→统一结束页→返回首页；接续另检查首次答对推进、错后答对详情、点击往返、详情左右滑动与队尾重练。页面内队尾／回看顺序不跨刷新持久化，仍按后台待答项恢复。工作树D:/02日语/おめでどう，main，基础及当前HEAD仍db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留已有未提交修改，未提交、未合并、未发布。

2026-11-05 含义练习完成页文案、居中排版与音效待验收：正式含义练习结果页仅显示两行“練習は終わりました”“おめでどう”（主题粉红色）及一个“返回首页”按钮，整体水平和纵向居中；移除原等级／计数／奖励文字、重新开始按钮及底部重复品牌字。按钮复用choose-level退出流程，在正式App返回学习首页；独立等级练习入口保留返回等级选择的语义。进入完成页时通过现有本地answer-correct.wav播放轻柔完成提示音，复用声音总开关与音量，替换之前播放，页面重绘不重复触发。不改变答题完成保存、教材轮次或拼图奖励的后台规则，未写入账户记录；本轮仅调整截图对应的含义结果页，接续和综合结束状态未修改。

修改文件：frontend/components/meaning-practice.js、frontend/meaning-practice-app.js、frontend/app.js、frontend/lib/audio-player.js、frontend/styles/app.css、frontend/index.html（CSS版本），frontend/tests/meaning-practice-render.test.js、meaning-practice-app.test.js、app-controller.test.js、audio-player.test.js，以及本功能说明和完整项目交接。目标测试先失败，记录.tmp/meaning-result-red.txt；相关四组测试123通过，最终node --test frontend/tests/*.test.js为519通过、0失败（.tmp/meaning-result-full.txt），git diff --check通过。未改后端。当前浏览器自动化不可用，未以独立展示页面代替真实产品验收；375/390/430px及iPhone Safari真机、完成音效实际听感待用户验收。验收路径：学习首页→含义→完成最后一道语法→检查两行文字／粉红色／居中布局与完成声音→返回首页。自动播放仍受浏览器策略及系统静音设置限制。工作树D:/02日语/おめでどう，main，基础及当前HEAD为db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；保留已有修改，未提交、未合并、未发布。

2026-11-05 含义练习答题／详情／回看规则调整待验收：正式学习入口首次干净答对，保留450ms答对反馈后自动进入下一题，不再显示详情。答错保持题面提示，之后答对才显示详情；进入详情强制自动播放该语法标题音频（仍尊重声音总开关与音量，不自动连播例句）。点击详情空白或文字区域、或聚焦后按Enter／空格，返回同一道题的已作答页；音频按钮、例文内部交互不触发返回。题面只读，继续右滑将此题移到队尾，保留后续干净重答要求。右向左回看统一显示作答页面及正确选项，不能重复提交或跳过当前未答题；会话内保留错题轮转的回看顺序，恢复后端会话时恢复已完成题的只读历史。旧复用控制器非defer模式保持兼容，综合与接续规则未改。

本轮修改：frontend/meaning-practice-app.js、frontend/components/meaning-practice.js、frontend/app.js、frontend/tests/meaning-practice-app.test.js、frontend/tests/app-controller.test.js，以及本功能说明和项目完整交接文档。修改前专项36通过；目标行为先失败（三项失败见.tmp/meaning-flow-red.txt），实施后专项99通过；最终完整前端node --test frontend/tests/*.test.js为517通过、0失败（.tmp/meaning-flow-full.txt，已在允许访问本机测试服务后重跑，首次受限运行EACCES不作为通过结果）。未更改后端、数据合同或正式账户记录。浏览器自动化控制当前不可用，未执行真实产品或375/390/430px及iPhone Safari验收；待用户从学习首页→含义，按首次答对／错后答对→详情点击返回／左右回看验收；浏览器自动播放仍受系统策略和静音设置影响。历史回看顺序在刷新后仅恢复后端已完成题，未完成错题的页面内顺序不持久化。工作树D:/02日语/おめでどう，main，基础及当前HEAD均db1fc0aa8595ed44f4b59f98a70a0f0fc7342190；已有未提交修改全部保留，无暂存／冲突文件，本轮未提交、未合并、未发布。

# 语法含义四选一练习功能状态

本次最终验证：完整前端`node --test frontend/tests/*.test.js`为503通过；完整后端`.venv/Scripts/python.exe -m pytest tests -q --basetemp D:/02日语/card-first-pytest -p no:cacheprovider`为577 passed、20 subtests passed（196.66秒）。后端专项6通过；日志`.tmp/card-first-full-frontend.txt`、`.tmp/card-first-full-backend.txt`。工作树`D:/02日语/おめでどう`、分支main、基础与当前HEAD仍为`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`。本轮代码与测试改动为`frontend/app.js`、`frontend/lib/comprehensive-app.js`、`src/omedetou_admin/comprehensive.py`、`frontend/tests/app-controller.test.js`、`frontend/tests/comprehensive-render.test.js`、`tests/admin/test_comprehensive.py`，以及本条所在三份说明文档。未提交、未合并、未发布。


2026-11-03 含义自动读音／综合知识卡前置：含义题每次进入新语法自动播放标题音频，即使autoplay_title_audio设置关闭，仍遵循sound_enabled和volume；同题选项反馈重绘不重复播放。综合通过onPresent复用音频播放器。新语法顺序改为知识卡→含义→接续；知识卡右滑继续，不新增继续按钮。服务端introduced保存已展示卡片，错项队尾只重做未通过项目；兼容原来的知识卡中途进度，不清空已通过记录。缺接续题的语法仍等待补题。先补回归测试，旧实现含义自动播放及新学习顺序均失败，再实施修改。完整前端503通过，后端综合专项6通过。正式页面：综合知识卡右滑→含义的播放按钮aria-pressed=true；独立含义首次进入与下一语法均观察到播放状态，作答与右滑正常；375/390/430px综合含义无横向溢出，控制台无error/warn。当前账号原已通过接续，因此综合含义通过后正常保留完成进度；新建完整顺序由后端接口测试覆盖。截图`.tmp/card-first-comprehensive-390.png`、`.tmp/meaning-autoplay-next-390.png`。iPhone Safari真机未测，浏览器首次播放仍受系统媒体策略约束。测试通过正常学习接口产生作答／知识卡继续记录，没有直接编辑正式教材数据。本轮未提交／合并／发布。


2026-11-03 含义提示出现时位置稳定修复待验收：提示槽始终预留clamp(3.5rem,9svh,4.5rem)固定弹性基准，出现例句时在槽内显示／滚动，不再挤压语法标题与读音。选项的对错标记列固定1rem，防止新增×／√后文字换行导致选项高度及垂直位置变化。仅修改frontend/styles/app.css和layout-contract.test.js，不改答题规则与API。目标回归先失败，完整node --test frontend/tests/*.test.js为501通过、0失败，日志.tmp/meaning-stable-hint-full.txt。真实正式页面がきっかけで错误选项触发提示，375×667、390×844、430×844逐一比较提示出现前后：标题位移0px、读音位移0px、四个选项位移均0px、选项高度变化均0px；无横向溢出，控制台无error/warn。正常产生该题一次错答记录，未手工修改资料或题目。截图.tmp/meaning-stable-hint-390.png。Safari真机未测；main工作树D:/02日语/おめでどう，HEAD db1fc0a，本轮未提交／未合并／未发布，其他未提交改动保留。

2026-11-03 整张卡片手势方向统一（取代前文左滑下一题）：用户指定从左向右滑动为下一张／继续，从右向左滑动回看上一张。原知识卡片此前也是相反方向，现与含义卡牌、接续详情一起调整。新增navigation.js的resolveCardSwipe，整卡使用新函数，卡内例文／注意继续使用原resolveSwipe，防止扩大修改范围。键盘左右键语义不变。更新frontend/app.js、lib/meaning-card-navigation.js及导航／卡片控制器／含义手势／接续回归。新方向测试先失败，完整node --test frontend/tests/*.test.js为492通过、0失败，日志.tmp/swipe-direction-full.txt。正式390px浏览器确认知识卡右滑1/4→2/4、反滑2/4→1/4；含义历史详情右滑回当前得る选择题，控制台无error/warn，不提交答案。接续详情方向由回归验证。布局未改，沿用既有375/390/430px验收；Safari真机未测。工作树D:/02日语/おめでどう，main，HEAD db1fc0a，本轮未提交、未合并、未发布。

2026-11-03 含义提示顺序纠正（取代上一条含义答错即详情）：上一轮误将含义的错误选项直接切换到详情，现恢复为错答保留当前选择题、显示例句提示并继续作答，连续多次错答也不自动打开详情；只有选对后才进入详情。详情左滑继续：本次曾错答的题目移队尾而不计完成，后续干净答对并看完详情后才保存完成；首次错误记录保留。详情返回学习首页不变，接续本轮未改。修改frontend/meaning-practice-app.js及含义控制器回归；目标测试先失败，完整node --test frontend/tests/*.test.js 491通过、0失败，日志.tmp/meaning-hints-verified.txt。真实正式页面得る错答后仍显示四选项及例句提示，选对后才出现详情，控制台无error/warn。尚未提交、未合并、未发布，main HEAD仍db1fc0a。

2026-11-03 辅助练习错题队尾与详情出口调整待验收：正式App及独立含义浏览器入口启用deferWrongAnswers模式，保留复用控制器旧调用兼容默认。含义答错即展示详情，详情左滑将当前错误题从待答位置移到队尾，展示下一道选择题，不计完成；之后答对才推进并保存，首次错误归属保留。详情左上角choose-level在嵌入App回学习首页。接续同样答错即详情，左滑移队尾、错误记录独立保存；失败时有可重试提示且不允许静默推进，首次错误标志随重排保留。正确项仍按既有保存接口完成，综合学习逻辑不变。修改frontend/meaning-practice-app.js、components/meaning-practice.js、frontend/app.js及含义／接续回归测试。新增含义队列回归先确认失败，最终node --test frontend/tests/*.test.js为491通过、0失败，日志.tmp/deferred-final.txt。正式浏览器：含义甲斐がある错答→详情→左滑得る选择题，答对得る后甲斐がある再次出现，历史详情顶部返回进入学习首页；接续甲斐がある错答→详情→左滑得る选择题，进度仍0，控制台无error/warn。验收正常产生含义1条完成和两类错答记录，无手动数据修改。当前队尾顺序保存在页面会话；刷新按后台未完成列表恢复，错题不会被当作完成，但页面内重排顺序不跨刷新持久化。Safari真机未测；本轮未更改布局，沿用此前375/390/430px验收。工作树D:/02日语/おめでどう，main，基础与当前HEAD db1fc0a；本轮未提交、未合并、未发布。

2026-11-03 练习卡牌与顶部统一待验收：综合（含义／卡片／接续三阶段）、独立含义、接续及其卡片回顾复用top-bar.js：左右44px圆形图标、中间细进度条，去掉右上角上一语法可见文字；右侧图层图标在辅助练习中保留回顾已完成语法的可访问入口，无历史时禁用。含义问题复用page-shell.js导出的renderCardStage和知识卡片外框／两侧边缘，卡内上下两栏分别显示语法读音播放与四个选项，长内容在对应栏内滚动。历史详情也使用同一外框与品牌页脚，返回改用左上角，题目与历史外框实测坐标及高度完全一致。新增meaning-card-navigation.js：右滑回看已完成语法，左滑依序返回当前题；未完成题不能被横滑跳过，不新增完成记录。捕获滑动后的合成点击避免误答，排除音频／内部例文面板手势，纵向滚动保留；键盘方向键支持历史浏览并保持焦点。服务器已完成项作为只读historyQuestions恢复，仍不进入待答队列、不更改原答题／保存／轮次逻辑或API合同。

实现文件：frontend/components/top-bar.js、page-shell.js、meaning-practice.js、connection-practice.js；frontend/app.js、meaning-practice-app.js、lib/comprehensive-app.js、lib/meaning-card-navigation.js、styles/app.css。新增导航、综合三阶段渲染测试，更新含义控制器／渲染、接续、布局回归。新增两项目标行为先失败，最终node --test frontend/tests/*.test.js为489通过、0失败，日志.tmp/practice-cards-accepted-state.txt。真实浏览器路径学习首页→含义／接续／综合：375/390/430px无横向溢出，375×667四选项可见；含义真实答对后推进并保存1题，右滑回看／从选项区域滑动防误答／左滑返回均通过；刷新恢复历史、键盘连续回看并保持焦点通过，前后卡框在390px宽均为x20、y67.6、宽350.4、高748.73。综合真实进度仍2/8；接续与综合顶部均两个图标、无旧文字，控制台无error/warn。长文案与内部滚动由渲染及布局回归覆盖，未用模拟数据替代正式产品验收。Safari真机与非零安全区未测。截图.tmp/meaning-card-layout-390.png。工作树D:/02日语/おめでどう，main，基础及当前HEAD均db1fc0a；本轮未提交、未合并、未发布，保留此前书籍视觉调整及其他既有未提交改动；未手工修改正式教材／题目。

2026-11-03 含义答题后“卡片加载失败”修复：根因为前端预览代理统一拒绝冒号，拦截正式题目编号card_<id>::<usage>的complete／wrong请求并返回400，尚未到达后台。只放行合法32位会话ID、card_十六进制ID及数字用法序号对应的两条学习接口；其他冒号路径、目录穿越、静态文件和API白名单限制保留。增加真实练习客户端→本机代理→测试后端回归，先确认400失败再修复。完整工作区前端477通过、0失败。正式数据只读投影确认8卡／5接续，蓝宝书N2为4卡／4接续。重启本机4173后，正式浏览器含义答对保存切下一题、错答保存后重答显示卡片详情、接续错答→卡片回顾→返回重答→完成保存均通过。验收正常产生1条含义完成、1次含义错答记录及1条接续完成记录，未手工修改教材或题目。无新增控制台错误；Safari真机未测。此次仅提交代理修复、回归测试与交接，不纳入原有桌面预览及接续内部行为改动。

更新时间：2026-10-06
负责分支：`feat/grammar-meaning-practice`
基线：`main@1481b5a`

## 已实现

- N1–N5 等级入口始终可见，正式运行只读取 `GET /api/learning/cards`；
- 按 `source.level` 建立一轮固定题目，每个 `card_id + usage_index` 对应一道题；
- 正确答案逐字使用正式 usage 的 `meaning`；
- 干扰项优先使用同等级其他含义，不足时从其他等级补足；
- 空标题、空含义、重复含义及全库唯一含义不足都会被安全跳过并记录原因；
- 第一次答对自动进入下一题；
- 前三次答错留在原题，错误选项仍可再次选择；
- 曾答错后再答对进入完整知识卡；
- 第四次无论对错都进入完整知识卡；
- “继续练习这个语法”返回同一题，重置次数并重新排列选项；
- 复习后首次答对才把该题计入完成；
- 全部固定题目完成后显示等级完成页，可重新开始或返回等级选择；
- 答错后不显示“再想一想”等反馈文案；本次选中的选项胶囊显示选中态和 `×`，并在语法与选项之间显示该用法的正式日文例句；下一次选择会替换上一次标记；
- 答对后在选项胶囊中显示选中态和 `√`，短暂停留后再自动推进；
- 答题页不再显示“这个语法是什么意思？”提示文字；
- 选项固定靠近页面下部，语法与选项之间预留稳定的例句提示区，答错前不展示例句；
- reading 右侧提供禁用态小喇叭占位，后续可接语音模态；
- 左上角使用退出图标并紧邻显示已完成进度；右上角显示最近完成的语法标题；
- 点击最近完成语法可查看复用的完整知识卡，底部“继续练习”会原样返回当前题，不改变当前题目、次数或选项顺序；
- API 错误、等级为空和内容不足有独立状态，不回退到模拟数据；
- 页面会话只存在内存，不写入后端、localStorage 或 sessionStorage。

独立入口：

`/frontend/meaning-practice.html`

公共 App 入口为 `#/learning/meaning-practice`：读取学习首页保存的 N1–N5 等级后直接开始，不再显示第二次等级选择；左上角退出回学习首页。独立 HTML 入口仍保留等级选择，用于单页调试和回归。

## 代码边界

- `frontend/lib/meaning-practice-deck.js`：等级筛选、题目标识、干扰项和跳过原因；
- `frontend/lib/meaning-practice-session.js`：不可变练习状态机；
- `frontend/components/meaning-practice.js`：等级、答题、复习、完成和异常状态渲染；
- `frontend/meaning-practice-app.js`：API 加载、事件转发和可复用页面控制器，不自动挂载；
- `frontend/meaning-practice-entry.js`：独立页面启动入口；
- `frontend/meaning-practice.html`：独立低保真入口；
- `frontend/components/grammar-card.js`：继续作为复习页唯一完整知识卡渲染来源，没有复制字段处理。

## 自动化验证

新增测试覆盖：

- 等级筛选和固定 `card_id + usage_index`；
- 同等级优先、跨等级补足、唯一性和内容不足；
- 首次答对、前三次答错、错后答对、第四次强制复习；
- 复习后同题重置、选项重排、完成进度和重新开始；
- 五个等级入口、发布文本转义、完整知识卡复用和异常状态；
- 错后例句提示、预留布局区、reading 喇叭占位、退出图标和上一题知识卡往返；
- 正式 API 单次加载、空等级、内容不足、失败重试和重复点击保护。

本轮界面调整后完整回归：前端 Node `127 passed, 0 failed`；项目 Python `200 passed, 20 subtests passed`；`git diff --check` 无错误。

## 真实数据与浏览器验收

2026-10-06 使用本机正式学习 API 验收：

- Schema：1.2；
- API 卡片总数：6；
- `source.level = N2`：2 张；
- `source.level` 为空：4 张；
- N2 合法同级卡：2；
- 其他合法等级卡：0；
- 按严格等级合同可练习题：0；
- 因合法唯一含义不足而跳过：2。

在发现空等级卡不得充当跨等级干扰项之前，浏览器使用同一批正式发布文本实际完成了交互流程验证：

1. 进入 N2 后显示 `0 / 2`；
2. 对 `～得ない` 先选错，页面留在原题并显示继续提示；
3. 随后答对，进入复用的完整知识卡；
4. 点击“继续练习这个语法”，仍返回 `～得ない`，四个选项位置已改变；
5. 再次首次答对后进度变为 `1 / 2` 并进入 `～得る`；
6. 答对第二题后显示 N2 完成 2 个语法用法；
7. 重新开始后，在 `～得ない` 连续四次选择错误含义，第四次进入完整知识卡。

本轮使用 5 张 N2 验收映射在浏览器补验了界面交互：首题答错后正式日文例句出现在预留区，错误胶囊保留 `×`；完成首题后左上角进度变为 `1 / 5`，右上角显示 `～がきっかけで`；点击标题打开完整知识卡，点击“继续练习”返回原来的第二题 `～得ない`，题目和选项顺序均未变化。该映射仅用于本地交互验收，不改变正式 API 或等级合同。

上述操作证明页面状态流和知识卡复用可以工作，但不构成严格数据合同下的真实非空验收。修正等级过滤后，当前正式数据没有任何等级能组成四个合法唯一含义，因此页面会正确显示“内容不足”。完整真实验收需等待至少四个带合法 N1–N5 等级的唯一含义发布。此前交互中的选项没有空值或重复文本，正确答案来源与知识卡含义一致，但其中四个干扰项来源卡等级为空，不能作为正式题组。

## 未包含

- 公共 App 底部导航和学习首页；
- 公共共享等级状态；
- 高保真练习视觉；
- 长期错题、正确率、用时、账户或跨设备同步；
- 奖励卡和完成奖励；
- 教材来源筛选。

未来公共学习首页实现后，只需把共享等级传给练习控制器并替换独立等级入口；组题、状态机、复习组件和测试无需重写。


## 2026-11-10：同语法合并含义与编号详情

含义题按同教材同语法分组，不再按每个用法重复出题。所有已开放含义去重并以分号连接，干扰项同样按其它语法的含义集合生成。选项最多两行省略。含义详情在标题旁用 1、2、3 切换原用法卡，左右滑动仍切换语法，编号切换不修改进度。完整契约及验证见 ../handoffs/grouped-meaning-2026-11-10.md。
