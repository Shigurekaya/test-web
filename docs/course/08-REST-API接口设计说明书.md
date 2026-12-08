# 智慧企业知识财富库系统 V2.0
## REST API 接口设计说明书

| 项目 | 内容 |
|---|---|
| 系统名称 | 智慧企业知识财富库系统（Enterprise Knowledge Wealth Base） |
| 文档版本 | V2.0 |
| 文档日期 | 2026-12-06 |
| 接口风格 | REST + JSON over HTTP |
| 后端框架 | Flask 3 |
| 数据访问 | SQLAlchemy + SQLite |
| 认证方式 | Flask-Login 服务端会话 Cookie |
| 前端调用 | Vue 3 + Vite，同源 `/api`；开发环境由 Vite 代理到 Flask |
| 主要实现 | `app/api.py`、`app/models.py`、`app/services/rag.py`、`app/services/graph.py` |
| 前端客户端 | `frontend/src/api/client.js` |

> 本文以当前仓库中的 Flask 实现为准，描述 V2.0 前后端分离后的 JSON API。接口路径均以 `/api` 为前缀；所有业务页面通过 `frontend/src/api/client.js` 调用，请求默认携带 `credentials: 'include'`，以便浏览器发送会话 Cookie。

---

## 1. 概述

### 1.1 设计目标

1. **前后端分离**：Vue 3 单页应用负责页面与交互，Flask 负责认证、权限、业务规则与数据持久化。
2. **统一资源命名**：以 `/api` 为前缀，按认证、工作台、文档、收藏、分类、问答、图谱、管理、关于/健康分组。
3. **服务端权威鉴权**：前端隐藏按钮只是体验优化，真正的角色与密级判断在 API/服务层完成。
4. **可追溯**：登录、文档查看/编辑、问答等关键动作写入 `audit_logs`；问答结果保存来源。
5. **可演示、可测试**：接口返回结构稳定，便于 Vue 前端联调、pytest 契约测试与验收演示。

### 1.2 基础地址与传输

| 项目 | 约定 |
|---|---|
| 基础路径 | `/api` |
| 本地服务地址 | `http://127.0.0.1:5000/api` |
| 前端开发地址 | `http://127.0.0.1:5173`，Vite 将 `/api` 代理到 `http://127.0.0.1:5000` |
| 生产/演示入口 | `start.ps1` 启动后访问 `http://127.0.0.1:5000/ui/` |
| 协议 | HTTP（本机演示）；公网部署应使用 HTTPS |
| 请求编码 | UTF-8 |
| 请求/响应格式 | `application/json`；登录/写接口也兼容表单体，但 Vue 客户端统一发送 JSON |
| 时间格式 | `YYYY-MM-DD HH:MM:SS`，服务端本地时间，不带时区后缀 |
| 字符集 | `app.json.ensure_ascii = False`，中文直接输出，不转义为 `\uXXXX` |

### 1.3 同源、跨域与客户端约定

- 当前 Flask 未单独配置 CORS，Vue 生产构建作为同源静态资源提供服务；开发环境由 Vite 代理 `/api`。
- 前端客户端默认请求头：
 - `Accept: application/json`
 - 有请求体时：`Content-Type: application/json`
 - `credentials: 'include'`
- 因认证依赖会话 Cookie，跨域调用必须同时配置 CORS 凭据与 `SameSite`/Secure Cookie，本项目当前不提供跨域 SDK。
- 所有需要登录的接口在未认证时返回 **401 JSON**，不会重定向到 HTML 登录页。

### 1.4 版本与兼容性

| 项目 | 说明 |
|---|---|
| 当前 API 版本 | V2.0（与 `app/meta.py` 中 `APP_VERSION = "2.0"` 一致） |
| 兼容页面 | 旧 Jinja 页面仍保留；V2.0 Vue 前端以 `/api` 为主边界 |
| 旧接口对照 | UML 图中 `/auth/login`、`/qa/` 为早期页面路由；REST 对应为 `/api/auth/login`、`/api/qa/ask` |
| 健康检查 | 主接口 `/api/health`；兼容入口 `/health`（返回结构略有差异） |
| 版本演进 | 新增字段应保持向后兼容；破坏性变更需提升版本并同步本文与前端客户端 |

