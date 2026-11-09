# 接续练习 Dify 部署指南

导入 `dify/connection-exercise-generation-v1.yml`，应用工作流版本保持 `connection-exercise-v1`。这是一套独立于知识卡抽取的 Workflow API；不要复用原抽取应用密钥。

1. 在 Dify 工作室导入 DSL，检查开始节点输入、LLM 节点和 End 节点输出。
2. 发布工作流并创建 `app-` 类型 API 密钥。
3. 在本地后台的密钥存储中配置 `CONNECTION_DIFY_API_KEY`；不得把密钥写入仓库、文档或日志。
4. 用一个候选运行，确认 End 节点返回候选 JSON；后台会保存原始响应，再由本地代码完成 offsets、指纹、形态和 Schema 校验。
5. 失败任务从最后安全阶段恢复；更换提示词或模型后提升 workflow version，并保留旧版本审计信息。

仓库自动测试只验证 DSL、提示词和调用合同。没有可用工作室和密钥时，不能把“本地通过”表述成“Dify 已部署”。
