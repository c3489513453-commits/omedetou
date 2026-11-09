# Dify 本地安装说明

验证日期：2026-09-28  
Dify 版本：1.17.1  
Docker Desktop：4.93.0  
Docker Engine：29.8.1  
WSL：2.7.14.0

## 安装位置

Dify 运行文件位于：

```text
D:\02日语\おめでどう\.worktrees\dify-local\runtime\dify
```

`runtime/`、`.env`、容器数据和日志均已被 Git 忽略。不要将 DeepSeek API Key 写入受版本控制的文件。

## 访问地址

- 首次初始化：<http://localhost/install>
- 后续访问：<http://localhost/>

Web、HTTPS 和插件调试端口分别只监听 `127.0.0.1:80`、`127.0.0.1:443` 和 `127.0.0.1:5003`，不对局域网或公网暴露。

## 启动与停止

打开 PowerShell，运行：

```powershell
Set-Location 'D:\02日语\おめでどう\.worktrees\dify-local\runtime\dify\docker'
docker compose up -d
```

停止 Dify：

```powershell
Set-Location 'D:\02日语\おめでどう\.worktrees\dify-local\runtime\dify\docker'
docker compose stop
```

重新启动：

```powershell
Set-Location 'D:\02日语\おめでどう\.worktrees\dify-local\runtime\dify\docker'
docker compose restart
```

查看状态：

```powershell
Set-Location 'D:\02日语\おめでどう\.worktrees\dify-local\runtime\dify\docker'
docker compose ps -a
```

## 本地配置

- 私密配置：`runtime/dify/docker/.env`
- 仅本机端口绑定：`runtime/dify/docker/docker-compose.override.yaml`
- Docker Engine 下载并发数已调为 1，用于规避当前网络的镜像 CDN EOF 中断。
- Docker Engine 原配置备份：`C:\Users\LENOVO\.docker\daemon.json.codex-backup`

## MinerU 连接约定

Dify 容器访问 Windows 主机上的 MinerU 时，应使用：

```text
http://host.docker.internal:8000
```

不能在容器中使用 `127.0.0.1:8000`，因为那会指向容器自身。待 MinerU API 启动后再执行容器到主机的连通性验证。

## 当前验证

- Docker Engine 可用；
- Dify Compose 配置校验通过；
- Dify 安装页返回 HTTP 200；
- Dify 后端初始化接口返回 HTTP 200；
- PostgreSQL、Redis、Sandbox 和 Local Sandbox 健康检查通过；
- 所有对外端口只绑定到 `127.0.0.1`。

DeepSeek 模型和 API Key 尚未配置，留待下一阶段。
