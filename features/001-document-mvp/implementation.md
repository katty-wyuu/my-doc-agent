# 实现与验证

状态：验证中；本机工作区在 2026-12-08 出现间歇性文件读取 `ETIMEDOUT`，完整测试因此尚未全部通过，不能标记已完成。

## 已实现

- React/Tiptap 工作台、注册登录、文档列表、搜索、富文本编辑与移动端布局。
- 串行防抖自动保存，保存成功后才显示已保存；失败保留草稿并支持重试/下载，409 冲突不覆盖服务端内容。
- FastAPI 模块化后端、PostgreSQL JSONB、稳定块 ID、纯文本投影、Schema 与内容版本；Alembic 初始迁移。
- 私有图片上传与重编码、文档关联校验；只读分享创建、撤销及匿名页面。
- AI 服务端适配器、SSE 心跳和结构化预览；接受前检查版本，接受才写回编辑器并立即保存，支持撤销。
- Docker Compose、Nginx 同源代理、前后端 Dockerfile、配置示例及 README。

## 已执行验证

- `npm run typecheck`：通过（首次发现并修复图标、ref 类型和 Vite 版本冲突；修复后通过）。
- `npm test`：5 个 Vitest 自动保存用例通过。
- `npm run build`：通过；拆分 Tiptap/ProseMirror 编辑器 chunk 后重新配置。
- `backend/.venv/bin/ruff check ...`：通过。
- 后端打包 `python -m build --no-isolation`：成功生成 sdist 和 wheel。
- Alembic：开发库和独立 `paperplane_test` 测试库升级成功。
- npm audit：升级 Vitest 后 0 个已知漏洞。
- pytest 曾运行到 9 项中 8 项通过；图片分享用例因 Playwright 清理 `test-results` 时同时删除上传文件而失败。上传目录已移至 `.test-uploads`，但受后述环境问题影响，修复后的完整重跑尚未完成。
- Playwright 已启动真实 FastAPI、Vite、Chrome 和 PostgreSQL。首轮发现 AI 接受后的保存等待问题并已增加显式 flush；完整重跑尚未完成。
- `docker compose config --quiet`：通过。

## 待验证与阻塞

- 本机文件系统在读取 `node_modules`、Python 虚拟环境和项目文件时持续出现间歇性 `ETIMEDOUT`；Vitest、pytest、Vite 和 Chrome 进程可能长期卡住或读到截断文件。已停止残留进程。
- 需在文件系统恢复后重跑：完整 pytest、5 项 Playwright、最终 typecheck/Vitest/build/lint/format。
- 容器构建未完成：Docker Hub 对 node/nginx/python 基础镜像 metadata 请求超时。Compose 语法已验证，但镜像产物仍待验证。
- 真实 AI 模型未联调，因为未配置用户密钥；自动化使用依赖替换的隔离适配器。
