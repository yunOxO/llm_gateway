import yaml
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ConfigLoader:
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self._config: Optional[Dict[str, Any]] = None

    def load_config(self) -> Dict[str, Any]:
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
        
        logger.info(f"成功加载配置文件")
        return self._config

    def save_config(self):
        if self._config is None:
            raise ValueError("配置未加载")
        
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
        
        logger.info(f"成功保存配置文件")

    def get_all_providers(self) -> Dict[str, Any]:
        if self._config is None:
            self.load_config()
        return self._config.get("providers", {})

    def get_all_templates(self) -> Dict[str, Any]:
        if self._config is None:
            self.load_config()
        return self._config.get("templates", {})

    def get_template(self, template_name: str) -> Optional[Dict[str, Any]]:
        if self._config is None:
            self.load_config()
        
        templates = self._config.get("templates", {})
        return templates.get(template_name)

    def create_template(self, template_name: str, template_data: Dict[str, Any]) -> bool:
        if self._config is None:
            self.load_config()
        
        if "templates" not in self._config:
            self._config["templates"] = {}
        
        if template_name in self._config["templates"]:
            return False
        
        self._config["templates"][template_name] = template_data
        self.save_config()
        return True

    def update_template(self, template_name: str, template_data: Dict[str, Any]) -> bool:
        if self._config is None:
            self.load_config()
        
        templates = self._config.get("templates", {})
        if template_name not in templates:
            return False
        
        for key, value in template_data.items():
            if value is not None:
                templates[template_name][key] = value
        
        self.save_config()
        return True

    def delete_template(self, template_name: str) -> bool:
        if self._config is None:
            self.load_config()
        
        templates = self._config.get("templates", {})
        if template_name not in templates:
            return False
        
        del templates[template_name]
        self.save_config()
        return True

    def get_provider(self, provider_name: str) -> Optional[Dict[str, Any]]:
        if self._config is None:
            self.load_config()
        
        providers = self._config.get("providers", {})
        return providers.get(provider_name)

    def get_pricing(self) -> Dict[str, Any]:
        if self._config is None:
            self.load_config()
        return self._config.get("pricing", {})

    def get_model_pricing(self, model_name: str) -> Optional[Dict[str, float]]:
        pricing = self.get_pricing()
        return pricing.get(model_name)

    def reload_config(self):
        self._config = None
        self.load_config()
