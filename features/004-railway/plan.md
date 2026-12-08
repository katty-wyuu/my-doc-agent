# Railway 方案

Supervisor 日志故障修复：直接普通用户启动测试未覆盖 root Supervisor 建立管道后 setuid 的行为。本次使用 Nginx 的 error_log stderr 特殊值继承已打开的描述符；关闭会重新打开 /dev/stdout 的 Nginx access_log，保留后端访问日志。Supervisor 显式 user=root，两个 program 继续 user=paperplane。无业务接口、权限、数据库结构或持久卷变化。增加完整启动入口集成脚本，在临时 PostgreSQL/临时卷验证迁移、Supervisor 两进程 RUNNING、HTTP 静态页与代理健康、运行 UID 和日志无 FATAL；另用 root 管道 + 非root 子进程复现旧配置并验证修复。先编写用例再改配置；回退提交即可，不能通过放宽 /dev 权限处理。前端 Vitest 无变更不适用。

Nginx 启动故障修复：现有配置仅覆盖 client/proxy 临时目录，发行包启用的 FastCGI/uWSGI/SCGI 模块仍使用 /var/lib/nginx 默认目录。补齐三类 temp_path 到 /tmp/paperplane-*，保持 UID、代理、TLS、持久卷与业务接口不变。先补用例，再改配置；优先通过现有 Docker 环境以非 root 运行 nginx -t 及启动/HTTP 验证，同时增加镜像构建期同用户 nginx -t 保护。无法取得镜像时如实记录阻塞。回退配置提交即可，无数据迁移；前端与模型测试不适用。

启动故障补充：切换 UID 不会切换 HOME，asyncpg 因继承 /root 而无法检查默认 TLS 证书路径。启动时从系统账户读取 pw_dir、pw_name，统一设置 HOME/USER/LOGNAME，供迁移、Nginx 检查及 Supervisor 子进程继承。保留 SSL、非 root 身份和全部业务配置。单元测试验证真实子进程的 Path.home()，并验证启动入口在迁移和 Supervisor 启动前设置环境；不修改数据库或权限边界。回退仅还原入口代码。

现有 Compose 分离部署保持原样。新增独立 Railway 多阶段 Dockerfile：Node 构建静态页，Python 安装后端，Nginx 提供静态文件并转发127.0.0.1:8000，Supervisor管理两进程；前后端同一个Web服务，另接PostgreSQL。这样避免跨服务代理和Cookie跨域，保持现有模块化单体技术栈。

Railway自动识别根Dockerfile；新增根Dockerfile仅供Railway，Compose仍显式使用既有文件。部署设置健康检查/api/health，目标端口8080，单副本。HTTPS由Railway边缘终止，APP_ORIGIN必须精确HTTPS域名，Secure Cookie启用。代理只信任同容器Nginx；数据库URL统一转换为postgresql+asyncpg。迁移在启动脚本运行，失败立即退出；不使用pre-deploy读取持久卷。

挂载/app/persistent，目录包含uploads和ai.key。启动必须确认RAILWAY_VOLUME_MOUNT_PATH精确匹配；mkdir后只调整这两个明确目录的所属，不递归修改或清空文件。容器root仅负责目录和Supervisor，业务与Nginx以paperplane用户运行。主密钥不打印。URL和凭据不作为构建参数。

不创建可能弃用的railway.toml；通过根Dockerfile及Railway控制台配置。可行性风险：Docker镜像源网络、Railway账号与预算尚缺；构建/运行须实际验证。默认新库，不移动本地数据。费用和授权是上线前用户决策，不能隐含创建付费资源。

实施顺序：用例→部署文件/入口校验→单元/静态/构建验证→自审/上传→用户授权Railway→线上验收。无业务接口或Schema变更，现有Alembic升级head。回退保留数据库和卷，重新部署上一提交；不运行down -v或降级数据库。首次上线为空库。

验证映射见tests/cases/004.md。pytest覆盖URL规范化、Origin与卷校验和环境错误；Vitest/现有端到端为业务回归参考，新增运行环境需线上Playwright验证，不冒用本地通过结果。数据库/上传/密钥分别备份，证据写implementation。未完成线上测试不标完成。
