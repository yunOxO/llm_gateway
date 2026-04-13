from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class ChatCompletionsRequest(BaseModel):
    template_name: str = Field(..., description="模板名称，必须在 config.yaml 中定义")
    user_content: str = Field(..., description="用户输入的内容")


class UsageStats(BaseModel):
    prompt_tokens: int = Field(..., description="输入的 Token 数量")
    completion_tokens: int = Field(..., description="输出的 Token 数量")
    total_tokens: int = Field(..., description="总 Token 数量")


class ChatCompletionsResponse(BaseModel):
    content: str = Field(..., description="模型生成的文本")
    usage: UsageStats = Field(..., description="Token 消耗统计")
    model: str = Field(..., description="使用的模型")


class TemplateCreate(BaseModel):
    template_name: str = Field(..., description="模板名称")
    alias: Optional[str] = Field(None, description="模板别名")
    tags: Optional[list[str]] = Field(None, description="模板标签列表")
    provider: str = Field(..., description="Provider 名称")
    model: str = Field(..., description="模型名称")
    temperature: float = Field(0.7, description="温度参数")
    max_tokens: int = Field(2048, description="最大 Token 数")
    system_prompt: str = Field(..., description="系统提示词")
    extra_kwargs: Optional[Dict[str, Any]] = None


class TemplateUpdate(BaseModel):
    alias: Optional[str] = None
    tags: Optional[list[str]] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    system_prompt: Optional[str] = None
    extra_kwargs: Optional[Dict[str, Any]] = None


class TemplateStats(BaseModel):
    template_name: str
    total_calls: int
    success_calls: int
    failed_calls: int
    failure_rate: float
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    avg_duration_sec: float
    total_cost: float
