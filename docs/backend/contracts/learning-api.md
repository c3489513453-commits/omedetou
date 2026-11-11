# 学习端 API 合同

## 稳定合同

- 教材目录、私有内容权限、选择与计划按 [教材合同](textbooks.md) 接入。下列早期“无鉴权”的描述已被账号体系替代：当前学习接口需要正常登录，私有卡片／接续／音频只向所属用户开放。

- 当前正式入口是 `GET /api/learning/cards`。本机开发地址为 `http://127.0.0.1:8766/api/learning/cards`。
- 响应是一个完整 Grammar Card Schema 1.2 文档：顶层固定包含 `schema_version`、`generated_at`、`document` 和 `cards`。
- 数据源是 `data/admin/admin.sqlite3`。查询只选择未归档且已有 `published_payload` 的数据库记录，再逐张通过 Schema 1.2 和高亮语义校验；学习端永远不读取 `draft_payload`。
- 卡片发布后再次编辑草稿时，API 继续返回上一次 `published_payload`，直到管理员再次发布；归档后不再返回，恢复后重新返回原发布快照。
- `content.reading` 是非空字符串。`usage.example.reading` 选填，可省略、为 `null` 或留空；没有日文例句时 `reading` 应省略或为 `null`。例句音频使用日文原文。
- 每个 `usage.example.highlights` 是后台最终发布范围；客户端不得根据语法标题重新匹配。
- `start`／`end` 是 UTF-16 code unit 半开区间 `[start, end)`；`surface` 必须与正文范围逐字一致，同一 `group` 表示一次语法匹配中的不连续片段，重复出现使用不同 group。
- API 不返回 Dify 候选字段 `grammar_matches`。
- 学习响应可选投影已发布预制音频：标题为 `card.audio.title`，例句为 `usage.example.audio`，均包含 `url`、`sha256` 和 `mime_type`。这些字段不写回 `published_payload`。
- 缺少音频、资产过期、待审核或生成失败时省略对应 `audio` 字段，不会排除合法卡片。
- 一个语法仍作为一个卡片对象返回；多个用法保存在同一对象的 `content.usages[]`。是否在界面展开为多张学习卡由前端负责，API 当前不拆分。
- 当前接口无鉴权、无分页、无搜索、无状态筛选、无来源筛选，也没有增量同步参数。未知查询参数不会改变结果。

合法空数据响应为 HTTP 200：

```json
{
  "schema_version": "1.2",
  "generated_at": "2026-10-05T00:00:00+08:00",
  "document": {
    "title": "已发布语法卡",
    "type": "ordinary_pdf"
  },
  "cards": []
}
```

## 兼容规则

- 1.0、1.1 发布快照继续保存在数据库和历史版本中，但不能冒充 1.2 返回。
- 旧卡只在草稿中补可编辑的空 `highlights` 并生成阻断问题；必须人工确认范围、解决问题并按 1.2 重新发布，才能进入当前学习响应。
- 没有符合要求的已发布卡片时返回 HTTP 200 和合法的 Schema 1.2 空文档，不返回 404。
- 单张历史 `published_payload` 不能通过 Schema 1.2 或高亮语义校验时会被静默排除，其他合法卡片仍正常返回；当前接口不会逐张报告排除原因。
- 客户端遇到本地无法验证的范围时显示未高亮正文并记录错误，不得崩溃或猜测。
- 不支持的 HTTP 方法由 FastAPI 返回 405，例如 `POST /api/learning/cards` 返回 `{"detail":"Method Not Allowed"}`。
- 服务未启动、地址错误或网络不可达时没有业务 JSON 响应，由前端按网络错误处理；未捕获的服务器或数据库异常按 FastAPI 默认返回 500，当前没有稳定的业务错误码合同。
- 当前 Uvicorn 默认绑定 `127.0.0.1`，只允许同一台电脑访问。局域网联调需要显式改为 `--host 0.0.0.0`、允许 Windows 私有网络 TCP 8766 入站，并使用电脑当前局域网地址。
- 当前响应未配置 CORS。若移动前端由另一个端口或域名提供，即使在同一台电脑也属于跨域请求，需要后台增加受限 CORS 白名单或由前端开发服务器反向代理 `/api`。不要用 `*` 搭配未来凭据。

## 变更流程

修改 Schema 版本、偏移标准、范围语义、分页、筛选、搜索、来源过滤、鉴权、增量同步、CORS、错误码或用法展开行为前，必须同步更新卡片数据合同、审核发布合同、学习 API 测试和移动端消费文档。移动端不得以管理接口 `/api/cards` 替代本接口。
# 2026-11-09 教材语法目录与收藏

新增 `GET /api/learning/grammar-library?book_title=<scope_title>`：返回当前用户可学习教材卡片的 `card_id, learned, favorite, wrong_count`，只读，不创建学习会话。已学按父卡全部有效用法的综合记忆记录判定；错次累加含义与接续历史。前端目录整本展示，不受首页预选等级影响。

新增 `PUT /api/learning/grammar-library/{card_id}/favorite`，请求 `{favorite: boolean}`：幂等按账号收藏/取消收藏，须认证及 CSRF 校验，并遵守教材上架与完整发布可见性。迁移 `0020_grammar_favorites` 创建独立表，现有学习数据不回填或重写。


## 2026-11-10：合并含义题

综合 answer 新增可选 group_meanings（StrictBool，默认 false）；新客户端传 true，答对 meaning 时服务端基于当前已发布教材分组，只通过同语法的含义阶段。其它卡片与接续不自动通过。完成日期覆盖本次新增完成的所有用法单位。旧客户端及已有进度不批量迁移。见 docs/frontend/handoffs/grouped-meaning-2026-11-10.md。

## 2026-11-11：拼图语法数量

拼图日历 `grammar_completed` 为非负整数或 `null`：缺少日期的旧学习日返回 `null`，不能解释成 0。月汇总 `month_grammar_completed` 同样允许 `null`（无已知日期且历史不完整）；有已知日期则继续返回已知数量，`grammar_statistics_complete=false` 表示历史未完全覆盖。

带 `grammar_keys` 的综合记录按教材与语法归组，同语法全部用法完成才记 1 条，归属最后用法完成日；同月去重，后续轮次重新完成可在相应日期再次计数。旧记录无身份映射时保留原单位统计，不回填日期或改写学习状态。详见 `docs/frontend/handoffs/puzzle-grammar-count-2026-11-11.md`。
