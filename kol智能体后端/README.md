# KOL 智能体后端

这是“分镜大师 + 动作指导大师”的 Python HTTP 服务。项目只调用真实模型，当前支持 DeepSeek 和豆包 / 火山方舟。

## 功能

- `POST /api/workflows/storyboard`：短视频文案转分镜 JSON。
- `POST /api/workflows/voice-tags`：口播文案转带语气标签文本。
- `GET /api/models`：查看当前支持的模型供应商和默认配置。

## 启动

```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

并发较高时使用生产启动脚本：

```powershell
.\scripts\start_server.ps1 -Port 8000 -Workers 4 -MaxConcurrentWorkflows 100 -QueueTimeoutSeconds 10
```

并发参数：

- `KOL_MAX_CONCURRENT_WORKFLOWS`：单个 worker 内同时执行的工作流数量，默认 `100`。
- `KOL_QUEUE_TIMEOUT_SECONDS`：排队等待空闲执行槽的最长秒数，默认 `10`，超时返回 HTTP `503`。
- `Workers`：Uvicorn worker 数量，建议按 CPU 核心数和真实模型接口限流调整。

接口文档：

```text
http://127.0.0.1:8000/docs
```

## 请求示例

```powershell
curl -X POST http://127.0.0.1:8000/api/workflows/storyboard `
  -H "Content-Type: application/json" `
  -d "{\"video_script\":\"很多新手拍视频不知道手放哪。今天教你三个万能手势。\",\"model_config\":{\"provider\":\"deepseek\",\"api_key\":\"你的 DeepSeek API Key\",\"model\":\"deepseek-chat\"}}"
```

## 模型切换和 API Key

每个请求都可以传 `model_config`，本次请求的 `api_key` 只用于调用模型，不会保存到项目文件中。

DeepSeek：

```json
{
  "video_script": "很多新手拍视频不知道手放哪。今天教你三个万能手势。",
  "model_config": {
    "provider": "deepseek",
    "api_key": "你的 DeepSeek API Key",
    "model": "deepseek-chat"
  }
}
```

豆包：

```json
{
  "video_script": "很多新手拍视频不知道手放哪。今天教你三个万能手势。",
  "model_config": {
    "provider": "doubao",
    "api_key": "你的火山方舟 API Key",
    "model": "doubao-seed-1-6-250615"
  }
}
```

也可以用环境变量配置默认密钥：

```powershell
$env:DEEPSEEK_API_KEY="你的 DeepSeek API Key"
$env:DOUBAO_API_KEY="你的火山方舟 API Key"
```

调用真实模型必须提供 API Key。真实模型调用示例：

```powershell
$env:KOL_PROVIDER="deepseek"
$env:DEEPSEEK_API_KEY="你的 DeepSeek API Key"
D:\anaconda\envs\langchain-dev\python.exe examples/python_call_real_model.py
```

## Python 调用测试

先启动 Python 服务，再运行示例：

```powershell
D:\anaconda\envs\langchain-dev\python.exe examples/python_http_client_all.py
D:\anaconda\envs\langchain-dev\python.exe examples/python_call_workflow.py
```

`examples/java/WorkflowHttpClientDemo.java` 仅作为后续 Java 后端集成参考，不作为当前测试入口。

## 并发测试

服务启动后运行：

```powershell
D:\anaconda\envs\langchain-dev\python.exe examples/python_concurrency_test.py
```

## 生成 Excel 测试用例

```powershell
D:\anaconda\envs\langchain-dev\python.exe tests/generate_excel_cases.py
```

生成文件：

```text
test-results/workflow_test_cases.xlsx
```

## 后续接真实模型

保留 HTTP 接口不变，可以在 `app/adapters/factory.py` 中继续扩展更多真实模型供应商。
