# 接续练习迁移指南

迁移文件为 `alembic/versions/0005_connection_exercises.py`，新增候选、生成任务、原始输出、练习、版本、发布与审核问题七张表，不改写原卡片 JSON。

上线步骤：备份 SQLite，停止写入，执行 `alembic upgrade head`，运行健康检查和候选列表空态检查，再恢复服务。回滚演练使用临时数据库执行 `upgrade head → downgrade 0004 → upgrade head`。

生产 downgrade 会删除七张新表及其中数据，因此只允许在已验证备份可恢复、且明确接受丢弃接续练习数据时执行。普通代码回滚优先保留数据库表，不要为回滚应用而破坏历史。
