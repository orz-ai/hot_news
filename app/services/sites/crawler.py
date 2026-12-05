from abc import ABC, abstractmethod
from datetime import datetime, timezone
import html
import re
from typing import List, Dict, Any


class Crawler(ABC):
    def __init__(self):
        self.header = {
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,"
                      "*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/86.0.4240.183 Safari/537.36"
        }
        self.timeout = 10

    @staticmethod
    def clean_text(value: Any, limit: int | None = None) -> str:
        """Strip markup and collapse whitespace from third-party content."""
        text = html.unescape(str(value or ""))
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        if limit and len(text) > limit:
            return text[:limit - 3].rstrip() + "..."
        return text

    @staticmethod
    def parse_datetime(value: Any, default_timezone=timezone.utc):
        """Parse ISO or Unix timestamps and return an aware UTC datetime."""
        if value is None or value == "":
            return None
        if isinstance(value, (int, float)) or (
            isinstance(value, str) and value.strip().isdigit()
        ):
            timestamp = float(value)
            if timestamp > 10_000_000_000:
                timestamp /= 1000
            return datetime.fromtimestamp(timestamp, tz=timezone.utc)

        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=default_timezone)
        return parsed.astimezone(timezone.utc)
    
    @abstractmethod
    def fetch(self, date_str: str) -> List[Dict[str, Any]]:
        """获取新闻列表"""
        pass
    
    @abstractmethod
    def crawler_name(self) -> str:
        """获取爬虫名称"""
        pass
