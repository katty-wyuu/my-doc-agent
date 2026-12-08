# Railway 部署

当前仓库提供根 Dockerfile：Nginx + FastAPI 一个 Web 服务，另配 PostgreSQL。默认建立全新线上库，不上传本地账号、文档、图片和密钥。

## 1. 账号及费用

用 GitHub 登录 Railway，授权 `katty-wyuu/my-doc-agent`。先查看账号当前套餐、试用限制和预计费用；Web 服务、数据库、磁盘及网络可能计费，不假定永久免费。确认预算后再创建资源；未授权前代理不代为创建。

## 2. 项目与数据库

新建项目，添加 PostgreSQL，命名为 `Postgres`。添加 GitHub Repo 服务，选择本仓库及 `main`，Root Directory 保持仓库根目录，使用根 Dockerfile。不要选择 `backend/` 或 `frontend/`，不要覆盖Start Command。

Web 服务先配置变量和持久卷，再正式部署。创建持久卷挂载 `/app/persistent`。必须使用该路径，保存图片和加密主密钥，缺少卷时应用会拒绝启动。部署期间数据库密码与主密钥不写到源码，不放构建参数。

## 3. Web 服务变量

| 变量 | 值 |
| --- | --- |
| DATABASE_URL | `${{Postgres.DATABASE_URL}}`（通过界面引用Postgres变量；数据库服务名称不同则调整） |
| APP_ORIGIN | 公网域名完整HTTPS地址，无末尾斜杠，如 `https://your-app.up.railway.app` |
| PORT | `8080` |
| SECURE_COOKIES | `true`（入口脚本也强制启用） |

Postgres的标准URL会在进程环境中转为asyncpg格式，保留原始凭据编码；请使用私网连接变量，不需要公开数据库端口。

`UPLOAD_DIR` 与 `AI_KEY_FILE` 由入口脚本固定到卷内。`AI_ENCRYPTION_KEY` 可以不填写，首次保存账号模型配置时自动创建受限权限主密钥文件。也可以在Railway Secrets中配置自己安全生成并备份的Fernet主密钥，不要随意改动。AI_API_KEY/AI_MODEL不必设置，用户在页面自行配置。

## 4. 域名及启动

Web 服务 Networking 中生成 Railway 公网域名，Target Port为8080。将该域名填入APP_ORIGIN后重新部署。首次自动构建/部署可能先因APP_ORIGIN或卷缺失退出，这是有意的配置保护；补齐后重新部署。

设置 Healthcheck Path 为 `/api/health`，启动探测超时可设120秒；单副本运行。平台TLS终止后转发到Nginx8080，API仅监听容器内部8000。启动先执行Alembic upgrade head，失败不会开放应用。不要配置额外pre-deploy迁移命令。

## 5. 验收与维护

Nginx 五类临时目录均固定到 `/tmp/paperplane-*`，镜像构建与运行启动均以应用用户检查配置。独立复现旧权限错误并验证修复（无数据库连接）：

```sh
docker build -f tests/integration/railway-nginx.Dockerfile -t my-doc-agent:nginx-check .
docker run --rm my-doc-agent:nginx-check
```

该检查使用 HTML 测试页面验证 HTTP，不替代完整应用及数据库的线上验收。

运行日志：Nginx 使用 `error_log stderr` 继承 Supervisor 日志描述符，避免普通用户重开 root 管道；Nginx 请求日志关闭，后端访问日志保留。Supervisor 主进程显式以 root 准备/管理子进程，后端及 Nginx 仍以 paperplane 运行。完整链路测试脚本为 `tests/integration/railway_supervisor_smoke.py`，需在最终镜像内以 root 运行，并传入隔离 PostgreSQL 与 tmpfs `/app/persistent`（及对应测试环境变量），不要连接生产库。

部署成功后用HTTPS打开页面：注册独立测试账号，创建/编辑文档并刷新验证保存；上传小图片；设置测试用模型密钥并确认隐藏保存；创建/撤销分享；重启服务验证文档、图片及账号配置保留。真实模型连接测试可能收费，需要用户自行触发，不作为自动化回归。

备份分别覆盖PostgreSQL、上传目录及加密主密钥。不要删除持久卷。改域名需要同步APP_ORIGIN。回退使用上一提交重新部署，保留DB和卷，不降级数据库。Railway账号状态、费用和资源实际部署须以控制台为准；本地镜像构建不等于线上验收。
