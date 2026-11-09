# 前端架构边界

更新时间：2026-10-08

当前学习端为无框架 ES Modules 应用，入口是 `frontend/index.html` 与 `frontend/app.js`。

## 公共结构

- `frontend/app.js`：组合路由、共享等级、页面、统一卡片数据与含义练习控制器；功能分支不应在这里塞入独立业务状态机。
- `frontend/lib/app-router.js`：唯一 Hash 路由表与导航入口。
- `frontend/lib/learning-scope.js`：唯一学习等级状态和持久化键。
- `frontend/components/app-shell.js`：普通页面外壳与底部导航。
- `frontend/components/learning-home.js`：学习入口和等级选择。
- `frontend/components/placeholder-page.js`：未开放功能的公共占位。
- `frontend/data/learning-cards.js`：正式学习 API 获取层。
- `frontend/data/connection-exercises.js`：Connection Exercise 1.0 获取、最小标准化及共享等级关联层。
- `frontend/data/practice-progress.js`：含义／接续练习共用的持久化轮次、题目完成和整轮完成请求层。
- `frontend/data/puzzle-rewards.js`：月度拼图及月份列表请求层，只使用相对学习 API。
- `frontend/components/puzzle-rewards.js`、`frontend/lib/puzzle-mask.js`：拼图月历页面和边缘显示映射，不读取后台草稿数据。
- `frontend/lib/card-model.js`：Schema 1.2 标准化及 `usages[]` 展开层。
- `frontend/lib/audio-player.js`：唯一音频播放状态；页面组件只声明已发布音频 URL。
- `frontend/components/grammar-card.js`：知识卡内容；不负责路由、请求或全局等级。
- `frontend/meaning-practice-app.js`：可复用含义练习控制器与渲染入口，不自动挂载。
- `frontend/meaning-practice-entry.js`：独立练习页面唯一自动启动入口；App 外壳不得导入它。
- `frontend/components/connection-practice.js`：接续练习的最小题目、反馈和完成视图，不负责请求或全局等级。
- `frontend/styles/tokens.css`：公共视觉令牌；`frontend/styles/app.css`：外壳及功能样式。
- `frontend/tests/`：前端统一测试入口。

## 页面与状态

普通页面使用 App 外壳：`#/rewards`、`#/learning`、`#/me`。`#/learning/cards`、`#/learning/meaning-practice` 与 `#/learning/connection-practice` 为沉浸页面，隐藏底部导航，并通过退出操作返回学习首页。

学习等级使用共享 `level`；账号身份和服务端确认设置由唯一 `auth-session.js` 管理，卡片索引和当前答题反馈仍为页面局部状态。含义／接续练习的轮次与已完成题由后台按当前已验证的有效登录账号、类型和等级持久化，前端进入时只恢复待完成题。音频播放器属于 App 级生命周期，切卡、切换内容面板或离开路由时停止。拼图历史和个人中心摘要沿用同一账号归属。

## 高冲突文件

`frontend/app.js`、`frontend/styles/app.css`、`app-router.js`、`learning-scope.js` 和 `app-shell.js` 由前端总控协调。功能分支优先新增自己的组件、状态机和测试；需要修改这些公共文件时，应先说明接入点，避免多个分支并行重写。
