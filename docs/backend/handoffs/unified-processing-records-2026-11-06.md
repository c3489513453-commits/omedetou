# 资料解析与来源管理合并交接（2026-11-06）

用户要求将资料来源管理与资料解析的最近任务合并，分类区分本地与用户上传。本轮保留原有上传表单、两条Dify设置、普通解析和一键完整生成，右侧改为“任务与导入记录”。侧栏移除独立来源管理入口，旧`#/sources`跳转`#/processing`。教材管理入口保留。

## 可用操作

- 按本地／用户上传、用户、教材、处理状态、资料类型筛选，支持文件／任务／教材／用户搜索、20条分页及刷新，筛选条件写入地址。
- 一条解析任务集中显示自己的批次、卡数、问题数、用户和教材。未产生批次的失败或排队任务、直接JSON／历史导入和上传前失败审计也能看到。
- 批次链接“查看／修改卡片”进入精确批次的原知识卡片页。失败步骤重试、完整教材流程恢复继续可用。
- 本地批次提供“删除本批”，先备份卡片及接续／音频关联元数据，删除对应数据库内容；原始资料文件、其它批次和混合音频任务的其它项目保留。语法／接续／音频处理期间返回409，不能边生成边删除。
- 用户材料提供“移除材料”，带材料版本及备份，复用既有软移除：撤下学习入口、保留卡片和历史，不重开轮次。旧批次硬删除API服务端也拒绝私人教材，包括使用`source.display`的旧数据，避免旧客户端绕过。
- 列表轮询和筛选只重画记录区域，不清空正在填写的上传表单或已选文件；过期查询结果及错误不会覆盖新筛选或刚完成的操作。离开页面后停止轮询。

## 接口与实现

新增管理端只读 `GET /api/processing-records`，由原source-management路由提供；不新增迁移。参数`origin=local|user`、`owner_user_id`、`book_id`、`status`、`document_type`、`q`、`page`、`page_size`。返回`items,total,page,pages,page_size,options{users,books},has_running`。

记录包含稳定`job:<id>/batch:<id>/upload:<id>`、实际批次列表、所属教材／用户、原始状态与显示状态、可恢复标记及材料版本。根据任务关联教材及卡片来源确认归属，绝不按共享源文件名合并不同用户。同一本源文件被不同人上传，仍为独立任务记录。JSON多教材批次支持按其中任意教材过滤。历史未登记教材使用只读scope选项，不在读取时写目录。

新增管理端 `DELETE /api/textbooks/{book}/materials/{material}`，接收`expected_version`，拥有者由关联教材取值而非伪造用户会话；本机管理边界仍由中央中间件保护。普通学习站点不能调用此管理接口。

新增`src/omedetou_admin/processing_records.py`、`static/processing-records.js`；调整`api/source_management.py`、`api/textbooks.py`、`deletion_service.py`、`api/cards.py`、`textbook_materials.py`及管理端app/index/styles。删除补齐已有外键问题：原批次有接续／音频时直接删卡会失败，现只清理本批派生记录，并备份关联信息。对于没有任何关联卡片的材料，移除不改无关学习轮次版本。

管理端静态缓存统一为`20261106-processing-records`。旧`/api/source-management`及原组件保留兼容，页面入口已合并。

## 验收

- 完整前端`node --test frontend/tests/*.test.js`：574通过；`.tmp/records-frontend-full.txt`。
- 完整后端`pytest tests -q -p no:cacheprovider --basetemp D:/02日语/.tmp-records-backend-full`：634通过、20子测试通过；`.tmp/records-backend-full.txt`。之后补充旧display私有范围防绕过测试并修复，最终相关后端及静态版本专项15通过，`.tmp/records-final-guards.txt`。
- 独立审查指出的旧接口私人批次硬删除及旧display范围问题，均已补保护和回归。
- 真实浏览器使用隔离8778后台／测试数据库，验证旧地址跳转、侧栏合并、全部筛选及搜索、分页、刷新保留未提交标题和PDF选择、批次卡片链接、本地批次删除及备份／其它批次保留、私人旧硬删除409、私人材料软移除和后台卡片保留，页面错误0。测试数据通过隔离管理API创建，所有实际删除只发生在测试库。
- 浏览器脚本`.tmp/check-unified-records.py`，报告及截图`.tmp/unified-records-ui/`。1600px桌面实际检查；未声称Safari真机验收。

## 本机与工作区

项目`D:/02日语/おめでどう`，main、HEAD仍`db1fc0aa8595ed44f4b59f98a70a0f0fc7342190`，保留原工作区全部改动，未提交、合并或发布。正式8766服务确认任务空闲、备份后已更新，健康检查200、新记录接口及导航／静态缓存版本验证通过；启用后原40张表逐表摘要完全一致。快照和比对报告在`.tmp/unified-records-enable-20261106/`。未执行正式数据删除或代答；本轮无数据库迁移。刷新后台即可使用。
