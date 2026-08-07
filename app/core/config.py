"""配置管理：加载 / 保存 config.json，首次启动自动预置各家模型配置。"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional

from app.core.paths import app_root
from app.core.providers import PROVIDERS, ProviderPreset

CONFIG_PATH = app_root() / "config.json"

DEFAULT_UI = {
    "show_vision_text": False,
    "show_thinking": False,
    "always_on_top": False,
    "theme": "light",
    "language": "zh",
}
DEFAULT_HOTKEYS = {"capture_and_answer": "", "edit_region": ""}


@dataclass
class ModelConfig:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str = ""
    preset: str = "custom"
    provider_type: str = "openai"
    base_url: str = ""
    vision_model: str = ""
    thinking_model: str = ""
    api_key: str = ""
    temperature: Optional[float] = None

    @classmethod
    def from_preset(cls, preset: ProviderPreset) -> "ModelConfig":
        return cls(
            name=preset.label,
            preset=preset.id,
            provider_type=preset.provider_type,
            base_url=preset.base_url,
            vision_model=preset.default_vision_model,
            thinking_model=preset.default_thinking_model,
        )

    @classmethod
    def from_dict(cls, data: dict) -> "ModelConfig":
        return cls(
            id=data.get("id") or uuid.uuid4().hex[:12],
            name=data.get("name", ""),
            preset=data.get("preset", "custom"),
            provider_type=data.get("provider_type", "openai"),
            base_url=data.get("base_url", ""),
            vision_model=data.get("vision_model", ""),
            thinking_model=data.get("thinking_model", ""),
            api_key=data.get("api_key", ""),
            temperature=data.get("temperature"),
        )

    def to_dict(self) -> dict:
        return asdict(self)


class ConfigManager:
    def __init__(self, data: dict):
        self.configs = [ModelConfig.from_dict(c) for c in data.get("configs", [])]
        self.current_config_id = data.get("current_config_id") or (
            self.configs[0].id if self.configs else ""
        )
        self.current_vision_config_id = data.get("current_vision_config_id") or (
            self.configs[0].id if self.configs else ""
        )
        self.current_thinking_config_id = data.get("current_thinking_config_id") or (
            self.configs[0].id if self.configs else ""
        )
        self.region = data.get("region") or {}
        self.ui = {**DEFAULT_UI, **data.get("ui", {})}
        self.hotkeys = {**DEFAULT_HOTKEYS, **data.get("hotkeys", {})}

    @classmethod
    def load(cls) -> "ConfigManager":
        existed = CONFIG_PATH.exists()
        data = {}
        if existed:
            try:
                data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                data = {}
        manager = cls(data)
        if not manager.configs:
            manager.seed_presets()
        if not existed:
            manager.save()
        return manager

    def seed_presets(self) -> None:
        self.configs = [ModelConfig.from_preset(p) for p in PROVIDERS]
        self.current_config_id = self.configs[0].id if self.configs else ""
        self.current_vision_config_id = self.current_config_id
        self.current_thinking_config_id = self.current_config_id

    def save(self) -> None:
        payload = {
            "version": 1,
            "current_config_id": self.current_config_id,
            "current_vision_config_id": self.current_vision_config_id,
            "current_thinking_config_id": self.current_thinking_config_id,
            "region": self.region,
            "ui": self.ui,
            "hotkeys": self.hotkeys,
            "configs": [c.to_dict() for c in self.configs],
        }
        CONFIG_PATH.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # ---- 配置操作 ----
    def get_config(self, config_id: str) -> Optional[ModelConfig]:
        return next((c for c in self.configs if c.id == config_id), None)

    def get_current(self) -> Optional[ModelConfig]:
        return self.get_config(self.current_config_id)

    def get_vision_config(self) -> Optional[ModelConfig]:
        return self.get_config(self.current_vision_config_id)

    def get_thinking_config(self) -> Optional[ModelConfig]:
        return self.get_config(self.current_thinking_config_id)

    def set_current(self, config_id: str) -> None:
        if self.get_config(config_id):
            self.current_config_id = config_id
            self.save()

    def set_vision_config(self, config_id: str) -> None:
        if self.get_config(config_id):
            self.current_vision_config_id = config_id
            self.save()

    def set_thinking_config(self, config_id: str) -> None:
        if self.get_config(config_id):
            self.current_thinking_config_id = config_id
            self.save()

    def get_region(self) -> dict | None:
        if (
            self.region
            and int(self.region.get("w", 0)) > 0
            and int(self.region.get("h", 0)) > 0
        ):
            return self.region
        return None

    def set_region(self, x: int, y: int, w: int, h: int) -> None:
        self.region = {"x": int(x), "y": int(y), "w": int(w), "h": int(h)}
        self.save()

    def upsert(self, config: ModelConfig) -> None:
        for i, existing in enumerate(self.configs):
            if existing.id == config.id:
                self.configs[i] = config
                break
        else:
            self.configs.append(config)
        self.save()

    def delete(self, config_id: str) -> bool:
        idx = next((i for i, c in enumerate(self.configs) if c.id == config_id), None)
        if idx is None:
            return False
        self.configs.pop(idx)
        if self.current_config_id == config_id:
            self.current_config_id = self.configs[0].id if self.configs else ""
        if self.current_vision_config_id == config_id:
            self.current_vision_config_id = self.configs[0].id if self.configs else ""
        if self.current_thinking_config_id == config_id:
            self.current_thinking_config_id = self.configs[0].id if self.configs else ""
        self.save()
        return True

    def duplicate(self, config_id: str) -> Optional[ModelConfig]:
        source = self.get_config(config_id)
        if not source:
            return None
        copy = ModelConfig.from_dict(source.to_dict())
        copy.id = uuid.uuid4().hex[:12]
        copy.name = f"{source.name}（副本）"
        self.configs.append(copy)
        self.save()
        return copy
