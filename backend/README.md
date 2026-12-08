# Paperplane API

Python 3.12+ 的 FastAPI 模块化单体。完整安装、数据库迁移、运行和验证步骤见根目录 README.md。

从本目录启动：`.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`。

生产构建上下文为仓库根目录，Dockerfile 位于 `backend/Dockerfile`。环境变量见根目录 `.env.example`；AI 配置仅存在于服务端。
