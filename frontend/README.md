# おめでどう学习端前端

这是一个不依赖前端框架或第三方安装包的移动端学习 App。默认进入“学习”，提供 N1–N5 共享等级、三项底部导航，以及沉浸式语法知识卡片和含义练习；首次默认 N3，之后在当前浏览器记住上次选择。产品代码通过相对路径 `GET /api/learning/cards` 读取后台已经发布的 Grammar Card Schema 1.2 数据，支持多用法展开、语法标题 Reading、例句语法高亮、缺失字段隐藏，以及直接在卡片上左右滑动切换。

## 本地预览

先启动本机后台，再在 `frontend` 目录执行：

```powershell
node dev-server.mjs
```

然后打开：

`http://127.0.0.1:4173/`

### 电脑手机尺寸预览

在电脑浏览器验收移动端布局时，打开：

`http://127.0.0.1:4173/frontend/device-preview.html`

该页面是独立的开发工具，使用 iframe 加载真实 App，不会进入正式手机界面。可选择“自适应浏览器”、iPhone SE（375 × 667）、iPhone 13/14（390 × 844）和 iPhone 14 Pro Max（430 × 932）；固定尺寸超过电脑可见区域时会等比例缩小，但 iframe 内部仍保持所选设备的真实 CSS 像素宽高。页面会在本机浏览器记住最后一次选择。

桌面“启动おめでとう”快捷方式会自动打开管理后台和该电脑预览页。真机仍使用正式 App 地址，不要把 `device-preview.html` 发给手机用户。

### 当前前端配色实验室

需要调整学习端配色时，打开：

`http://127.0.0.1:4173/frontend/theme-lab.html`

实验室右侧直接加载当前真实 App，可切换学习首页、知识卡片、含义练习、接续练习和综合练习；因此需要本地前后端已启动，并保持学习端登录。左侧调整只会临时覆盖 iframe 内的语义颜色，刷新后恢复默认，不会修改 `styles/tokens.css`、数据库或用户设置。确认满意后可复制“当前参数”，再单独决定是否应用到正式主题。

预览默认仅监听 `127.0.0.1:4173`，后台单独以 loopback 启动在 `8766`。后台 `OMEDETOU_PUBLIC_ORIGIN` 默认为 `http://127.0.0.1:4173`；自定义端口或主机时必须把该设置改为学习端的精确来源（不含路径），否则写入的来源检查会拒绝请求。邮件中的验证、重置、邮箱变更链接直接打开 App 根入口，无需改写；`/frontend/` 保留为兼容入口。

预览只转发 `/api/auth/*`、`/api/me`、`/api/me/*`、`/api/learning/*` 和 `/api/audio/public/*` 到 `http://127.0.0.1:8766`。只提供 App 所需模块、样式、资源以及显式列出的本地开发预览页；后台页面/API、开发邮件、数据库、源资料、测试、脚本及逃逸符号链接均不开放。Origin、Cookie 和 CSRF 请求头原样传递，不新增 CORS 许可。配色实验室虽然可由本地预览访问，但不会出现在正式 App 导航中。

局域网/真机验收需要单独配置学习端监听地址、精确公开来源和防火墙；不要通过开放后台管理服务获得手机访问。

手机和电脑同时用于验收时，`OMEDETOU_PUBLIC_ORIGIN` 保持手机访问的精确来源；用逗号分隔的 `OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS` 配置额外来源，例如 `http://127.0.0.1:4173`。仅接受完整 HTTP(S) 来源，不接受路径、账号信息或通配符。重启后端生效；桌面启动脚本启动后端时会把自身预览来源加入此列表。所有写请求仍须通过登录、CSRF Cookie、请求头与服务端令牌校验；未配置来源仍返回 403。账号仍只允许一个设备会话，此配置不改变登录规则。

语法含义四选一练习入口为：

`http://127.0.0.1:4173/frontend/meaning-practice.html`

独立练习入口固定展示 N1–N5；App 内从学习首页进入时直接继承当前等级，不再二次选择。两种入口都只使用学习 API 的正式卡片；没有卡片或唯一含义不足四个时会显示明确的空状态，不会回退到模拟数据。

