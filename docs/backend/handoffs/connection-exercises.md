# 接续练习生产线交接

## 状态

- 实现分支：`feat/connection-exercise-backend`
- 集成目标：`main`
- 本机管理页：`http://127.0.0.1:8876/#/connections`
- 本机 Dify 应用：`接续练习生成 v1`
- Dify 应用 ID：`299e5ab4-d448-4727-968e-8c451d05bc2b`
- 已发布版本：`#10`
- 工作流 DSL：`dify/connection-exercise-generation-v1.yml`

## 负责范围

本生产线只按知识卡片的已发布 usage 快照生成接续选择题，覆盖候选创建、独立 Dify 生成、Sudachi 形态对照、Schema 校验、失败重试、人工审核、版本历史、待发布／发布、归档、学习端只读接口和后台状态看板。知识卡片的待发布仓库与接续练习自身的待发布／已发布状态相互独立。

稳定 ID、UTF-16 高亮范围及正确答案位置由本地后端验证和生成；Dify 不负责输出权威 offsets。

## 数据来源与新增字段

生产线优先复用已审核的 Grammar Card Schema 1.2 usage 字段：

- `example.ja` → 日文例句；
- `example.reading` → 例句 reading；
- `example.zh` → 中文翻译；
- `usage.meaning` → 语法中文意思；
- `example.highlights` → 可信语法高亮范围；
- `usage.connection` → 接续说明。

Dify 输入已包含 `example_reading`、`example_zh` 和 `grammar_meaning_zh`；输出增加 `question_reading`、`question_translation_zh` 和 `grammar_meaning_zh`。已有字段非空时要求模型原样复用，缺失时才允许补全。

最终练习保存为 `question.reading`、`question.translation_zh`、`question.grammar_highlights` 和顶层 `grammar_meaning_zh`。旧练习详情读取时会从来源知识卡片兼容回填这些字段，保存后进入新的练习版本。

## 后台操作流程

接续练习页面按候选库、生成中、生成失败、待审核、待发布、已发布六类展示。

知识卡片审核可选“审核并放入仓库”或直接“发布到学习端”。只有后者会按发布快照自动同步接续练习候选；仓库卡、归档卡、未发布草稿和过期发布版本都不能进入生成任务。

后台启动时会为升级前已发布的知识卡片补建候选，并对上次进程遗留的 `queued` / `generating` 任务做状态对账：有效的生成中任务重新排队，来源已非当前发布状态的任务改为明确失败，不再永久显示“生成中”。

审核详情页支持：

- 四个选项直接编辑和单独保存；
- 上一张／下一张；
- “放到待发布”和“发布”；
- 返回列表时保留原分类；
- 失败时保留输入并显示错误。

题目预览中答案使用黄色，语法重点使用绿色，不使用下划线。左侧卡片只放题目和选项；reading、中文翻译、语法意思、辞书形、词性、接续形和解释统一放在右侧“生成说明”。

## 主要接口

- `GET /api/connection-candidates`
- `POST /api/connection-generation-jobs`
- `GET /api/connection-generation-jobs`
- `POST /api/connection-generation-jobs/{job_id}/retry`
- `GET /api/connection-exercises`
- `GET /api/connection-exercises/{exercise_id}`
- `PUT /api/connection-exercises/{exercise_id}/draft`
- `POST /api/connection-exercises/{exercise_id}/approve`
- `POST /api/connection-exercises/{exercise_id}/approve-and-publish`
- `POST /api/connection-exercises/{exercise_id}/publish`
- `POST /api/connection-exercises/{exercise_id}/archive`
- `GET /api/learning/connection-exercises`

学习端接口只返回已发布且未过期、未归档的练习。

## 关键实现文件

- `src/omedetou_admin/connection_jobs.py`
- `src/omedetou_admin/connection_service.py`
- `src/omedetou_admin/api/connection_exercises.py`
- `src/omedetou_admin/api/learning.py`
- `src/omedetou_admin/static/app.js`
- `src/omedetou_admin/static/styles.css`
- `src/omedetou_exercises/candidate.py`
- `src/omedetou_exercises/validation.py`
- `schemas/connection-exercise-candidate-v1.schema.json`
- `schemas/connection-exercise-v1.schema.json`
- `alembic/versions/0005_connection_exercises.py`

## Dify 运维

后台使用独立的接续练习 Dify 密钥，不与知识卡片提取密钥混用。密钥存放在本机 secrets 文件，不进入 Git。

更新 DSL 后，在 Dify 应用菜单中选择“导入 DSL”，覆盖当前草稿，检查模型和输入变量，测试运行后发布更新。当前本机 Dify 已导入最新 DSL，并发布为版本 `#10`。

## 验证方式

合并前至少运行：

```powershell
& ".venv\Scripts\python.exe" -m pytest -q
node --check "src\omedetou_admin\static\app.js"
git diff --check
```

本轮字段合同、生成服务、练习校验、Dify DSL 和后台页面专项测试共 `46` 项通过；页面已在本机浏览器验证。

## 交接要求

合并到 `main` 后，在主工作区重新运行完整测试，并重启本机管理后台以加载 Python 端改动。保留现有正式 SQLite 与 secrets 文件，不覆盖用户数据；后续修改 Dify 时继续在同一个应用 ID 上导入、测试并发布新版本。

## 已知事项

- 已生成的旧练习不会凭空获得模型新增输出；详情接口会优先从原知识卡片回填已有字段。
- 来源知识卡片本身缺少字段时，旧练习仍会显示“待补充”，需要重新生成或人工补全来源卡片。
- 管理后台是本机服务；修改 Python 后需要重启后台进程，静态前端通常刷新即可生效。
- `.pytest-tmp-red/` 是一次被占用的本地测试临时目录，不属于产品文件，不应提交。
