# 教材目录、计划与私有上传合同

## 2026-11-06：逐份材料等级和移除

- 最新界面在每个待上传材料行提供等级选择，空值显示“无等级”。创建教材及追加材料使用 multipart `material_levels`（JSON数组），顺序与重复`files`一一对应，每项为`N1`–`N5`或空字符串/null，不同文件可选不同等级。数组数量或格式不符422；同一请求中相同内容的重复文件若选择不同等级则422，登记任务前拒绝，不静默丢弃其中选择。
- 向后兼容单个 `material_level`：省略新数组时，将该等级用于同批文件。旧客户端两字段均省略则保留原有解析分类兼容行为。新数组优先于旧单值。
- 上传入口点击但取消选择时，保留正常“正在学习”状态；只有确有待上传文件时显示“上传并解析”。移除所有待传文件后恢复正常状态。待传列表不再显示重复标题、格式说明或取消追加按钮；每行通过“移除”处理，首次定制也逐行选级。
- 材料历史返回 `{id,filename,size_bytes,level,version,busy,status}`。`status`按该材料自己的原始解析、接续及音频状态计算：`processing/failed/ready/empty`（管理端已移除项为`removed`），不把整本教材的异常套给每个文件。生成中优先显示processing；解析失败、待核对或学习内容未就绪而无任务运行时显示failed。界面仅在对应材料行显示加载圈／异常三角标，正常行不显示标记。不归档时 `level:null`；教材的可选等级取未移除材料的等级并集。迁移中的历史私人上传没有人工指定过材料等级，作为未归档内容处理，卡片原文、ID、版本及学习表不变。
- `PATCH /api/learning/textbooks/{book}/materials/{material}` 接收 `{level:null|N1…N5,expected_version}`。支持补充、改级及取消归档。等级作为学习接口投影，不重新生成知识卡片、接续或音频。
- `DELETE` 同路径接收 `{expected_version}`：只允许该教材拥有者；他人或公共教材404，版本冲突409，材料生成期间409（界面显示处理中）。撤下这份材料的知识卡、接续和用户音频入口，保留原文件及后台追溯，绝不删除其它教材共享的文件。
- 移除时从本教材当前综合任务中撤去对应单元，保留轮次号、已学历史、错题及日期记录；辅助练习中尚未完成的对应题标记removed，已完成记录保留。再次进入或改等级后，已有辅助会话会补入新进入范围的题，并恢复重新进入范围的未完成题。
- 重新上传此前已移除的相同文件，会恢复材料记录与原内容，不重复生成或重置进度；追加响应新增 `restored_files`。历史失败任务仍可由后台处理，恢复记录不等于生成成功。
- `GET /api/textbooks` 管理端的材料项额外含 `removed` 标识，可追溯已移除项；正常学习目录不返回已移除项。
- 卡片、含义和接续按“当前教材＋所选等级＋本教材所有未归档内容”取题；未选等级是整本。综合始终使用整本可学习内容。
- Alembic新增 `0017_textbook_materials`，在独立关联中保存材料归属、名称、等级、版本和移除时间；源文件缓存仍按内容共享。

## 稳定合同

