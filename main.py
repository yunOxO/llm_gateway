import time
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from schemas import (
    ChatCompletionsRequest,
    ChatCompletionsResponse,
    UsageStats,
    TemplateCreate,
    TemplateUpdate,
    TemplateStats
)
from core.config_loader import ConfigLoader
from core.llm_client import LLMClient
from core.logger import GatewayLogger

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = FastAPI(title="LLM Gateway", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

config_loader = ConfigLoader()
llm_client = LLMClient()
gateway_logger = GatewayLogger()

static_dir = Path("static")
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


def log_request_background(
    template_name: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    duration_ms: float,
    model: str,
    success: bool = True,
    error_message: str = None,
    request_id: str = None,
    cost: float = 0.0
):
    gateway_logger.log_request(
        template_name=template_name,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        duration_ms=duration_ms,
        model=model,
        success=success,
        error_message=error_message,
        request_id=request_id,
        cost=cost
    )


@app.get("/")
async def root():
    return FileResponse("static/index.html")


@app.post("/api/v1/chat/completions", response_model=ChatCompletionsResponse)
async def chat_completions(
    request: ChatCompletionsRequest,
    background_tasks: BackgroundTasks
):
    start_time = time.time()
    
    template = config_loader.get_template(request.template_name)
    if not template:
        raise HTTPException(
            status_code=404,
            detail=f"模板 '{request.template_name}' 未找到"
        )
    
    provider_name = template.get("provider")
    if not provider_name:
        raise HTTPException(
            status_code=400,
            detail=f"模板 '{request.template_name}' 未配置 provider"
        )
    
    provider_config = config_loader.get_provider(provider_name)
    if not provider_config:
        raise HTTPException(
            status_code=404,
            detail=f"Provider '{provider_name}' 未找到"
        )
    
    model = template.get("model")
    temperature = template.get("temperature", 0.7)
    max_tokens = template.get("max_tokens", 2048)
    system_prompt = template.get("system_prompt", "")
    extra_kwargs = template.get("extra_kwargs", {})
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": request.user_content}
    ]
    
    success = False
    error_message = None
    request_id = None
    content = ""
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    
    try:
        content, usage, request_id = await llm_client.chat_completions(
            provider_config=provider_config,
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            extra_kwargs=extra_kwargs
        )
        success = True
    except Exception as e:
        error_message = str(e)
        raise HTTPException(
            status_code=500,
            detail=f"调用模型失败: {str(e)}"
        )
    finally:
        duration_ms = (time.time() - start_time) * 1000
        
        pricing = config_loader.get_model_pricing(model)
        cost = gateway_logger.calculate_cost(
            usage["prompt_tokens"],
            usage["completion_tokens"],
            pricing
        )
        
        background_tasks.add_task(
            log_request_background,
            template_name=request.template_name,
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
            total_tokens=usage["total_tokens"],
            duration_ms=duration_ms,
            model=model,
            success=success,
            error_message=error_message,
            request_id=request_id,
            cost=cost
        )
    
    return ChatCompletionsResponse(
        content=content,
        usage=UsageStats(**usage),
        model=model
    )


@app.get("/api/v1/providers")
async def get_providers():
    return {"providers": config_loader.get_all_providers()}


@app.get("/api/v1/templates")
async def get_templates():
    return {"templates": config_loader.get_all_templates()}


@app.get("/api/v1/templates/{template_name}")
async def get_template(template_name: str):
    template = config_loader.get_template(template_name)
    if not template:
        raise HTTPException(status_code=404, detail=f"模板 '{template_name}' 未找到")
    return {"template_name": template_name, "template": template}


@app.post("/api/v1/templates")
async def create_template(request: TemplateCreate):
    template_data = {
        "provider": request.provider,
        "model": request.model,
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
        "system_prompt": request.system_prompt
    }
    if request.alias:
        template_data["alias"] = request.alias
    if request.tags:
        template_data["tags"] = request.tags
    if request.extra_kwargs:
        template_data["extra_kwargs"] = request.extra_kwargs
    
    success = config_loader.create_template(request.template_name, template_data)
    if not success:
        raise HTTPException(status_code=400, detail=f"模板 '{request.template_name}' 已存在")
    return {"message": "模板创建成功", "template_name": request.template_name}


@app.put("/api/v1/templates/{template_name}")
async def update_template(template_name: str, request: TemplateUpdate):
    template_data = request.model_dump(exclude_none=True)
    success = config_loader.update_template(template_name, template_data)
    if not success:
        raise HTTPException(status_code=404, detail=f"模板 '{template_name}' 未找到")
    return {"message": "模板更新成功", "template_name": template_name}


@app.delete("/api/v1/templates/{template_name}")
async def delete_template(template_name: str):
    success = config_loader.delete_template(template_name)
    if not success:
        raise HTTPException(status_code=404, detail=f"模板 '{template_name}' 未找到")
    return {"message": "模板删除成功", "template_name": template_name}


@app.get("/api/v1/stats", response_model=list[TemplateStats])
async def get_stats():
    return gateway_logger.get_template_stats()


@app.get("/api/v1/stats/overall")
async def get_overall_stats():
    return gateway_logger.get_overall_stats()


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
