# Railway 实现记录

2026-12-09 Supervisor 日志修复：Nginx 改用特殊值 error_log stderr，避免重新打开 root Supervisor 的管道；access_log off 取消重复请求日志，保留后端访问输出；Supervisor 显式 user=root，两业务程序仍 user=paperplane。完整镜像 my-doc-agent:railway-log-fix 构建成功。新增 railway_supervisor_smoke.py 在最终镜像以 root 运行，临时 PostgreSQL16 网络及 tmpfs 数据/应用卷隔离生产：复现旧 stderr/stdout 两种权限错误，确认新配置通过、真实入口迁移成功、两程序 RUNNING 且 UID 为 paperplane、静态页与经代理的 SELECT 1 健康检查均 HTTP200、停止进程完成。无真实模型或生产数据访问。Ruff 格式化/检查通过，首次 diff 检查遇到本地 mmap Operation canceled，随后重跑通过。前端 Vitest/业务 E2E 无业务变化不重复，本次完整容器健康检查不代替线上注册、保存、分享等验收。

最终镜像启动回归也通过：`docker run --rm --user paperplane --mount type=bind,source=/Users/shuangyuzuoxiaolan/Documents/my-doc-agent/tests/integration/railway_nginx_smoke.py,target=/test.py,readonly my-doc-agent:railway-nginx-fix python /test.py` 验证旧故障、新配置检查、普通用户启动、实际生产 index.html 返回 HTTP 200；不连接数据库。完整应用后端与线上端到端仍待验证。

本次最终构建：`docker build -t my-doc-agent:railway-nginx-fix .` 已成功，包含前端 TypeScript/Vite 生产构建、后端 wheel 安装和普通用户 nginx -t。`docker build -f tests/integration/railway-nginx.Dockerfile -t my-doc-agent:nginx-check .` 及 `docker run --rm my-doc-agent:nginx-check` 已成功。新增脚本 Ruff 格式化与检查通过，git diff --check 通过。随后重复 Ruff 检查曾被环境以137结束，pytest 两次因本地依赖读取长时间无进展而主动中断，未得到新单元结果；本次 Python 业务无变更，主要回归证据为实际容器测试。上述证据更新后以本段为准；线上应用健康与真实 DB 迁移仍待新部署。

2026-12-09 Nginx 权限修复：补齐 fastcgi/uwsgi/scgi_temp_path 至 /tmp/paperplane-*，原 client/proxy 路径保持。Dockerfile 增加 paperplane 身份的构建期 nginx -t，之后恢复 root 执行原入口以准备卷。新增 tests/integration/railway_nginx_smoke.py 与独立测试镜像 railway-nginx.Dockerfile：普通用户复现旧配置 /var/lib/nginx/fastcgi Permission denied，再检查新配置、实际启动、HTTP 200 和全部五类目录可写。已在同源 Python slim + Debian Nginx 容器实际通过。测试无数据库，无模型调用；HTML 夹具不代表完整应用 E2E。完整镜像构建仍进行中；前端生产构建已通过。Vitest/业务 Playwright 无新增业务改动不重复，线上验收待部署。常规 pytest 曾卡在本地 pytest_asyncio 包元数据读取并中断，未将其记为通过。

已新增根Dockerfile、deploy/railway启动脚本、运行配置校验、Nginx与Supervisor配置；上传/主密钥使用同一个明确持久卷。标准数据库URL转换为asyncpg；强制HTTPS origin、Secure Cookie、正确卷和8080端口；迁移失败拒绝启动。部署步骤见deploy/railway/README.md。

2026-12-08实际验证：运行配置pytest19项通过（0.02s）；Ruff检查通过，格式化部署Python及测试；git diff --check通过。Docker build实际尝试，Docker Desktop无法解析registry-1.docker.io，Node/Python基础镜像未能下载，因此镜像构建、Nginx实际运行与线上端到端均待验证。无业务逻辑变动，未重跑此前27项后端/5项Vitest/6项Playwright，不将此前通过当成本次部署验收。

Railway尚无已授权账号/资源，本次未创建收费服务、未取得线上地址、未迁移本地数据。不将配置准备当成上线完成。状态：验证中（镜像源及平台账号阻塞）。

2026-12-08启动故障修复：线上日志显示迁移在切换到paperplane后仍继承HOME=/root，asyncpg检查默认证书路径时因无权限失败。入口现从账户读取主目录和名称，统一设置HOME/USER/LOGNAME，迁移、Nginx检查及Supervisor后端均继承；不放宽TLS、不修改目录权限或数据库。新增真实子进程主目录及启动链路传播回归，配置pytest现21项通过（13.14s），Ruff与diff检查通过。前端不适用。该提交尚待Railway重新部署验证迁移与健康检查；此前镜像构建受本地Docker镜像源阻塞，不能据单元测试声明线上启动通过。
