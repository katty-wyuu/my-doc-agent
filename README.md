# 纸间 · Paperplane

面向个人创作的智能文档 MVP。React / Tiptap 编辑器，FastAPI 模块化后端，PostgreSQL 持久化。当前包括注册登录、文档管理、自动保存、图片、AI 修改预览与只读分享。实时多人编辑属于后续阶段。

## 本地开发

要求 Node 22.12+、Python 3.12+、uv、Docker。以下命令在项目根目录执行，注明 `cd backend` 的步骤除外。

```sh
npm ci
uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv/bin/python -e 'backend[dev]'
docker compose up -d postgres
```

如果已有本项目专用的 `paperplane-postgres` 容器运行于 54329，无需再启动 Compose 数据库；二者不能同时占用同一端口。

可在 `backend/.env` 配置 `.env.example` 列出的变量；默认本地配置可直接运行。分别开启两个终端：

```sh
cd backend
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

```sh
npm run dev
```

打开 http://127.0.0.1:5173 并注册账号。默认无种子用户、无模拟文档。前端将 `/api` 转发到 8000。请统一使用此地址；切换为 localhost 时同时调整 APP_ORIGIN。

## AI 配置

登录后点击右上角「AI 设置」（或编辑器 AI 面板内的设置入口），选择 OpenAI、DeepSeek 或 Moonshot，填写 API Key，点击「获取模型列表」，从下拉框选择文本对话模型。点击「测试连接」查看是否可用及耗时：测试仅发送固定短提示，不发送文档，但可能产生少量服务商费用。列表也可能包含不支持文本对话的模型，选择后可通过连接测试确认。测试不会自动保存配置。

点击「保存配置」后按账号默认持久保存，刷新、退出再登录或后端重启都保留。密钥保持密码输入，保存后不回显、不写入浏览器存储；留空保留同服务商密钥。换服务商需要重新填写，点击「清除已保存配置」回退环境配置。保存不调用模型。

账号密钥在数据库中使用 Fernet 加密，主密钥默认首次保存时生成到 `backend/data/ai.key`（0600），Compose 使用独立 `ai_secrets` 卷。也可通过 `AI_ENCRYPTION_KEY` 指定 Fernet 主密钥。备份时须分别保护数据库和主密钥；不要删除/替换主密钥，否则原配置无法解密，需要恢复备份或重新填写 API Key。不要把密钥目录提交或放入镜像。

在 `backend/.env` 中设置 `AI_API_KEY`、`AI_MODEL`，按需修改 `AI_BASE_URL` 为支持 Chat Completions 的服务地址。重启后端后生效。密钥只在服务端使用。

当前通过 SSE 发送等待心跳及最终结构化预览，并非逐 token 文本流。生成不会修改文档；点击「接受并替换」才替换正文，支持撤销。服务端未配置时显示提示，其他功能仍可使用。真实模型调用会产生供应商费用，自动测试均使用隔离适配器。

## 验证

```sh
npm run typecheck
npm test
npm run build
backend/.venv/bin/ruff check --config backend/pyproject.toml backend tests
backend/.venv/bin/ruff format --config backend/pyproject.toml --check backend tests
npm exec prettier -- --check frontend/src frontend/vite.config.ts tests/unit/frontend tests/e2e/documents.spec.ts playwright.config.ts
```

创建隔离测试数据库（专用容器名按启动方式替换；Compose 可使用 `docker compose exec postgres`）：

```sh
docker exec paperplane-postgres psql -U paperplane -d paperplane -c 'CREATE DATABASE paperplane_test;'
cd backend
DATABASE_URL=postgresql+asyncpg://paperplane:paperplane@127.0.0.1:54329/paperplane_test .venv/bin/alembic upgrade head
.venv/bin/pytest -q
```

端到端测试需本机 Google Chrome；自动启动专用测试后端（8001）和 Vite（5174），不会复用开发服务。测试使用独立数据库和 `.test-secrets` 加密文件，创建唯一账号，不清空开发库。

```sh
npm run test:e2e
```

如果本机依赖冷启动超过测试服务启动上限，可单独预启动 `tests/e2e/server.py` 的8001测试后端（`PYTHONPATH=backend backend/.venv/bin/python -m uvicorn server:app --app-dir tests/e2e --host 127.0.0.1 --port 8001`），以及5174预览（先`npm run build`，再`API_PROXY_TARGET=http://127.0.0.1:8001 npm run preview -w frontend -- --port 5174 --strictPort`），确认两个测试服务健康后执行 `PW_REUSE_TEST_SERVERS=1 npm run test:e2e`。该选项只用于已确认的隔离服务。

后端打包：

```sh
cd backend
.venv/bin/python -m build --no-isolation
```

## 容器运行

Railway 云部署使用仓库根目录的 Dockerfile，配置与操作步骤见 [Railway 部署说明](deploy/railway/README.md)。需单独 PostgreSQL、挂载 `/app/persistent` 的持久卷及 HTTPS 域名。现有 Compose 继续使用各自 Dockerfile。

```sh
docker compose config --quiet
docker compose up --build -d
```

打开 http://localhost:8080。Compose 读取根目录 `.env`，可配置 APP_ORIGIN、AI 等变量；本地开发后端读取 `backend/.env`。部署公网前应使用强数据库密码、HTTPS 和 `SECURE_COOKIES=true`，并将 APP_ORIGIN 设置为实际同源地址。数据库和上传目录使用独立持久卷；升级前备份二者。不要在已有用户数据的环境运行迁移降级或删除数据卷。

## 已知边界

- 第一阶段为单人编辑与只读分享，不包含实时协同。
- 分享链接为持有者可读；可撤销、重新生成，无自动到期设置。
- 冲突时保留当前编辑器内容，支持下载 JSON 草稿；重新载入前会确认丢弃。暂未提供草稿导入和历史恢复。
- 图片存本地持久卷，删除文档后失去访问权限；孤立文件清理策略尚未实现。
- 登录限流为单进程内存机制；多实例部署前需集中限流。AI 接口的集中配额管理未实现。
- 验证证据与未验证项见 `features/001-document-mvp/implementation.md`。

开发流程以 [AGENTS.md](AGENTS.md) 为准；需求索引见 [features/README.md](features/README.md)。
