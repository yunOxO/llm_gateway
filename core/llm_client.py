import os
from typing import Dict, Any, Tuple, Optional
from openai import AsyncOpenAI
import logging

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self):
        self._clients: Dict[str, AsyncOpenAI] = {}

    def _get_or_create_client(self, provider_config: Dict[str, Any]) -> AsyncOpenAI:
        provider_name = provider_config.get("api_key_env", "default")
        
        if provider_name in self._clients:
            return self._clients[provider_name]
        
        api_key_env = provider_config.get("api_key_env", "OPENAI_API_KEY")
        base_url = provider_config.get("base_url", "https://api.openai.com/v1")
        
        api_key = os.getenv(api_key_env)
        if not api_key:
            logger.warning(f"未设置 {api_key_env} 环境变量")
        
        client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url
        )
        
        self._clients[provider_name] = client
        return client

    async def chat_completions(
        self,
        provider_config: Dict[str, Any],
        model: str,
        messages: list,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        extra_kwargs: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, Dict[str, int], str]:
        try:
            client = self._get_or_create_client(provider_config)
            
            kwargs = extra_kwargs or {}
            
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            content = response.choices[0].message.content or ""
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            request_id = response.id
            
            return content, usage, request_id
            
        except Exception as e:
            logger.error(f"调用 LLM API 失败: {str(e)}")
            raise
