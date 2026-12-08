# 技术方案

## 架构与可行性
React + TypeScript + Vite，Tiptap + Zustand + Tailwind；FastAPI + Pydantic v2 + SQLAlchemy Async + Alembic + PostgreSQL JSONB。模块化单体，暂不需要 Redis 或任务队列。开发使用隔离 PostgreSQL 容器，端到端测试使用另一数据库。

认证采用服务端随机会话 token，经 HttpOnly、SameSite=Lax cookie 传递；只存 token 摘要，固定过期，生产开启 Secure cookie。所有写入校验 Origin，生产前后端同源，通过 Nginx 转发。密码使用 scrypt。登录限制按进程限流，生产多实例前需升级集中限流。

文档以 UUID 标识，内容 JSONB、纯文本、Schema 版本、内容版本、所属用户、标题和时间独立存储。一次带 `version` 的条件 UPDATE 原子递增版本，零行更新返回 409；不使用读后无条件覆盖。第一版仅 owner 可编辑，分享访客是 viewer。

## 接口契约
- `/api/auth/register`、`login`：POST email/password/name；返回用户及 cookie。`me` GET，`logout` POST。
- `/api/documents`：GET 列表、POST 新建。`/{id}`：GET、PATCH `{title, content, version}`、DELETE。失败返回 detail；未认证 401，无权访问统一 404，冲突 409。
- `/{id}/files`：POST multipart；返回同源图片路径。GET `/api/files/{id}` 强制校验文档归属或 `share` 凭证，最大 5 MB，检查签名及扩展类型。
- `/{id}/share`：POST 创建随机 token、DELETE 撤销；GET `/api/shares/{token}` 仅返回公开文档，不返回用户或内部凭证。分享 token 数据库存摘要。
- `/{id}/ai`：POST `{action, version}`；权限与版本校验后，SSE 发送 `preview`（结构化替换结果）或 `error`。模型调用经服务端 OpenAI 兼容 HTTP 适配器；设置超时和输入长度限制，密钥不进入浏览器。预览基于整份文档，接受前前后端分别以版本保护，写回编辑器后沿用自动保存。

## 前端与并发
左侧工作区导航、中部文档列表、右侧纸张编辑区；AI 独立侧栏。风格使用低饱和底色、紫色强调和中文排版。无假协作者或假保存状态。

保存调度器使用防抖和串行队列，保存期间新编辑保留为下一次保存；收到成功后才前进版本。失败保留编辑器内容、可导出本地草稿和重试。切换、删除、退出遇到未保存内容时阻止或确认，beforeunload 保护关闭页面。409 不自动重试覆盖，需手动恢复。

## 测试与风险
测试映射见 `tests/cases/001.md`。Vitest 验证保存队列的并发与失败，pytest 使用真实 PostgreSQL 验证权限、会话、版本竞争、分享、上传和 AI 测试适配器，Playwright 连接真实后端执行登录/创建/编辑/刷新/分享。

依赖下载、Docker 权限与浏览器环境需实际验证。无密钥只能验证 AI 测试适配器和未配置错误，不能宣称真实模型联调。结构化 JSON 只允许支持的节点与属性，避免不可信链接/HTML。图片仅支持安全栅格格式。上传与数据库回滚需清理新文件，部署时挂载持久卷。

## 影响、迁移与回退
影响全新前后端、数据库、文件、AI 和部署，无旧系统兼容迁移。Alembic 初始化建表；回退前备份数据库及上传目录，降级会删表仅可用于无业务数据的隔离环境。生产发布不在本次范围。按需求文档任务顺序实施，不引入未来阶段基础设施。