### 1.5 接口分组与端点总览

本系统 V2.0 共有 **27 个主要方法/路径组合**（`GET /api` 与 `GET /api/` 视为同一端点别名；兼容 `/health` 不计入 27 个 REST 端点）。

| 分组 | 方法 | 路径 | 用途 | 权限 |
|---|---|---|---|---|
| 系统 | GET | `/api` | API 根信息 | 公开 |
| 系统 | GET | `/api/health` | 健康检查 | 公开 |
| 系统 | GET | `/api/meta` | 元信息、演示账号、枚举标签 | 公开 |
| 认证 | POST | `/api/auth/login` | 登录 | 公开 |
| 认证 | GET | `/api/auth/session` | 查询当前会话 | 公开（匿名返回 null） |
| 认证 | GET | `/api/auth/me` | 当前用户资料 | 已登录 |
| 认证 | POST | `/api/auth/logout` | 退出 | 已登录 |
| 工作台 | GET | `/api/dashboard` | 工作台统计与摘要 | 已登录 |
| 文档 | GET | `/api/documents` | 文档列表/检索/筛选/分页 | 已登录 |
| 文档 | GET | `/api/documents/favorites` | 我的收藏 | 已登录 |
| 文档 | GET | `/api/documents/{id}` | 文档详情 | 已登录且可查看 |
| 文档 | POST | `/api/documents` | 新建文档 | 已登录 |
| 文档 | PUT | `/api/documents/{id}` | 编辑文档 | 作者或管理员 |
| 文档 | DELETE | `/api/documents/{id}` | 删除文档 | 作者或管理员 |
| 收藏 | POST | `/api/documents/{id}/favorite` | 收藏/取消收藏切换 | 已登录且可查看 |
| 分类 | GET | `/api/categories` | 分类列表 | 已登录 |
| 分类 | POST | `/api/categories` | 新增分类 | 管理员 |
| 问答 | GET | `/api/qa` | 问答页初始化、建议与历史 | 已登录 |
| 问答 | POST | `/api/qa/ask` | 提交问题并生成回答 | 已登录 |
| 问答 | GET | `/api/qa/history/{id}` | 问答历史详情 | 本人或管理员 |
| 图谱 | GET | `/api/graph` | 权限裁剪后的图谱数据 | 已登录 |
| 图谱 | GET | `/api/graph/manage` | 图谱维护面板数据 | 管理员 |
| 图谱 | POST | `/api/graph/nodes` | 新增/复用节点 | 管理员 |
| 图谱 | POST | `/api/graph/edges` | 新增关系 | 管理员 |
| 管理 | GET | `/api/admin/users` | 用户列表与文档贡献 | 管理员 |
| 管理 | GET | `/api/admin/audits` | 审计日志列表 | 管理员 |
| 关于 | GET | `/api/about` | 关于页数据与可见范围统计 | 已登录 |

---

## 2. 认证方式

### 2.1 会话认证

系统使用 **Flask-Login 服务端会话**：

1. 客户端调用 `POST /api/auth/login` 提交用户名和密码。
2. 校验通过后，Flask-Login 在响应中设置会话 Cookie。
3. 浏览器后续请求自动携带 Cookie；前端 `fetch` 使用 `credentials: 'include'`。
4. 受保护接口通过 `api_login_required` 检查 `current_user.is_authenticated`。
5. 管理员接口再通过 `api_admin_required` 检查 `current_user.is_admin`。
6. 退出调用 `POST /api/auth/logout`，清除当前会话并写审计。

**认证不是 Bearer Token**：V2.0 未提供 JWT/OAuth Access Token，也不从 `Authorization` 头读取凭证。本地测试默认依赖同源 Cookie 会话。

### 2.2 登录请求与安全约束

`POST /api/auth/login` 请求体：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `username` | string | 是 | 用户名，首尾空白会被去除 |
| `password` | string | 是 | 密码，不能为空 |
| `remember` | boolean | 否 | 是否启用 Flask-Login 的 remember 机制；缺省为 false |

安全约束：

