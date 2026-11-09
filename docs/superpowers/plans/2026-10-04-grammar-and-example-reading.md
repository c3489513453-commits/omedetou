# 语法标题与日文例句 Reading 实施计划

> **给执行人员：** 必须使用 `superpowers:subagent-driven-development`（推荐）或 `superpowers:executing-plans`，按任务逐项实施。

**目标：** 为每张新生成的语法卡增加语法标题和每条日文例句的标准 reading，并贯通生成、人工复核、SQLite 草稿与版本、发布和学习端 API。

**架构：** Dify 继续确定最终语法标题和例句。本地 reading 模块在 Dify 之后、Schema 校验和 SQLite 导入之前统一补全 reading。无汉字文本直接复制或展开可选音；含汉字文本才调用 SudachiPy，存疑结果产生阻断问题。

**技术栈：** Python 3.12、SudachiPy、sudachidict_core、JSON Schema 2020-12、FastAPI、SQLAlchemy/SQLite、JavaScript、pytest、Node test runner。

**设计文档：** `docs/superpowers/specs/2026-10-04-grammar-and-example-reading-design.md`

## 完整 JSON 1.1 合同

Schema 1.1 完整继承旧 1.0 的字段层级和语义，只新增 `content.reading` 和 `example.reading`。实施时必须提供完整的 `schemas/grammar-card-v1.1.schema.json`，不是局部片段。

