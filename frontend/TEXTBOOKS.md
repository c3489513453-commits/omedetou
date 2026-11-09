# 教材、私有上传与学习计划

2026-11-05：正常应用通过 `createTextbookApi` 和 `mountTextbooks` 复用已确认的手机计划／书架页面。`?textbook-preview=1` 单独保留本地示例，正常页面不会读取这些示例或模拟解析完成。

- `GET /api/learning/textbooks` 是教材目录、账号当前选择、简介、配置等级、综合轮次进度和每日计划的事实来源。首页展示 `title`；卡片、含义、接续、综合过滤一律使用 `scope_title`。私有教材的范围是稳定内部 ID，同名教材不会混在一起。
- `POST /api/learning/textbooks/selection` 仅对 ready 教材提交选择，成功后进入本书计划；`PUT /api/learning/textbooks/{id}/plan` 保存后返回学习首页。首页和目录读取不会调用综合开始／重开接口。刷新及直接进入练习会先读取服务端选择。
- `POST /api/learning/textbooks` 使用带 CSRF 的同源 multipart 上传：name、description、color、levels JSON、重复 files 字段。支持 PDF、PNG/JPG/JPEG/WebP/BMP 图片、Word `.docx`、XMind；不宣称支持旧 `.doc`。同一草稿失败重试保留 Idempotency-Key，编辑草稿后生成新键。
- 服务端接受上传后展示真实返回教材，置于上传入口之后并选中详情；首次打开和轮询均将私有教材按新到旧排序，随后列出当前公开教材与其它公开教材，避免轮询将新书挪到末尾。processing 与 waiting_configuration 显示完整封面与等待遮罩，后者明确显示等待解析服务；只有服务端报告 ready 才可选择学习。failed、waiting_configuration、waiting_review、empty 保持真实的不可学习状态。私有归属和自动解析后的可用性由后端控制。
- 存在 processing 或 waiting_configuration 教材时每五秒查询目录；文档隐藏时不发查询。关闭、路由变化、账号缓存清理和 pagehide 会停止查询；晚到请求不会重绘新页面。错误保留草稿并允许重试，不伪造完成。失败或等待配置详情显示服务端 message／error_summary／任务错误摘要，去重并转义后展示。
- 每日数量按50递增，末档补到实际总量；已有其它正整数计划仍列为选项。零总量禁用保存，完成日期依据实际剩余量计算；没有剩余内容时不编造完成日期。

专项验证：`node --test frontend/tests/textbook-live.test.js frontend/tests/textbook-preview.test.js`。测试包含 CSRF／multipart、账号错误、真实目录与示例隔离、上传失败重试、私有教材深链、综合读取不建轮次、零总量、异步离开和服务端解析状态轮询。单元场景使用测试目录和测试文件，不写正式教材或账户记录。真实登录浏览器与手机 Safari 验收由主任务另行记录。
