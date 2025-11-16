# LangChain Demo

这是一个基于LangChain和LangGraph构建的智能代理演示项目，展示了如何创建一个集成外部工具的大语言模型代理。

## 功能特点

- 基于LangChain框架构建智能代理
- 集成自定义工具（如天气查询工具）
- 使用LangGraph进行工作流管理
- 支持豆包(Doubao)大语言模型

## 技术栈

- Python 3.11+
- LangChain 1.0.7+
- LangChain-OpenAI 1.0.3+
- LangGraph CLI 0.4.7+

## 安装步骤

### 1. 克隆仓库

```bash
git clone <repository-url>
cd langchain-demo
```

### 2. 设置Python环境

项目使用Python 3.11或更高版本。建议使用虚拟环境：

```bash
# 使用pyenv（项目中已配置.python-version文件）
python -m venv venv
source venv/bin/activate  # Mac/Linux
# 或
venv\Scripts\activate  # Windows
```

### 3. 安装依赖

```bash
# 使用pip
pip install -e .

# 或使用uv（项目中有uv.lock文件）
uv sync
```

### 4. 配置环境变量

创建一个`.env`文件（参考langgraph.json中的配置），添加必要的环境变量：

```
# API配置
OPENAI_API_KEY=your_api_key_here
```

## 使用方法

### 运行LangGraph代理

使用LangGraph CLI启动代理：

```bash
langgraph up agent
```

### 直接使用代理

在Python代码中导入并使用代理：

```python
from agent import agent

# 使用代理处理请求
result = agent.invoke("北京今天的天气如何？")
print(result)
```

## 项目结构

```
langchain-demo/
├── agent.py            # 代理实现
├── langgraph.json      # LangGraph配置
├── pyproject.toml      # 项目配置和依赖
├── uv.lock             # uv依赖锁定文件
├── .python-version     # Python版本配置
├── .gitignore          # Git忽略文件
├── README.md           # 项目说明文档
└── src/
    └── langchain_demo/
        ├── agent.py
        ├── code_sandbox.py
        └── rpc/
            ├── client.py
            ├── server.py
            ├── test_integration.py
            └── example_integration.py
```

## 配置说明

### 模型配置

当前项目使用豆包模型，配置在`agent.py`中：

```python
model = ChatOpenAI(
    base_url='https://ark.cn-beijing.volces.com/api/v3',
    api_key='your_api_key_here',  # 请替换为您的API密钥
    model="doubao-seed-1-6-251015",
    output_version='v1'
)
```

### LangGraph配置

`langgraph.json`文件定义了LangGraph的配置：

- `dependencies`: 项目依赖
- `graphs`: 定义代理入口
- `env`: 环境变量文件

## 自定义工具

项目包含一个简单的天气查询工具示例：

```python
def get_weather(city: str) -> str:
    """Get weather for a given city."""
    return f"It's always sunny in {city}!"
```

您可以按照相同的模式添加更多自定义工具。

## RPC服务器类

项目包含一个可集成的RPC服务器类，允许您在其他组件中轻松使用RPC功能：

### 特性
- 面向对象的设计，易于集成
- 支持动态注册方法
- 完整的日志记录功能
- 支持异步操作
- 优雅的服务器运行机制（使用asyncio事件而非循环+sleep）

### 使用示例

```python
from src.langchain_demo.rpc.server import RPCServer

# 创建服务器实例
server = RPCServer(host="127.0.0.1", port=8081)

# 注册自定义方法
async def multiply(params):
    if isinstance(params, list) and len(params) == 2:
        return params[0] * params[1]
    elif isinstance(params, dict):
        return params.get("x", 1) * params.get("y", 1)

server.register_method("multiply", multiply)

# 方法1: 直接运行服务器（阻塞）
# server.run()

# 方法2: 在 asyncio 环境中启动服务器
# await server.start()

# 方法3: 创建任务来运行服务器（非阻塞）
# server_task = asyncio.create_task(server._run())

# 获取已注册的方法
methods = server.get_methods()
```

### 运行RPC服务器

```bash
# 启动主RPC服务器
python src/langchain_demo/rpc/server.py

# 运行客户端测试
python src/langchain_demo/rpc/client.py

# 运行集成演示
python src/langchain_demo/rpc/client.py integration

# 测试集成服务器
python src/langchain_demo/rpc/test_integration.py

# 运行集成示例
python src/langchain_demo/rpc/example_integration.py
```

## 许可证

MIT License

## 注意事项

- 请确保替换代码中的API密钥
- 本项目仅作为演示用途，实际应用中需要实现真实的工具和功能