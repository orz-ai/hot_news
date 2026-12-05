import datetime
import json
import re

import requests

from .crawler import Crawler


CHINA_TZ = datetime.timezone(datetime.timedelta(hours=8))


class IfengCrawler(Crawler):
    """凤凰网热点新闻"""

    URL = "https://www.ifeng.com/"
    ALL_DATA_PATTERN = re.compile(r"var\s+allData\s*=\s*(\{[\s\S]*?\});")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []
            response.encoding = "utf-8"

            match = self.ALL_DATA_PATTERN.search(response.text)
            if not match:
                return []
            all_data = json.loads(match.group(1))
            items = all_data.get("hotNews1", [])
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        for index, item in enumerate(items[:30], 1):
            try:
                title = self.clean_text(item.get("title"), limit=255)
                url = str(item.get("url") or "").strip()
                if not title or not url:
                    continue

                published_at = self.parse_datetime(
                    item.get("newsTime"),
                    default_timezone=CHINA_TZ,
                )
                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "ifeng",
                    "source_id": f"ifeng:{url}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - index,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "ifeng"