```json
{
  "schema_version": "1.1",
  "generated_at": "2026-10-04T12:00:00+08:00",
  "document": {
    "title": "第三册12课重点语法",
    "type": "ordinary_pdf"
  },
  "cards": [
    {
      "id": "card_a82f06c01931",
      "content": {
        "grammar": "～甲斐があって",
        "reading": "～かいがあって",
        "variants": [],
        "usages": [
          {
            "meaning": "表示努力得到了回报。",
            "connection": "名词＋甲斐があって",
            "collocations": [],
            "example": {
              "ja": "努力した甲斐があって、合格できた。",
              "reading": "どりょくしたかいがあって、ごうかくできた。",
              "zh": "努力有了回报，成功考上了。"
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

合同规则：

- 旧的顶层、卡片、内容、用法、来源和审核字段全部保留。
- `content.reading` 在 1.1 中必填且不得为空。
- `example.ja` 有内容时，`example.reading` 必须是非空字符串。
- `example.ja` 为 `null` 时，`example.reading` 也必须为 `null`。
- 旧 `schemas/grammar-card-v1.schema.json` 保持 1.0 合同不变。
- 新链路只生成 1.1；旧 1.0 可导入待复核区，但缺 reading 时不能发布。

## 全局约束与审查重点

- 原有平假名、片假名、标点、空格和语法结构符号必须保留。
- 标题和每条例句独立判断是否含汉字。
- 标题无汉字、例句含汉字时，只有标题跳过 Sudachi。
- 片假名与汉字混合词无法对齐时转复核，不得静默改写。
- 多音字、古典表达、OCR 异常、未登录词和残留汉字产生阻断问题。
- 从已保存 Dify candidate 重试时，直接补 reading，不再调用模型。
- 不实现音频/TTS，不修改原始 PDF、XMind、旧 Dify 产物或 PSD。

---

## 任务 1：建立完整 Schema 1.1

**文件：**

- 新建 `schemas/grammar-card-v1.1.schema.json`
- 新建 `tests/cards/fixtures/valid-reading-v1.1.json`
- 修改 `src/omedetou_cards/schema.py`
- 修改 `tests/cards/test_schema.py`

**接口：** `load_schema(version: str = "1.1") -> dict`；`validate_document(data: dict, expected_version: str | None = None) -> None`。

- [ ] 先写失败测试：完整 1.1 合法；缺标题 reading 非法；例句与 reading 的 `null`/非空关系必须匹配；旧 1.0 fixture 仍按 1.0 合法。
- [ ] 运行 `.venv\Scripts\python.exe -m pytest tests/cards/test_schema.py -q`，确认因 1.1 尚不存在而失败。
- [ ] 完整复制 1.0 Schema 结构到 1.1，增加两个 reading 字段及条件校验；拒绝未支持版本。
- [ ] 重跑测试并确认通过。
- [ ] 提交 `feat: define grammar card schema 1.1 readings`。

## 任务 2：实现确定性 Reading 生成器

**文件：**

- 新建 `src/omedetou_cards/reading.py`
- 新建 `tests/cards/test_reading.py`
- 修改 `pyproject.toml`

**接口：**

- `ReadingIssue(code: str, message: str)`
- `ReadingResult(value: str | None, issues: tuple[ReadingIssue, ...])`
- `generate_reading(text: str | None, *, expand_optional_sounds: bool = False) -> ReadingResult`
- `enrich_card_readings(card: dict) -> tuple[dict, list[ReadingIssue]]`

- [ ] 先写失败测试，覆盖 `～甲斐があって`、`名詞＋にかかわらず`、`カタログ＋甲斐がある`、假名保留、片假名保留、结构符号、可选音展开、多形式顺序、纯假名/含汉字/`null` 例句。
- [ ] 用 tokenizer spy 证明无汉字时不调 Sudachi；测试未登录词、残留汉字、多音字、古典表达和 OCR 错误会进复核。
- [ ] 运行 `tests/cards/test_reading.py`，确认因模块不存在而失败。
- [ ] 声明 SudachiPy/sudachidict_core 依赖，实现无汉字快速路径、汉字读音转平假名、原片假名保护、标题可选音展开和结构签名校验。
- [ ] 重跑测试并提交 `feat: generate display readings locally`。

## 任务 3：三种资料接入同一 Reading 边界

**文件：** `src/omedetou_cards/finalize.py`、`src/omedetou_admin/processing_pipeline.py`、`tests/cards/test_candidate_finalize.py`、`tests/admin/test_processing_pipeline.py`、`tests/admin/test_source_processing_e2e.py`。

- [ ] 先写失败测试：普通 PDF、扫描 PDF、XMind 都在 Dify 之后得到标题和例句 reading；已有 candidate 重试不再调 Dify；reading 有问题时进复核候选而不丢卡。
- [ ] 运行定向测试，确认旧 finalization 仍输出 1.0 而失败。
- [ ] 在 Dify 内容确定之后、逐卡 Schema 校验之前接入 reading；将问题写入 `review.issues` 和 SQLite 审核问题。
- [ ] 运行全部卡片合同和处理链路测试。
- [ ] 提交 `feat: enrich all source paths with readings`。

## 任务 4：旧 JSON 兼容和发布安全

**文件：** `src/omedetou_admin/card_service.py`、`src/omedetou_admin/api/learning.py`、`tests/admin/test_import_versions.py`、`tests/admin/test_cards_api.py`。

- [ ] 先写失败测试：旧 1.0 可导入，但产生 `grammar_reading_missing` 和按用法定位的 `example_reading_missing`；修改会建立草稿版本；未解决歧义仍阻止发布；学习 API 返回 1.1 和两个 reading。
- [ ] 运行定向测试并确认红灯。
- [ ] 根据声明版本选择 Schema；将缺失 reading 分类为阻断问题；有效草稿只自动解决结构性缺失，歧义/OCR 问题必须显式审核；发布只接受 1.1。
- [ ] 重跑测试并提交 `feat: enforce reading review before publication`。

## 任务 5：后台 Reading 展示、编辑和版本保存

**文件：** `src/omedetou_admin/static/components.js`、`src/omedetou_admin/static/app.js`、`src/omedetou_admin/static/styles.css`、`frontend/tests/admin-ui.test.js`。

- [ ] 先写失败测试：审计区显示两类 reading；每个用法在日文例句下编辑例句 reading；多用法卡同步共享标题 reading；保存不丢字段；移除用法不错配 reading；旧数据缺字段不崩溃。
- [ ] 运行 Node 测试并确认红灯。
- [ ] 实现“原文在上、较小较淡的 reading 在下”的双行展示，将编辑值写回完整草稿 payload，复用现有乐观并发和 `CardVersion`。
- [ ] 运行界面和 API 集成测试。
- [ ] 提交 `feat: edit readings in card review`。

## 任务 6：完整回归、格式检查和交接

**文件：** 按需修改 `README.md`、测试样例和 `docs/project-complete-handoff-2026-09-29.md`。

- [ ] 运行 reading 专项测试：

```powershell
.venv\Scripts\python.exe -m pytest tests/cards/test_reading.py tests/cards/test_schema.py tests/cards/test_candidate_finalize.py tests/admin/test_processing_pipeline.py tests/admin/test_import_versions.py tests/admin/test_cards_api.py -q
```

- [ ] 运行完整回归和格式检查：

```powershell
.venv\Scripts\python.exe -m pytest -q
node --test frontend/tests/*.test.js
powershell -ExecutionPolicy Bypass -File tests/parse-file-pages.ps1
git diff --check
```

- [ ] 检查 Git 暂存区，确保没有 PDF、XMind、PSD、运行数据库、生成 JSON、模型、密钥、虚拟环境或输出目录。
- [ ] 在交接文档追加工作树、分支、最终 HEAD、已验证功能、完整 JSON/Schema 1.1 决定、三资料路径、后台/API、真实测试结果、未完成内容、风险、提交和合并状态。
- [ ] 清楚区分“计划”与“实际完成”，只记录有验证证据的完成项。
- [ ] 提交交接和最后测试调整。
