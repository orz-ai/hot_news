from datetime import datetime
from typing import Any, Dict, List, Optional

import pytz

from app.core.config import LLMConfig, get_llm_config
from app.db.news_repository import get_platform_news
from app.db.analysis_repository import get_result, save_result, latest_result, result_lock
from app.llm.client import OpenAICompatibleClient
from app.llm.prompts import build_hot_summary_messages
from app.llm.schemas import HotNewsItem, HotSummaryResult
from app.utils.logger import log


UTC_TZ = pytz.UTC


class HotSummaryService:
    def __init__(self, llm_config: Optional[LLMConfig] = None):
        self.llm_config = llm_config or get_llm_config()
        self.client = OpenAICompatibleClient(self.llm_config)

    def get_summary(self, date_str: Optional[str] = None, refresh: bool = False) -> Dict[str, Any]:
        date_str = date_str or self._get_today_str()

        if not refresh:
            cached_data = get_result(date_str, 'llm_hot_summary')
            if cached_data:
                return cached_data

        if not self.llm_config.enabled:
            return {
                "status": "disabled",
                "message": "LLM 热点总结功能未启用",
                "date": date_str,
            }

        with result_lock('', 'llm_generation'):
            if not refresh:
                saved = get_result(date_str, 'llm_hot_summary')
                if saved:
                    return saved
            return self._generate_summary(date_str)

    def get_latest_summary(self) -> Dict[str, Any]:
        latest_summary = latest_result('llm_hot_summary')
        if latest_summary:
            return latest_summary
        if not self.llm_config.enabled:
            return {
                "status": "disabled",
                "message": "LLM 热点总结功能未启用",
                "date": self._get_today_str(),
            }

        return self.get_summary()

    def generate_summary(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        date_str = date_str or self._get_today_str()

        with result_lock('', 'llm_generation'):
            return self._generate_summary(date_str)

    def _generate_summary(self, date_str: str) -> Dict[str, Any]:

        if not self.client.is_configured():
            return {
                "status": "disabled",
                "message": "LLM 配置不完整，已跳过热点总结生成",
                "date": date_str,
            }

        news_items = self._load_news_items(date_str)
        if not news_items:
            return {
                "status": "empty",
                "message": "暂无热点数据可生成总结",
                "date": date_str,
            }

        previous_summary = self._get_previous_summary(date_str)
        messages = build_hot_summary_messages(date_str, previous_summary, news_items)

        try:
            summary_text = self.client.chat_completion(messages)
        except Exception as exc:
            log.error(f"Error generating LLM hot summary for {date_str}: {exc}")
            return {
                "status": "error",
                "message": str(exc),
                "date": date_str,
            }

        result = HotSummaryResult(
            status="success",
            message="LLM 热点总结生成完成",
            date=date_str,
            summary=summary_text,
            previous_summary_date=previous_summary.get("date") if previous_summary else None,
            news_count=len(news_items),
            platforms=sorted({item.platform for item in news_items}),
            generated_at=datetime.now(UTC_TZ).isoformat(),
        ).dict()

        self._save_summary(date_str, result)
        return result

    def _load_news_items(self, date_str: str) -> List[HotNewsItem]:
        from app.services import crawler_factory
        selected_platforms = set(self.llm_config.summary_platforms or [])

        collected_items: List[HotNewsItem] = []
        for platform in sorted(crawler_factory):
            if selected_platforms and platform not in selected_platforms:
                continue
            platform_news = get_platform_news(platform, date_str)
            platform_count = 0
            for news in platform_news:
                if platform_count >= self.llm_config.summary_platform_news_limit:
                    break
                if not isinstance(news, dict):
                    continue
                collected_items.append(
                    HotNewsItem(
                        platform=platform,
                        title=str(news.get("title", "")).strip(),
                        url=str(news.get("url", "")).strip(),
                        content=str(news.get("content") or news.get("desc") or "").strip(),
                        score=news.get("score") or news.get("hot"),
                        rank=news.get("rank"),
                    )
                )
                platform_count += 1
        return [item for item in collected_items if item.title]

    def _get_previous_summary(self, date_str: str) -> Optional[Dict[str, Any]]:
        return latest_result('llm_hot_summary', through_date=date_str)

    @staticmethod
    def is_due(llm_config: Optional[LLMConfig] = None) -> bool:
        config = llm_config or get_llm_config()
        interval = config.summary_interval
        if interval <= 0:
            return True

        latest_summary = latest_result('llm_hot_summary')
        generated_at = (latest_summary or {}).get("generated_at")
        if not generated_at:
            return True

        try:
            last_time = datetime.fromisoformat(generated_at)
        except (TypeError, ValueError):
            return True

        if last_time.tzinfo is None:
            # Historical naive summary timestamps were recorded in Shanghai time.
            last_time = pytz.timezone("Asia/Shanghai").localize(last_time)

        return (datetime.now(UTC_TZ) - last_time).total_seconds() >= interval

    def should_generate_summary(self) -> bool:
        return self.is_due(self.llm_config)

    def generate_if_due(self, date_str: str) -> Optional[Dict[str, Any]]:
        with result_lock('', 'llm_generation'):
            if not self.llm_config.enabled or not self.is_due(self.llm_config):
                return None
            return self._generate_summary(date_str)

    def _save_summary(self, date_str: str, result: Dict[str, Any]) -> None:
        save_result(date_str, 'llm_hot_summary', result)

    def _get_today_str(self) -> str:
        return datetime.now(UTC_TZ).strftime("%Y-%m-%d")
