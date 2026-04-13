import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import logging
from collections import defaultdict


logger = logging.getLogger(__name__)


class GatewayLogger:
    def __init__(self, log_file: str = "gateway_logs.jsonl"):
        self.log_file = Path(log_file)
        
    def calculate_cost(
        self,
        prompt_tokens: int,
        completion_tokens: int,
        pricing: Optional[Dict[str, float]] = None
    ) -> float:
        if not pricing:
            return 0.0
        
        input_price = pricing.get("input", 0.0)
        output_price = pricing.get("output", 0.0)
        
        input_cost = (prompt_tokens / 1000) * input_price
        output_cost = (completion_tokens / 1000) * output_price
        
        return input_cost + output_cost

    def log_request(
        self,
        template_name: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        duration_ms: float,
        model: str,
        success: bool = True,
        error_message: str = None,
        request_id: str = None,
        cost: float = 0.0,
        timestamp: float = None
    ):
        if timestamp is None:
            timestamp = time.time()
        
        log_entry = {
            "timestamp": timestamp,
            "template_name": template_name,
            "model": model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "duration_ms": duration_ms,
            "success": success,
            "error_message": error_message,
            "request_id": request_id,
            "cost": cost
        }
        
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        except Exception as e:
            logger.error(f"写入日志失败: {str(e)}")
    
    def get_all_logs(self) -> List[Dict[str, Any]]:
        logs = []
        if not self.log_file.exists():
            return logs
        
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        logs.append(json.loads(line))
        except Exception as e:
            logger.error(f"读取日志失败: {str(e)}")
        
        return logs
    
    def get_template_stats(self) -> List[Dict[str, Any]]:
        logs = self.get_all_logs()
        template_stats = defaultdict(lambda: {
            "total_calls": 0,
            "success_calls": 0,
            "failed_calls": 0,
            "total_prompt_tokens": 0,
            "total_completion_tokens": 0,
            "total_tokens": 0,
            "total_duration_ms": 0,
            "total_cost": 0.0
        })
        
        for log in logs:
            template_name = log.get("template_name", "unknown")
            stats = template_stats[template_name]
            stats["total_calls"] += 1
            
            if log.get("success", True):
                stats["success_calls"] += 1
            else:
                stats["failed_calls"] += 1
            
            stats["total_prompt_tokens"] += log.get("prompt_tokens", 0)
            stats["total_completion_tokens"] += log.get("completion_tokens", 0)
            stats["total_tokens"] += log.get("total_tokens", 0)
            stats["total_duration_ms"] += log.get("duration_ms", 0)
            stats["total_cost"] += log.get("cost", 0.0)
        
        result = []
        for template_name, stats in template_stats.items():
            avg_duration_ms = stats["total_duration_ms"] / stats["total_calls"] if stats["total_calls"] > 0 else 0
            avg_duration_sec = avg_duration_ms / 1000
            failure_rate = (stats["failed_calls"] / stats["total_calls"] * 100) if stats["total_calls"] > 0 else 0
            result.append({
                "template_name": template_name,
                "total_calls": stats["total_calls"],
                "success_calls": stats["success_calls"],
                "failed_calls": stats["failed_calls"],
                "failure_rate": round(failure_rate, 2),
                "total_prompt_tokens": stats["total_prompt_tokens"],
                "total_completion_tokens": stats["total_completion_tokens"],
                "total_tokens": stats["total_tokens"],
                "avg_duration_sec": round(avg_duration_sec, 2),
                "total_cost": round(stats["total_cost"], 6)
            })
        
        return result
    
    def get_overall_stats(self) -> Dict[str, Any]:
        logs = self.get_all_logs()
        total_calls = len(logs)
        success_calls = sum(1 for log in logs if log.get("success", True))
        failed_calls = total_calls - success_calls
        total_tokens = sum(log.get("total_tokens", 0) for log in logs)
        total_cost = sum(log.get("cost", 0.0) for log in logs)
        timeout_calls = sum(1 for log in logs if "timeout" in (log.get("error_message") or "").lower())
        
        failure_rate = (failed_calls / total_calls * 100) if total_calls > 0 else 0
        
        recent_errors = []
        for log in reversed(logs):
            if not log.get("success", True):
                recent_errors.append({
                    "template_name": log.get("template_name"),
                    "error_message": log.get("error_message"),
                    "request_id": log.get("request_id"),
                    "timestamp": log.get("timestamp")
                })
                if len(recent_errors) >= 10:
                    break
        
        return {
            "total_calls": total_calls,
            "success_calls": success_calls,
            "failed_calls": failed_calls,
            "timeout_calls": timeout_calls,
            "failure_rate": round(failure_rate, 2),
            "total_tokens": total_tokens,
            "total_cost": round(total_cost, 6),
            "recent_errors": recent_errors
        }
