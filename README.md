# AI Assistant Portfolio

一个基于 FastAPI 的个人作品集与 AI 助手应用，包含公开作品集页面、后台内容管理、项目详情页、联系线索收集和流式 AI 问答接口。

## 功能

- 作品集首页、项目详情页和静态资源服务
- 管理员登录与后台内容管理
- 项目、技术栈、知识库、时间线、业务洞察等内容配置
- 图片/视频上传接口
- 联系表单与线索管理
- OpenAI 兼容接口的流式 AI 问答
- SQLite 本地数据库，启动时自动建表

## 技术栈

- Python 3.10+
- FastAPI
- Uvicorn
- SQLAlchemy / SQLModel
- SQLite
- OpenAI Python SDK
- SlowAPI
- 原生 HTML、CSS、JavaScript

## 目录结构

```text
.
├── portfolio_app/
│   ├── api/                 # API 模块
│   ├── core/                # 配置、鉴权、限流、数据库辅助
│   ├── models/              # 数据模型
│   ├── services/            # AI 问答服务
│   ├── static/              # 前端页面与静态资源
│   ├── uploads/             # 运行时上传文件，不提交真实内容
│   ├── database.py          # 主数据库定义
│   ├── main.py              # FastAPI 入口
│   └── requirements.txt
├── .env.example             # 环境变量示例
├── .gitignore
└── README.md
```

## 本地运行

1. 创建虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. 安装依赖：

```powershell
pip install -r portfolio_app\requirements.txt
```

3. 创建本地配置：

```powershell
Copy-Item .env.example .env
```

然后编辑 `.env`，至少修改 `JWT_SECRET`、`ADMIN_PASSWORD` 和 `ADMIN_TOKEN`。如需启用 AI 问答，填写 `LLM_API_KEY`。

4. 启动服务：

```powershell
uvicorn portfolio_app.main:app --host 127.0.0.1 --port 8000 --reload
```

访问：

- 前台：`http://127.0.0.1:8000/`
- 后台：`http://127.0.0.1:8000/admin`
- 健康检查：`http://127.0.0.1:8000/health`

## 环境变量

| 变量 | 说明 | 默认值 |
| --- | --- | --- |
| `APP_NAME` | 应用名称 | `AIGC Engineer Portfolio` |
| `JWT_SECRET` | JWT 签名密钥 | `change-me-in-env` |
| `ADMIN_USERNAME` | 后台用户名 | `admin` |
| `ADMIN_PASSWORD` | 后台密码 | `admin123` |
| `ADMIN_TOKEN` | 管理接口令牌 | `ah-hua-super-secret-token` |
| `LLM_API_KEY` | OpenAI 兼容 API Key | 空 |
| `LLM_BASE_URL` | OpenAI 兼容接口地址 | `https://api.openai.com/v1` |
| `LLM_MODEL` | AI 模型名称 | `gpt-4o-mini` |
| `DATABASE_URL` | 数据库连接串，留空使用 SQLite | 空 |
| `CORS_ORIGINS` | CORS 来源，多个用逗号分隔 | `*` |
| `LOG_LEVEL` | 日志级别 | `info` |

## 数据与上传文件

应用默认使用 `portfolio_app/portfolio.db` 作为本地 SQLite 数据库，首次启动会自动创建。上传文件保存在 `portfolio_app/uploads/`。

这些运行时文件已被 `.gitignore` 排除，不会提交到 GitHub。生产环境请使用稳定存储或对象存储，并设置强密码和独立密钥。

## 部署提示

- 不要提交真实 `.env`、数据库文件或上传文件。
- 生产环境务必修改默认管理员密码、`JWT_SECRET` 和 `ADMIN_TOKEN`。
- 如使用反向代理，请按实际域名配置 `CORS_ORIGINS`。
- 如果使用外部数据库，请通过 `DATABASE_URL` 指定连接串。
