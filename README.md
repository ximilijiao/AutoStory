# 💖SAGFlow

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)

**SAGFlow**

## 📑 目录

- [💖 环境要求](#环境要求)
- [📚 安装](#安装)
- [📜 控制台启动](#控制台启动)
- [🚀 启动LangGraph服务器](#启动LangGraph服务器)
- [⭐ 角色](#角色)


## 环境要求

确保您的系统满足以下最低要求：

- **[Python](https://www.python.org/downloads/):** 版本 `3.12+`，使用 Python 3.12
- **[uv](https://docs.astral.sh/uv/getting-started/installation/):** `uv`会自动在根目录创建虚拟环境并为您安装所有必需的包—无需手动安装 Python 环境。

## 安装

```bash
# 克隆仓库
git clone http://gitlab.hpc.sugon.com/ai/sag-flow.git
cd sag-flow

# 安装依赖，uv将负责Python解释器和虚拟环境的创建，并安装所需的包
uv sync -p 3.12

# 激活虚拟环境
## windows
.venv/Scripts/activate
## unix
source .venv/bin/activate

# 使用您的API密钥配置.env
# Tavily: https://app.tavily.com/home
# Brave_SEARCH: https://brave.com/search/api/
# 火山引擎TTS: 如果您有TTS凭证，请添加
cp .env.example .envgrg

# 为您的LLM模型和API密钥配置conf.yaml
# 请参阅'docs/configuration_guide.md'获取更多详情
cp conf.yaml.example conf.yaml
```

## 控制台启动

运行项目的最快方法是使用控制台。

```bash
# 在类bash的shell中运行项目
uv run main.py
```

## 启动LangGraph服务器
```
langgraph dev
```
启动 LangGraph 服务器后，您将在终端中看到几个 URL：
- API: http://127.0.0.1:2024
- Studio UI: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
- API 文档: http://127.0.0.1:2024/docs


## 启动 server/api
```
python server.py
```

## 角色
1. **Coordinator**：分类器
    - 领域分类

2. **Validator**：校验器
    - 校验参数

3. **Planner**：规划器，负责任务分解和规划的战略组件
    - 结合rag, 外部工具(比如检索)生成思维链
    - 能够合理把任务拆解到executor层
    - 能够和用户反馈形成互动, 影响任务的生成

4. **Distributor**：分发器
    - 能够合理把任务拆解到executor层
    - 汇总executor任务执行结果
    - 能够控制状态流转
    - 能够和用户反馈形成互动, 影响任务的生成

5. **Executor/Agent**：任务执行器
    - 负责执行distributor拆解的任务
    - 根据任务需要，选择合适的工具，执行并处理结果
    - 通过自纠错机制，不断修正结果，直到达成任务目标

6. **Reporter**：报告生成器
    - 生成最终报告

7. **Human**：人机交互
    - 人机 交互