- 密码使用 Werkzeug 带盐慢哈希存储，数据库中不保存明文（`User.password_hash`）。
- 同一来源 IP 在默认 300 秒窗口内失败达到 8 次后，后续登录请求返回 429 和 `retry_after`；成功登录清零计数。
- 失败登录写入 `audit_logs(action="login_failed")`，成功登录写入 `action="login"`。
- 会话 Cookie 配置为 `HttpOnly=True`、`SameSite=Lax`；生产配置可设置 `SESSION_COOKIE_SECURE`。
- 当前版本未引入独立 CSRF Token；同源部署与 `SameSite=Lax` 是现有边界，若改为跨域或高安全场景应补充 CSRF 防护。

### 2.3 认证相关响应

| 场景 | HTTP | 响应 |
|---|---:|---|
| 登录成功 | 200 | `{"user": UserPayload, "message": "登录成功"}` |
| 用户名或密码错误 | 401 | `{"error": "用户名或密码错误", "code": "INVALID_CREDENTIALS"}` |
| 登录锁定 | 429 | `{"error": "登录失败次数过多，请 N 秒后再试", "retry_after": N}` |
| 未登录访问受保护接口 | 401 | `{"error": "请先登录后再访问", "code": "AUTH_REQUIRED"}` |
| 非管理员访问管理接口 | 403 | `{"error": "需要管理员权限", "code": "FORBIDDEN"}` |
| 会话查询（匿名） | 200 | `{"user": null}` |

---

## 3. 统一响应与错误码

### 3.1 成功响应风格

API 不使用统一的 `{code, data}` 外层，而是按资源返回有语义的对象，例如：

- `{"items": [...], "pagination": {...}}`
- `{"document": {...}, "related": [...], "can_edit": true}`
- `{"answer": "...", "sources": [...], "fragments": [...]}`
- `{"message": "..."}`

这样做的目的是让前端直接读取资源字段；失败时统一使用 `error` 与 `code`（部分限流响应额外包含 `retry_after`）。

### 3.2 错误结构

常规业务错误：

字段校验错误可附加 `fields`：

### 3.3 错误码表

| `code` | HTTP | 触发条件 | 典型接口 |
|---|---:|---|---|
| `AUTH_REQUIRED` | 401 | 未登录访问受保护接口 | `/api/dashboard`、`/api/documents`、`/api/about` |
| `INVALID_CREDENTIALS` | 401 | 用户名不存在或密码错误 | `POST /api/auth/login` |
| `FORBIDDEN` | 403 | 已登录但无角色/数据权限 | 管理接口、隐藏文档、他人文档编辑 |
| `NOT_FOUND` | 404 | 文档/问答记录/资源不存在 | 文档详情、问答历史 |
| `VALIDATION_ERROR` | 400 | 必填项缺失、分类不存在、分类重名等 | 登录之外的写接口 |
| 无 `code` + `retry_after` | 429 | 登录失败限流锁定 | `POST /api/auth/login` |

### 3.4 HTTP 状态码约定

| 状态码 | 含义 | 本系统用法 |
|---:|---|---|
| 200 | OK | 查询成功、登录成功、更新成功、收藏切换成功 |
| 201 | Created | 新建文档、新建分类、新增图谱节点/边 |
| 400 | Bad Request | 参数/业务校验失败 |
| 401 | Unauthorized | 未登录或凭据错误 |
| 403 | Forbidden | 角色不足或文档/问答越权 |
| 404 | Not Found | 资源不存在 |
| 429 | Too Many Requests | 登录窗口内失败过多 |
| 500 | Internal Server Error | 未预期异常；当前全局错误页主要服务于旧页面，业务 API 正常路径不返回裸堆栈 |

> 说明：未命中路由时 Flask 的全局 404 处理器可能返回旧的 HTML 错误页，这不属于本文定义的业务 API 错误契约；调用已定义接口时，业务错误按上表返回 JSON。

### 3.5 错误示例

**未登录**

**无权查看机密文档**

---

## 4. 分页与筛选约定

### 4.1 文档分页

`GET /api/documents`：