## 文件职责

- `dev-server.mjs`：开发静态服务器和 `/api` 反向代理；
- `data/learning-cards.js`：学习端接口获取层，固定请求相对路径并验证 Schema 1.2；
- `data/grammar-cards.js`：仅供回归测试和数据工具使用的本地快照，不是产品默认数据源；
- `lib/card-model.js`：Schema 1.2 数据边界、例句高亮保留、标准化和多用法展开，不包含请求或 UI；
- `components/grammar-card.js`：按字段是否存在进行条件渲染；
- `components/top-bar.js`：顶部导航与卡片进度；
- `components/app-shell.js`：普通页面外壳与底部导航；
- `components/learning-home.js`：共享等级选择和学习功能入口；
- `meaning-practice-app.js`：可复用含义练习控制器与视图装配，不自动挂载；
- `meaning-practice-entry.js`：独立练习 HTML 的启动入口；
- `lib/app-router.js`：Hash 路由；
- `lib/learning-scope.js`：唯一等级状态、默认 N3 和本地记忆；
- `lib/navigation.js`：循环切换和滑动方向判断；
- `app.js`：装配路由、公共页面和知识卡片，处理加载／空数据／失败重试，并挂载方向键与 Pointer Events；
- `styles/tokens.css`：可整体替换的颜色、字体、间距和动效令牌；
- `styles/app.css`：移动端布局与组件表现；
- `tests/`：数据、空字段、多用法、前后端字段边界、代理和导航行为测试。

## 数据接入边界

正式入口仅为相对路径 `GET /api/learning/cards`。页面组件只消费 `normalizeDocument()` 生成的展示卡对象，不读取文件路径、不直接请求后端，也不拼接后台地址。接口不可用、HTTP 失败、非 JSON 或非 Schema 1.2 响应都会进入页面失败状态；合法空数组进入空数据状态，不会回退到模拟数据。

可选字段的隐藏规则集中在卡片渲染组件中：`null`、空字符串和空数组不会生成对应标题、容器或占位文案。底层对象仍保留稳定 `id` 和完整 `content.usages[]`；展示层把每个 usage 展开成一张学习卡，并保留 `parent_id`、从 0 开始的 `usage_index` 和稳定展示卡 ID。

`content.reading` 和 `example.reading` 都会在标准化层保留；页面只显示语法标题的 `content.reading`，不输出例句的 `example.reading`。`source` 保留给后续筛选但不显示在卡片正文；`review` 保留在标准化对象中但不显示在正式学习页面。

标题 Reading 右侧已预留语法读音按钮，并把 Reading 放在按钮数据属性中；日文例句末尾也预留同款按钮，并携带 `example.ja`。正式音频来源、播放状态和错误处理尚未由公共方案确定，因此两个按钮当前禁用，不调用浏览器 TTS。

例文语法高亮只消费 Schema 1.2 的 `example.highlights[]`。`start`／`end` 是 UTF-16 code unit 半开区间，前端直接用 JavaScript `slice()` 切分，并核对 `surface`；任一范围无效时整条例句回退为普通文本，不根据语法标题猜测。

接续中的 `/` 和 `／` 都作为普通字符原样显示，不承担换行语义。只有实际换行符或数据中的 `\n` 才会渲染为换行。“接続”标题与右侧内容使用相同字号、字重和行高，并按首行顶部对齐。

## 设计调整

全局信息结构、数据映射、视觉系统、主题令牌、字体层级或主要交互发生较大调整时，先更新：

`docs/superpowers/specs/2026-09-29-mobile-grammar-card-ui-design.md`

页面宽度为 `min(100%, 430px)`，高度使用当前设备可视高度，因此不是绑定某一款 iPhone 的固定画板；它覆盖 320–430 CSS px 的移动端宽度，包括常见的 375、390、393 和 430 px iPhone 视口。语法标题保持单行，每个标题都计算可用宽度上限，只有可能溢出的标题才按字符数缩小；标题 Reading 与“变形”内容使用相同字号。
