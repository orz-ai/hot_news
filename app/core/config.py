import os
import yaml
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

# 配置文件路径
CONFIG_PATH = os.environ.get("CONFIG_PATH", "config/config.yaml")

class AppConfig(BaseModel):
    title: str
    description: str
    version: str
    host: str
    port: int
    debug: bool = True
    cors: Dict[str, Any]

class DatabaseConfig(BaseModel):
    host: str
    port: int = 3306
    user: str
    password: str
    db: str
    charset: str
    autocommit: bool = True

class RedisConfig(BaseModel):
    host: str
    port: int
    db: int
    password: str = ""
    decode_responses: bool = False
    socket_timeout: int = 5
    socket_connect_timeout: int = 5
    health_check_interval: int = 30

class CrawlerConfig(BaseModel):
    interval: int
    timeout: int
    max_retry_count: int
    max_instances: int
    misfire_grace_time: int

class LoggingConfig(BaseModel):
    level: str
    format: str
    dir: str
    file: str
    max_size: int
    backup_count: int
    daily_backup_count: int
    timezone: str

class SchedulerConfig(BaseModel):
    thread_pool_size: int
    process_pool_size: int
    coalesce: bool
    max_instances: int
    misfire_grace_time: int
    timezone: str

class LLMConfig(BaseModel):
    enabled: bool = False
    provider: str = "openai-compatible"
    base_url: str = ""
    api_key: str = ""
    # `codex-responses` provider 专用凭据。
    codex_token: str = ""
    codex_account_id: str = ""
    stream: bool = False
    model: str = ""
    timeout: int = 60
    temperature: float = 0.3
    max_tokens: int = 1200
    summary_expire: int = 0
    summary_interval: int = 21600
    summary_platforms: List[str] = Field(default_factory=list)
    summary_platform_news_limit: int = 10

class NotificationConfig(BaseModel):
    dingtalk: Dict[str, Any] = Field(default_factory=dict)
    # 可以添加其他通知方式的配置
    # wechat: Dict[str, Any] = Field(default_factory=dict)
    # email: Dict[str, Any] = Field(default_factory=dict)

class Config(BaseModel):
    app: AppConfig
    database: DatabaseConfig
    redis: RedisConfig
    crawler: CrawlerConfig
    logging: LoggingConfig
    scheduler: SchedulerConfig
    llm: Optional[LLMConfig] = None
    notification: Optional[NotificationConfig] = None

# 全局配置对象
_config: Optional[Config] = None


_ENV_OVERRIDES = (
    ("app", "host", "HOTNEWS_APP_HOST"),
    ("app", "port", "HOTNEWS_APP_PORT"),
    ("app", "debug", "HOTNEWS_APP_DEBUG"),
    ("database", "host", "HOTNEWS_DB_HOST"),
    ("database", "port", "HOTNEWS_DB_PORT"),
    ("database", "user", "HOTNEWS_DB_USER"),
    ("database", "password", "HOTNEWS_DB_PASSWORD"),
    ("database", "db", "HOTNEWS_DB_NAME"),
    ("redis", "host", "HOTNEWS_REDIS_HOST"),
    ("redis", "port", "HOTNEWS_REDIS_PORT"),
    ("redis", "db", "HOTNEWS_REDIS_DB"),
    ("redis", "password", "HOTNEWS_REDIS_PASSWORD"),
    ("crawler", "interval", "HOTNEWS_CRAWLER_INTERVAL"),
    ("logging", "level", "HOTNEWS_LOG_LEVEL"),
    ("logging", "dir", "HOTNEWS_LOG_DIR"),
    ("llm", "enabled", "HOTNEWS_LLM_ENABLED"),
    ("llm", "provider", "HOTNEWS_LLM_PROVIDER"),
    ("llm", "base_url", "HOTNEWS_LLM_BASE_URL"),
    ("llm", "api_key", "HOTNEWS_LLM_API_KEY"),
    ("llm", "codex_token", "HOTNEWS_LLM_CODEX_TOKEN"),
    ("llm", "codex_account_id", "HOTNEWS_LLM_CODEX_ACCOUNT_ID"),
    ("llm", "model", "HOTNEWS_LLM_MODEL"),
)


def _apply_env_overrides(config_data: Dict[str, Any]) -> Dict[str, Any]:
    """Overlay deployment secrets and service addresses without changing local YAML."""
    for section, key, env_name in _ENV_OVERRIDES:
        value = os.environ.get(env_name)
        if value is not None:
            config_data.setdefault(section, {})[key] = value
    return config_data


def load_config() -> Config:
    """加载配置文件"""
    global _config
    if _config is None:
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                config_data = _apply_env_overrides(yaml.safe_load(f))
                _config = Config(**config_data)
        except Exception as e:
            raise RuntimeError(f"Failed to load configuration: {e}")
    return _config

def get_config() -> Config:
    """获取配置对象"""
    if _config is None:
        return load_config()
    return _config

# 便捷访问函数
def get_app_config() -> AppConfig:
    return get_config().app

def get_db_config() -> DatabaseConfig:
    return get_config().database

def get_redis_config() -> RedisConfig:
    return get_config().redis

def get_crawler_config() -> CrawlerConfig:
    return get_config().crawler

def get_logging_config() -> LoggingConfig:
    return get_config().logging

def get_scheduler_config() -> SchedulerConfig:
    return get_config().scheduler

def get_llm_config() -> LLMConfig:
    config = get_config()
    if config.llm:
        return config.llm
    return LLMConfig()

def get_notification_config() -> Dict[str, Any]:
    """获取通知配置"""
    config = get_config()
    if config.notification:
        return config.notification.dict()
    return {}
