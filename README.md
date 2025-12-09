# 📘 MockProxy：全栈式流式 Mock 与混合代理平台
> **MockProxy** 是一个专为现代 Web 开发（特别是 AI/LLM 应用）设计的接口调试平台。它不仅支持传统的 JSON Mock，更原生支持 **SSE (Server-Sent Events) 流式响应**，并具备“拦截/透传”自动切换的混合代理能力。

---

## 🌟 核心亮点

1.  **🌊 支持 SSE 流式 Mock**
    *   专为 ChatGPT、Claude 等 AI 应用场景设计。
    *   支持模拟“打字机”效果，可配置输出速度和延迟，还原真实的流式传输体验。
2.  **🔀 混合代理模式 (Hybrid Proxy)**
    *   **拦截**：配置了 Mock 数据的接口，直接返回假数据。
    *   **透传**：未配置或关闭 Mock 的接口，自动作为网关转发给真实后端（支持 Header/Body 无损透传）。
3.  **📦 企业级数据管理**
    *   支持项目的 **复制 (Clone)**、**导出 (JSON)** 和 **导入**。
    *   自动处理 URL 前缀冲突，轻松实现本地环境到测试环境的数据同步。
4.  **⚡ 全异步高性能架构**
    *   后端基于 **FastAPI + AsyncSQLAlchemy**，前端基于 **Vue3 + Vite**。
    *   内置资源回收机制，在 Windows/Linux 上均能稳定运行。

---

## 🛠️ 技术栈概览

*   **后端**: Python 3.10+, FastAPI, SQLAlchemy (Async), MySQL/MariaDB, Uvicorn
*   **前端**: Vue 3, Vite, Pinia, Vue Router, Axios
*   **协议**: HTTP/1.1, Server-Sent Events (SSE)

---

## 🚀 快速开始 (安装指南)

### 1. 环境准备
*   **Python**: 3.10 或更高版本
*   **Node.js**: 16.0 或更高版本
*   **MySQL**: 5.7 或 8.0 (需创建一个名为 `mock_db` 的空数据库)

### 2. 后端启动 (Server)

```bash
# 1. 克隆代码并进入目录
cd mock_server

# 2. 创建并激活虚拟环境 (推荐)
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置数据库
# 修改 app/core/database.py 中的 SQLALCHEMY_DATABASE_URL
# 格式: mysql+aiomysql://用户名:密码@地址:端口/mock_db

# 5. 初始化数据库表 (首次运行需执行)
# 可以编写一个简单的脚本调用 init_db()，或者直接启动服务(代码中包含自动建表逻辑)

# 6. 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
*启动成功后，Swagger 文档地址：`http://localhost:8000/docs`*

### 3. 前端启动 (Client)

```bash
# 1. 进入前端目录
cd mock-client

# 2. 安装依赖
npm install

# 3. 启动开发服务器
npm run dev
```
*启动成功后，访问地址：`http://localhost:5173`*

---

## 📖 用户使用指南

### 第一步：注册与登录
系统采用 JWT 认证。首次使用请在登录页点击“注册”，输入用户名密码即可。登录后 Token 有效期默认 7 天。

### 第二步：创建项目 (Project)
点击“新建项目”，填写以下信息：
*   **项目名称**: 如 "商城系统"
*   **URL 前缀**: 如 `mall` (这将决定 Mock 地址的根路径)
*   **代理目标 (Proxy Target)**: 如 `http://192.168.1.100:8080`
    *   *作用*：当接口没命中 Mock 数据时，系统会自动把请求转发到这个地址。

### 第三步：定义接口 (Interface)
进入项目，点击“新建接口”：
*   **路径**: 如 `/user/login`
*   **方法**: POST/GET 等
*   **Mock 开关**: 开启后优先返回假数据；关闭后直接透传给代理目标。

### 第四步：配置 Mock 数据 (Mock Data)
点击接口右侧的“详情”或“添加数据”：

#### 场景 A：普通 JSON 返回
1.  **响应体**: 输入标准的 JSON 对象，如 `{"code": 200, "msg": "success"}`。
2.  **流式响应**: 关闭。
3.  **状态码**: 200。

#### 场景 B：模拟 AI 流式输出 (SSE) 🔥
1.  **响应体**: 输入一个 **数组 (List)**。数组的每一项就是一个数据包。
    ```json
    [
      {"content": "你好，"},
      {"content": "我是"},
      {"content": "Mock"},
      {"content": "助手。"}
    ]
    ```
2.  **流式响应**: **开启**。
3.  **延迟时间**: 设置为 `0.2` (秒)，表示每隔 0.2 秒吐出一个包。

---

## 🔗 如何调用 Mock 接口？

在你的前端代码或 Postman 中，将请求地址修改为 **Mock 网关地址**。

**网关地址格式**：
`http://localhost:8000/mock/{用户名}/{项目前缀}/{接口路径}`

**示例**：
假设你的用户名是 `admin`，项目前缀是 `mall`，接口是 `/user/info`。

*   **原始请求**: `GET http://api.real-server.com/user/info`
*   **Mock 请求**: `GET http://localhost:8000/mock/admin/mall/user/info`

> **提示**：如果是 Vue/React 项目，建议在 `vite.config.js` 或 `.env` 中通过环境变量切换 Base URL，一键切换真实环境和 Mock 环境。

---

## 🔄 进阶功能：数据迁移

### 1. 项目复制 (Clone)
*   **场景**：需要基于“商城V1”快速开发“商城V2”。
*   **操作**：在项目列表中点击“复制”。系统会自动创建一个副本，并自动处理 URL 前缀冲突（例如自动重命名为 `mall_copy_12345`）。

### 2. 项目导出 (Export)
*   **场景**：要把我的配置发给同事。
*   **操作**：点击“导出”，浏览器会自动下载一个 `.json` 文件，包含该项目下的所有接口和 Mock 数据。

### 3. 项目导入 (Import)
*   **场景**：接收同事发来的配置。
*   **操作**：点击“导入”，选择 JSON 文件。系统会自动检测前缀冲突并修复，确保导入 100% 成功。

---

## ❓ 常见问题 (FAQ)

**Q1: 为什么启动流式 Mock 时，前端接收不到数据？**
*   检查 Mock 数据配置中的“响应体”是否为 **数组 (Array)** 格式。
*   确认前端使用的是 `fetch` + `TextDecoder` 读取流，而不是普通的 `axios`（axios 默认会等待请求结束才返回）。

**Q2: 代理模式下，请求报错 400 或 502？**
*   检查“代理目标”地址是否正确（不要带末尾的 `/`）。
*   后端会自动清洗 `Host` 等 Header，通常无需手动干预。如果目标服务器有特殊的 Header 校验，请检查日志。

**Q3: Windows 下停止服务时报错 `Event loop is closed`？**
*   这是 Windows 系统的特性，不影响数据。我们在代码中已经加入了 `gc.collect()` 和延迟关闭逻辑来最小化此问题。

---

## 📝 开发者贡献

如果你想参与开发：
1.  **API 逻辑** 位于 `app/api/` 目录。
2.  **数据模型** 位于 `app/models/all_models.py`。
3.  **核心网关** 逻辑位于 `app/api/gateway.py`。

欢迎提交 PR 或 Issue！🚀