- 教材有稳定 `id`、展示名 `title`、学习范围 `scope_title`、`description`、六位十六进制 `color`、N1–N5 多选 `levels`。公共教材沿用旧书名作为范围，私人教材范围为 `private:<id>`；客户端不可用展示名替代范围。
- `GET /api/learning/textbooks` 需正常登录，返回 `{items,selected_id}`。条目包括 `total/completed/round/finished/daily_goal/status/jobs/custom`，以及内容准备状态信息。`total` 为已发布用法数，进度来自该用户原综合轮次；目录读取不开始或重开轮次。
- `POST /api/learning/textbooks/selection` 接收 `{textbook_id}`；只允许可见且可学习教材，不接受未就绪私人教材。
- `PUT /api/learning/textbooks/{id}/plan` 接收 `{daily_goal}`，正整数1–100000；计划按用户与教材保存，返回 `{item,selected_id}`。
- `POST /api/learning/textbooks` 是登录及CSRF保护的 multipart：`name/description/color/levels`（JSON数组）、重复 `files`。`Idempotency-Key` 按用户隔离，失败重试沿用同一草稿键；成功返回 `{item,selected_id}`，上传本身不改变原本正在学习的教材。
- `POST /api/learning/textbooks/{id}/materials` 向本人私有教材追加材料，multipart重复`files`，沿用相同格式/数量/大小校验。公共教材和他人教材返回404。返回`{item,selected_id,added_files,duplicate_files,message}`；同一本教材已登记的相同内容（包括排队/失败任务）不再重复导入，失败任务由后台恢复。教材ID、封面、计划、选择、轮次、已学记录不变。
- 目录增加`materials`（该教材的文件名/大小列表）、`updating`、`material_status`和`pending_total`。追加期间，已有完整接续与已发布音频的知识卡继续可学习；尚未就绪的新卡暂不进入学习API，`total`只计可学习用法。`card_count/connection_count/audio_count`仍显示生产状态数量。追加失败不使旧内容失效。`pending_total`不猜测尚未解析出的语法数。
- 有追加记录的本人私有教材，若当前综合轮次已完成，而新就绪用法尚未纳入本轮，下一次进入综合将只扩充新用法，保留本轮号与已完成项。公共教材及未追加教材保留原完成/下一轮规则。
- 支持 PDF、PNG/JPG/JPEG/WebP/BMP、Word `.docx` 和 XMind。图片转换为PDF后使用解析生产线；旧 `.doc` 等不支持格式明确422。受单次文件数、累计大小及内容校验限制，不信任扩展名；无效材料不创建可见的半成品教材。
- 状态包括 `ready/processing/waiting_configuration/failed/empty`；公共审核流程可出现 `waiting_review`。缺少所需Dify服务时如实等待配置，不自动倒计时完成。
- 私人教材仅所属用户可见。卡片、接续题、综合与辅助答题、已发布音频下载共享所属权限判断；知道教材、卡片或音频ID不能越权访问。
- 私人解析校验通过的卡片直接发布，继续生成并校验发布接续题；初次创建时须材料、接续和音频就绪后才报告ready。已有内容的后续追加按上述可学习范围规则处理。无法通过格式／语义校验的内容明确报错，不能假装发布。公共教材保留人工审核与发布流程。
- 公共教材覆盖范围不等于每条语法的具体等级。管理端解析请求仍支持 `coverage_levels` 和 `textbook_id`；用户私人上传以本页最新逐份材料等级规则为准。
- 本机后台 `GET/POST /api/textbooks` 和 `PATCH /api/textbooks/{id}` 管理目录及简介／范围／配色；私人条目显示归属，不将它变成公共教材。卡片、接续、音频列表支持 `book_title` 范围筛选。

## 兼容规则

- Alembic `0014_textbook_registry` 新增教材、用户选择、用户计划三张表，以及解析任务的关联与覆盖字段。保留旧卡片ID、旧综合记录与已完成进度。
- 初次目录读取汇总真实历史教材，不导入前端示例书名。蓝宝书沿用已确认简介：从基础句型到进阶表达，按等级梳理日语语法。通过含义、接续与例句，逐步建立完整的语法知识体系。
- 公共教材已有可学习内容时，历史导入失败不使其不可用；新任务状态独立反映。私有内容和同名公共教材、其它用户同名私人教材互不混用。
- 已发布音频缺失时不伪造音频；保持既有音频生成／发布管理，条目如实说明准备状态。
- 本地 `?textbook-preview=1` 可保留明确的示例界面，正常应用必须读取上述真实接口。

## 变更流程

同步更新模型迁移、接口、前端客户端、教材管理页与所有消费学习范围的路径。用临时数据库验证旧数据迁移、同名用户隔离、CSRF、失败重试、计划持久化及私人发布；不得往正式库加入验收用假教材或代答。


### 管理端教材定位（2026-11-06）

GET `/api/textbook-options` 返回 `{items:[{id,title,scope_title,custom,owner_user_id,owner_email}]}`，仅供本机管理端。处理任务应传 `textbook_id`，同名用户书与公共书按 ID 区分；创建教材放在解析上传的「新建公共教材」模式，管理目录不再单独创建空书。
管理员向私有书创建处理任务，同事务登记材料及接收记录，旧学习历史保持。教材列表项目新增 `owner_email`，用于归属筛选。任务和上传审计统一在 `/api/processing-records`，教材管理不重复渲染。


### 管理教材信息摘要（2026-11-06）

仅管理端教材项目新增 `management_summary`，学习端不返回：`card_total`、`published_cards`、`problem_cards`、`review_cards`、`connection_total`、`published_connections`、`audio_published`、`audio_total`、`audio_failed`、`missing_connections`。均为只读非负计数。

知识卡片总数包含草稿与已发布，排除归档和已移除私有材料；问题语法按卡片去重（未解决卡片问题、卡片处理失败、当前接续生成失败或默认音频失败），已解决问题不重复计入；待审核包含待初审／修改待确认。接续总数只计当前语法发布版本的有效练习（待审核／待发布／已发布），不计旧版本候选或已归档练习；已发布数和待补题数沿用现有就绪判定。音频沿用默认音频槽位的已发布／应生成／失败口径。