| 参数 | 类型 | 默认 | 约束 | 说明 |
|---|---|---:|---|---|
| `page` | integer | 1 | 最小 1；超过总页数时钳制到最后页 | 页码 |
| `per_page` | integer | 9 | 1～50 | 每页数量 |
| `q` | string | 空 | — | 标题/摘要/正文/标签关键词 |
| `category_id` | integer | 空 | 必须是有效分类才参与过滤 | 分类 |
| `department` | string | 空 | 与文档部门精确匹配 | 部门 |
| `visibility` | string | 空 | `public/internal/secret` | 密级 |
| `sort` | string | `updated` | `updated/title/department` | 排序；存在 `q` 时按相关度排序，`sort` 被忽略 |

`pagination` 对象：

约定：

- 即使总数为 0，`pages` 也返回 1（后端使用 `max(..., 1)`）；
- `page` 超出范围时自动回退到最后一页；
- 列表只返回当前用户可见的 **已发布** 文档；
- 有关键词时，`rank_documents()` 按标题、标签、摘要、正文和分词重叠加权排序。

### 4.2 审计分页

`GET /api/admin/audits` 固定每页 **25** 条，不提供 `per_page` 参数：

| 参数 | 类型 | 说明 |
|---|---|---|
| `action` | string | 仅接受合法动作代码；非法值忽略 |
| `user` | string | 按用户名模糊匹配 |
| `detail` | string | 按明细模糊匹配 |
| `page` | integer | 最小 1，超出时钳制到最后页 |

### 4.3 非分页列表

以下接口返回完整或固定上限列表，不使用 `pagination`：

- `GET /api/documents/favorites`：当前用户全部可见收藏；
- `GET /api/categories`：全部分类；
- `GET /api/admin/users`：全部用户；
- `GET /api/qa`：最近 20 条本人问答；
- `GET /api/graph/manage`：最近 60 个节点和最近 60 条边；
- `GET /api/graph`：权限裁剪后的完整图谱。

---

## 5. 公共数据结构

## 6. 系统、认证与工作台接口

## 7. 文档接口

## 8. 分类接口

## 9. 智能问答接口

## 10. 知识图谱接口

## 11. 管理接口

## 12. 关于与健康接口表

## 13. 权限矩阵

### 13.1 角色级权限

| 能力 | 匿名 | 普通员工 | 管理员 |
|---|---|---|---|
| 查看元信息/健康 | 可 | 可 | 可 |
| 登录/查询会话 | 可 | 可 | 可 |
| 退出 | 不可 | 可 | 可 |
| 工作台 | 不可 | 可 | 可 |
| 文档列表/检索 | 不可 | 可 | 可 |
| 文档详情 | 不可 | 可见文档 | 全部文档 |
| 新建文档 | 不可 | 可 | 可 |
| 编辑/删除文档 | 不可 | 仅本人 | 全部 |
| 收藏/取消收藏 | 不可 | 可（通过密级判定） | 可（通过密级判定） |
| 分类列表 | 不可 | 可 | 可 |
| 新增分类 | 不可 | 不可 | 可 |
| 问答 | 不可 | 可 | 可 |
| 问答历史 | 不可 | 仅本人 | 全部 |
| 浏览图谱 | 不可 | 可（裁剪） | 可（裁剪） |
| 维护图谱 | 不可 | 不可 | 可 |
| 用户列表 | 不可 | 不可 | 可 |
| 审计日志 | 不可 | 不可 | 可 |
| 关于页 | 不可 | 可 | 可 |

### 13.2 文档数据级权限

| 文档密级/状态 | 普通员工 | 管理员 | 说明 |
|---|---|---|---|
| `public` + `published` | 可查看 | 可查看 | 所有登录用户 |
| `internal` + `published` | 可查看 | 可查看 | 所有登录用户 |
| `secret` + `published` | 同部门或作者可查看 | 可查看 | 部门隔离 |
| `draft` | 仅作者 | 可查看 | 列表不返回，详情需作者 |
| `archived` | 仅作者 | 可查看 | 不进入普通检索/问答 |

### 13.3 关键权限实现位置

| 权限点 | 实现 |
|---|---|
| 登录校验 | `app/api.py::api_login_required` |
| 管理员校验 | `app/api.py::api_admin_required` |
| 密级/部门判断 | `app/services/rag.py::can_view_document` |
| 可见已发布文档集合 | `app/services/rag.py::searchable_documents` |
| 文档编辑/删除所有权 | `app/api.py::update_document`、`delete_document` |
| 问答历史归属 | `app/api.py::qa_history_detail` |
| 图谱裁剪 | `app/api.py::_visible_graph_payload` |

