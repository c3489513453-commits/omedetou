# 教材数据接入 Implementation Plan

**Goal:** 将已确认的教材书架、定制上传和学习计划界面连接真实数据，并增加后台教材管理。

**Architecture:** 独立教材目录保存稳定ID、展示名、简介、配色、覆盖等级和所属用户；公开教材保留原有book_title作为学习范围，私有教材使用稳定内部范围标识，避免同名教材互串。计划和选择按用户保存。原有解析生产线复用，私有教材校验通过后直接发布，公共教材维持原审核逻辑。

**Tech Stack:** FastAPI、SQLAlchemy、Alembic、原生JavaScript、node:test、pytest。

**Spec:** 本轮用户请求及确认：自定义教材仅本人可见，解析完成直接开放学习；保存计划返回首页；保留蓝宝书简介；上传覆盖N1–N5可多选；后台教材管理；缩小书架标题。

## Constraints

- 保留当前main工作树全部未提交内容，不重置进度，不自动提交、合并或发布。
- 普通产品模式使用真实目录，显式预览模式才可使用示例教材。
- 覆盖等级是教材元数据，不将每个语法强制标成所有等级；扫描页具体等级仍独立保留。
- 隐私边界包括卡片、答题、综合、音频及文件下载，不能只过滤目录。
- 解析失败、服务未配置、空数据都明确显示，不用计时器假装完成。

## Tasks

- [x] 后端：先补迁移、目录选择计划、私有隔离与解析发布测试；实现注册表及API、材料处理、覆盖等级与私有发布。
- [x] 前端：先补真实目录客户端及交互测试；连接目录、选择、计划、上传状态，关闭后停止轮询；保持手机布局。
- [x] 管理端：增加教材管理入口、目录编辑与创建；资料上传增加覆盖范围多选并保留类型切换时的值。
- [x] 集成：核对API字段与权限、迁移兼容；运行完整前后端测试和文档检查，更新交接与合同。
- [x] 运行：在保留现有配置及数据路径前提下更新本机后端；正常会话验证，不伪造正式数据或代答。

前后端和管理静态文件有明确归属，由不同执行者并行实现；主执行者负责合同核对、完整验证和最终报告。

## Verification and runtime

Frontend554 passed; Python589 passed and20 subtests passed. Local migration and real admin page verified; original comprehensive state preserved. Authenticated mobile/Safari and real external Dify upload remain acceptance checks, not claimed as tested. Backup output/admin/backups/before-textbooks-20261105-204014.sqlite3. No commits, merges, or deployment.