教材管理页展示六格摘要、问题语法与流程、折叠信息编辑，已移除重复跳转入口；上传／补充和无卡片材料恢复通过侧栏资料解析执行，已产生语法的分阶段恢复可在问题语法流程操作。


### 输入检查反馈及私有就绪边界（2026-11-06）

私有材料项可新增 `input_check`（reject/review）和 `message`，用于该材料行的中文反馈。明确无关输入不生成内容；无法确定暂停核对。私有卡片仅在当前发布版本的全部接续题及默认音频就绪后返回到学习接口，包括首次上传；公共教材原人工发布行为不变。首次私有教材依旧整本就绪后选择，追加时已有完整内容仍可学。所有轮次／历史保留。

### 逐语法流程管理（2026-11-06）

仅本机管理端新增 GET `/api/textbooks/{id}/workflow-issues?page=1&page_size=10&card_id=<optional>`，返回 `{book_id,scope_title,items,total,page,pages,page_size,has_running,material_issues}`。items 每条含 `{card_id,grammar,version_number,source_label,has_problem,completed_stages,total_stages:3,stages}`；阶段 key 为 card/connection/audio，状态 ready/failed/waiting_review/pending/processing/blocked，携带明确 message、errors、可执行 actions 与按用法或音频槽位的 items。正常列表只含未就绪语法，card_id 可额外保留编辑返回的已完成条目。无卡片材料问题单列 material_issues，不伪造语法。归档卡、已删批次、已移除材料排除。

POST `/api/textbooks/{id}/cards/{card_id}/workflow-action` 请求 `{action,expected_version}`，action 为 publish_card/retry_connection/publish_connection/retry_audio/resume；返回 `{message,item}`。跨教材/移除/归档 404、输入阻塞或卡片版本变化 409。卡片未校验发布时禁止后续阶段操作；仅重新生成当前语法尚未完成的接续/音频，已成功和人工内容保留。管理摘要 problem_cards 按语法去重合并卡片问题、当前接续生成失败和默认音频失败。

修改含义、例句中文翻译或例句 reading 后重新发布，会更新对应接续依赖，旧语义发布被撤回，旧任务不能覆盖新版本；未变化的朗读文本复用音频。历史稳定 ID、原批次及学习轮次保留。操作说明和校验标准见 [逐语法流程工作台](../handoffs/grammar-workflow-workbench-2026-11-06.md)。

### 统一生产与整体发布（2026-11-06 后续）

在前述分阶段管理上增加整体发布门禁：审核通过即可后台生成，准备内容不等同于开放给用户。新增0018空表grammar_releases保存完整live_snapshot，历史内容不自动回填/重生。新managed语法必须有live才进入学习；修订期间继续投影旧完整卡片/接续/音频，显式下架/归档/移除/权限检查仍生效。初次私有教材整本就绪规则保留。

workflow-issues增加view=issues/all/pending_release/published，条目release={managed,status,message,can_publish,live_version,prepared_version}及actions。状态legacy/preparing/updating/pending_release/published/unpublished。新动作prepare、publish_grammar、unpublish_grammar分别为核验并生成、核对整体发布、整体下架。旧卡片publish及review-complete进入prepare，不可绕过整体发布。分项编辑/发布只准备生产资源；管理员手工音频/接续修改不自动上线。

例句音频继续合成example.ja；标题使用最新核验content.reading。有未审核修改时音频重生409，生成前后来源不一致则拒绝旧结果。标题reading变化仅更新标题；未变化例句音频复用。音频及接续单独修订同样触发整体新版本，不能只按卡片version幂等跳过。完整说明见 [统一语法发布交接](../handoffs/unified-grammar-release-2026-11-06.md)。


## 公共教材上下架（2026-11-09）

- 公共教材 `listed: boolean` 独立于内容处理 `status`；用户教材返回 `listed: null`，继续遵守仅本人可见。
- 管理端 `PUT /api/textbooks/{id}/listing`，正文 `{"listed": true|false}`。严格布尔值，重复设置幂等；非公共教材返回409。该接口沿用后台访问边界，不向学习端开放。
- 新建公共教材（含资料解析中新建）默认未上架。迁移0019为既有教材保留原开放状态，历史教材登记保留兼容行为。
- 下架教材从学习教材列表移除，选择/计划接口不可访问；卡片、含义、接续、综合与音频沿共享可见性边界停止开放。重新上架沿用原教材ID、scope、计划、轮次及进度。
- 上架不绕过语法审核和整条发布校验；后台编辑、资料补充、工作流与内容统计不受下架影响。
