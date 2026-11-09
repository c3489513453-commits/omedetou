# 本机 Dify／TTS 启动入口修复

用户反馈原桌面入口仅打开Docker。现场核实desktop-linux引擎正常，但Dify所需多个镜像缺失，下载CloudFront依赖时EOF中断，容器未创建。保留既有compose及bind数据目录，用串行compose启动并重试缓存下载后，所有必要容器启动；localhost/apps返回200，console/api/setup返回finished。未重建、删除任何数据卷，未提交真实模型任务。

桌面 `打开 Dify.lnk` 继续指向 `scripts/open-dify.ps1`。新版使用 `service-launcher-ui.ps1` 显示中文等待窗口、串行准备依赖、失败最多重试3次、写入 `.tmp/service-launchers/` 日志、用mutex防重复启动；Dify就绪后自动打开apps。

新增桌面 `启动 TTS.lnk` 指向 `scripts/start-tts.ps1`，启动 `D:/02日语/AivisSpeech-Engine/Windows-x64/run.exe`，仅本机10101，启动后打开docs。已有服务就绪时不重复启动，已有启动进程则等待。启动日志保存在项目.tmp/service-launchers/。

TTS声音和BERT缓存曾因MSIX应用重定向保存在 `LocalAppData/Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Roaming/AivisSpeech-Engine`，而桌面启动使用普通Roaming。恢复缺失的4个aivmx及8个BERT缓存文件，不覆盖已有文件、不删除缓存；启动脚本也会复用这些缺失缓存。最终TTS version1.2.0、docs200、speakers包含にせ/ノーマル style1937616896。未合成正式音频、未操作学习数据库。

验证：三个PowerShell脚本在WindowsPowerShell5语法检查通过，两桌面快捷方式目标exe及脚本存在；Dify页面200、API setup finished；TTS version/docs/speakers均实测。命令工具禁止直接打开.lnk或URL，Computer Use本机管道也不可用，因此未代用户双击验收；通过Codex打开两个页面的请求返回queued。服务实际已运行，用户可双击桌面入口或直接打开相应URL。
