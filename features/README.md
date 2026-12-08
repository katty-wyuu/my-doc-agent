# 需求索引

004：Railway 上线，阶段一，验证中（修复 Supervisor 下 Nginx 日志管道权限，待线上部署验收）。文档见 `004-railway/`，用例见 `tests/cases/004.md`。最终镜像完整入口已在隔离 PostgreSQL/临时卷上通过迁移、普通用户服务启动、静态页与代理健康 HTTP200；线上业务验收待新部署。

003：模型选择、持久配置与连接测试，阶段一，验证中。文档见 `003-persistent-ai/`，用例见 `tests/cases/003.md`。后端测试与构建通过；浏览器及容器验证见实现记录。

002：界面 AI 配置，阶段一，验证中。文档见 `002-ai-settings/`，用例见 `tests/cases/002.md`。

| 编号 | 名称 | 阶段 | 状态 | 文档 |
| --- | --- | --- | --- | --- |
| 001 | 单人智能文档 MVP | 一 | 验证中（环境阻塞） | [需求](001-document-mvp/requirements.md) · [方案](001-document-mvp/plan.md) · [实现](001-document-mvp/implementation.md) · [审查](001-document-mvp/review.md) |
