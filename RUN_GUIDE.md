# 项目运行指南

本项目包含前后端两个部分，需要分别启动。

## 1. 准备工作

确保已安装：
- Python 3.8+
- Node.js 16+
- DeepSeek API Key

## 2. 后端启动 (Backend)

1. 进入 `backend` 目录：
   ```bash
   cd backend
   ```

2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```

3. 配置环境变量：
   打开 `.env` 文件，填入你的 DeepSeek API Key：
   ```env
   DEEPSEEK_API_KEY=sk-你的密钥
   ```

4. 启动服务器：
   ```bash
   python main.py
   ```
   后端服务将在 `http://localhost:8000` 启动。

## 3. 前端启动 (Frontend)

1. 进入 `frontend` 目录（新建终端）：
   ```bash
   cd frontend
   ```

2. 安装依赖：
   ```bash
   npm install
   ```

3. 启动开发服务器：
   ```bash
   npm run dev
   ```
   前端页面将在 `http://localhost:5173` 启动。

## 4. 使用说明

1. 打开浏览器访问 `http://localhost:5173`。
2. 点击左上角的数据库图标（移动端）或直接在左侧侧边栏（桌面端）。
3. 点击上传区域，选择 PDF/TXT/Word 文档上传。
4. 上传成功后，在聊天框输入问题，系统将基于文档内容回答。
5. 如果知识库为空，系统将使用 DeepSeek 的通用知识回答。
