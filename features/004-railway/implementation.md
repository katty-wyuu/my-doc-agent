# Railway 实现记录

已新增根Dockerfile、deploy/railway启动脚本、运行配置校验、Nginx与Supervisor配置；上传/主密钥使用同一个明确持久卷。标准数据库URL转换为asyncpg；强制HTTPS origin、Secure Cookie、正确卷和8080端口；迁移失败拒绝启动。部署步骤见deploy/railway/README.md。

2026-12-08实际验证：运行配置pytest19项通过（0.02s）；Ruff检查通过，格式化部署Python及测试；git diff --check通过。Docker build实际尝试，Docker Desktop无法解析registry-1.docker.io，Node/Python基础镜像未能下载，因此镜像构建、Nginx实际运行与线上端到端均待验证。无业务逻辑变动，未重跑此前27项后端/5项Vitest/6项Playwright，不将此前通过当成本次部署验收。

Railway尚无已授权账号/资源，本次未创建收费服务、未取得线上地址、未迁移本地数据。不将配置准备当成上线完成。状态：验证中（镜像源及平台账号阻塞）。