---

> 本文 JSON 示例中的 id、计数、时间、用户名等为便于阅读的示意值，实际值以运行中的数据库和当前账号权限为准；字段名、类型、嵌套结构以本文与 `app/api.py` 为准。

## 14. 调用流程与示例

### 14.1 浏览器会话流程

### 14.2 cURL 示例

**登录并保存 Cookie**

**携带 Cookie 查询文档**

**提问**

### 14.3 PowerShell 示例

---

## 15. 接口—需求—测试追踪

| 接口组 | 主要需求 | 主要测试文件 | 重点验证 |
|---|---|---|---|
| `/api/auth/*` | UR-AUTH-01/02/05/06/07；SR-AUTH-001～009 | `tests/test_api.py`、`tests/test_login_security.py` | 登录/退出、限流、失败审计、密码哈希 |
| `/api/dashboard` | SR-OPS-001 | `tests/test_api.py`、`tests/test_security.py` | 统计范围与结构 |
| `/api/documents*` | UR-DOC-01～05；SR-DOC-001～007 | `tests/test_api.py`、`tests/test_security.py` | CRUD、检索、分页、密级、片段重建 |
| `/api/documents/favorites`、收藏切换 | UR-FAV-01；SR-FAV-001～003 | `tests/test_api.py` | 收藏切换与唯一性 |
| `/api/categories` | UR-DOC-06；SR-DOC-008 | `tests/test_api.py`、`tests/test_security.py` | 管理员新增、重名、列表 |
| `/api/qa*` | UR-QA-01～04；SR-QA-001～009 | `tests/test_api.py`、`tests/test_rag.py` | 来源、权限、Top-K、模式、历史 |
| `/api/graph*` | UR-KG-01/02；SR-KG-001～005 | `tests/test_api.py`、`tests/test_security.py` | 裁剪、维护权限、节点/边 |
| `/api/admin/*` | UR-AUD-01；SR-AUD-001/002 | `tests/test_api.py`、`tests/test_login_security.py` | 管理员权限、分页、审计 |
| `/api/about`、`/api/health` | SR-OPS-002/003 | `tests/test_system.py`、`tests/test_api.py` | 统计口径、健康响应 |

---

## 16. 实现边界与维护约定

### 16.1 当前边界

1. **认证**：仅会话 Cookie，不提供 JWT/OAuth、API Key 或开放平台鉴权。
2. **跨域**：未配置 CORS；Vue 开发环境依赖 Vite 代理，生产环境依赖同源部署。
3. **CSRF**：未实现独立 CSRF Token；当前依赖 `SameSite=Lax` 与同源调用，跨域/高安全部署需补充。
4. **限流**：登录限流为单进程内存滑动窗口，多进程部署需 Redis 等共享存储。
5. **文档体**：文档写接口接收 JSON 正文，不提供 multipart 文件上传端点。
6. **删除**：分类、用户、图谱节点/边没有删除 API；文档删除会联动清理图谱。
7. **分页**：仅文档列表和审计列表分页；收藏、分类、用户、问答历史、图谱管理列表使用固定上限或全量返回。\n8. **收藏状态**：收藏切换和收藏列表按 `can_view_document()` 密级判定过滤，当前未额外检查 `status`；若产品要求收藏列表只含已发布文档，应补充状态条件与测试。

### 16.2 变更维护规则

- 修改 `app/api.py` 的字段或状态码时，必须同步更新本文第 5～13 章和前端 `frontend/src/api/client.js` 的调用；
- 修改数据库字段时，必须同步更新 `app/models.py`、`docs/uml/07-ER图.puml` 并重新渲染；
- 修改权限规则时，必须同步更新 `docs/03-系统需求说明书.md` 与安全测试；
- 新增 API 时，应补充端点总览、请求/响应字段、权限、错误码和测试追踪；
- 提交前建议执行：
 - `.\run_tests.ps1`
 - `.\.venv\Scripts\python.exe -m ruff check app tests`
 - 手工验证“登录 → 文档检索 → 问答 → 图谱 → 审计”主路径。

---

*文档结束 · 2026-12-06 · V2.0*
