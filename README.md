# LLM Gateway - 大模型网关

一个轻量级的大模型网关，通过 YAML 配置管理多个提示词模板，支持多厂商接入。

## 功能特性

- 多厂商支持：OpenAI、阿里云 Qwen、火山引擎 Doubao
- 模板化配置：通过 YAML 文件管理请求参数和提示词
- 异步处理：使用 async/await 确保高并发性能
- 参数透传：支持厂商特定参数（如思维链开关）
- 请求日志：异步记录请求使用情况

## 项目结构

```
llm-gateway/
├── main.py                    # FastAPI 入口文件
├── config.yaml                # 模板配置文件
├── schemas.py                 # Pydantic 模型
├── requirements.txt           # 依赖包列表
├── .env.example               # 环境变量示例
├── .gitignore                 # Git 忽略文件
└── core/
    ├── __init__.py
    ├── config_loader.py       # YAML 配置加载器
    ├── llm_client.py          # OpenAI 异步客户端
    └── logger.py              # 异步日志记录模块
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填写你的 API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```
OPENAI_API_KEY=your_openai_api_key_here
ALIYUN_API_KEY=your_aliyun_api_key_here
VOLCENGINE_API_KEY=your_volcengine_api_key_here
```

### 3. 启动服务

```bash
python main.py
```

或使用 uvicorn：

```bash
uvicorn main:app --reload
```

服务将在 `http://localhost:8000` 启动。

### 4. 访问 API 文档

打开浏览器访问：`http://localhost:8000/docs`

## API 使用

### POST /api/v1/chat/completions

使用指定模板调用大模型。

**请求体：**
```json
{
  "template_name": "intel_analysis_qwen",
  "user_content": "分析当前市场趋势"
}
```

**响应：**
```json
{
  "content": "模型生成的文本内容...",
  "usage": {
    "prompt_tokens": 100,
    "completion_tokens": 200,
    "total_tokens": 300
  },
  "model": "qwen3.6-plus"
}
```

### GET /health

健康检查接口。

## 配置说明

### config.yaml

配置文件分为 `providers` 和 `templates` 两部分。

**Providers：**
```yaml
providers:
  aliyun:
    base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"
    api_key_env: "ALIYUN_API_KEY"
  volcengine:
    base_url: "https://ark.cn-beijing.volces.com/api/v3"
    api_key_env: "VOLCENGINE_API_KEY"
  openai:
    base_url: "https://api.openai.com/v1"
    api_key_env: "OPENAI_API_KEY"
```

**Templates：**
```yaml
templates:
  intel_analysis_qwen:
    provider: "aliyun"
    model: "qwen3.6-plus"
    temperature: 0.1
    max_tokens: 512
    system_prompt: "你是一个智能助手..."
    extra_kwargs:
      extra_body:
        enable_thinking: false
```

## 许可证

MIT License
