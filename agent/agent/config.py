"""
Загрузка и валидация конфига из config.yaml
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
import yaml

DEBUG_LITE = False

@dataclass
class SendConfig:
    timeout: float = 10.0
    retries: int = 3
    retry_delay: float = 2.0
    buffer_size: int = 1000


@dataclass
class LoggingConfig:
    level: str = "INFO"
    file: str | None = "agent.log"


@dataclass
class Config:
    log_path: str
    backend_url: str
    api_key: str
    send: SendConfig = field(default_factory=SendConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    def __post_init__(self):
        self.backend_url = self.backend_url.rstrip("/")
        if not self.log_path:
            raise ValueError("log_path is required in config.yaml")
        if not self.api_key or self.api_key == "my-agent-key-change-me":
            raise ValueError("api_key must be set in config.yaml (not the example value)")


def load_config(path: str | Path = "config.yaml") -> Config:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Config file not found: {path}\n"
            f"Copy config.example.yaml → config.yaml and fill in your settings."
        )

    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    send_raw = raw.pop("send", {}) or {}
    logging_raw = raw.pop("logging", {}) or {}

    send = SendConfig(**{k: v for k, v in send_raw.items() if k in SendConfig.__dataclass_fields__})
    logging_cfg = LoggingConfig(**{k: v for k, v in logging_raw.items() if k in LoggingConfig.__dataclass_fields__})

    return Config(
        log_path=raw.get("log_path", ""),
        backend_url=raw.get("backend_url", "http://localhost:8000"),
        api_key=raw.get("api_key", ""),
        send=send,
        logging=logging_cfg,
    )
