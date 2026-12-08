# Railway 实现记录

已新增根Dockerfile、deploy/railway启动脚本、运行配置校验、Nginx与Supervisor配置；上传/主密钥使用同一个明确持久卷。标准数据库URL转换为asyncpg；强制HTTPS origin、Secure Cookie、正确卷和8080端口；迁移失败拒绝启动。部署步骤见deploy/railway/README.md。

2026-12-08实际验证：运行配置pytest19项通过（0.02s）；Ruff检查通过，格式化部署Python及测试；git diff --check通过。Docker build实际尝试，Docker Desktop无法解析registry-1.docker.io，Node/Python基础镜像未能下载，因此镜像构建、Nginx实际运行与线上端到端均待验证。无业务逻辑变动，未重跑此前27项后端/5项Vitest/6项Playwright，不将此前通过当成本次部署验收。

Railway尚无已授权账号/资源，本次未创建收费服务、未取得线上地址、未迁移本地数据。不将配置准备当成上线完成。状态：验证中（镜像源及平台账号阻塞）。

2026-12-08启动故障修复：线上日志显示迁移在切换到paperplane后仍继承HOME=/root，asyncpg检查默认证书路径时因无权限失败。入口现从账户读取主目录和名称，统一设置HOME/USER/LOGNAME，迁移、Nginx检查及Supervisor后端均继承；不放宽TLS、不修改目录权限或数据库。新增真实子进程主目录及启动链路传播回归，配置pytest现21项通过（13.14s），Ruff与diff检查通过。前端不适用。该提交尚待Railway重新部署验证迁移与健康检查；此前镜像构建受本地Docker镜像源阻塞，不能据单元测试声明线上启动通过。
