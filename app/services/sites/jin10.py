import datetime
import json
import re

import requests

from .crawler import Crawler


class Jin10Crawler(Crawler):
    """金十数据快讯"""

    URL = "https://www.jin10.com/flash_newest.js"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={"t": int(current_time.timestamp() * 1000)},
                headers={
                    **self.header,
                    "accept": "text/javascript, application/javascript, */*;q=0.8",
                    "referer": "https://www.jin10.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            raw = response.text.strip()
            raw = re.sub(r"^var\s+newest\s*=\s*", "", raw)
            raw = re.sub(r";\s*$", "", raw)
            items = json.loads(raw)
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        for index, item in enumerate(items[:30], 1):
            try:
                item_id = item.get("id")
                data = item.get("data") or {}
                raw_text = data.get("title") or data.get("content") or ""
                raw_text = self.clean_text(raw_text, limit=500)
                if not raw_text or item_id is None:
                    continue

                title_match = re.match(r"^【([^】]+)】\s*(.*)$", raw_text)
                if title_match:
                    title = self.clean_text(title_match.group(1), limit=255)
                    description = self.clean_text(title_match.group(2), limit=500)
                else:
                    title = self.clean_text(raw_text, limit=120)
                    description = raw_text

                published_at = self.parse_datetime(item.get("time"))
                important = bool(item.get("important"))
                if important:
                    description = f"重要快讯 | {description}".strip(" |")

                result.append({
                    "title": title,
                    "url": f"https://flash.jin10.com/detail/{item_id}",
                    "content": description or title,
                    "source": "jin10",
                    "source_id": f"jin10:{item_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - index + (100 if important else 0),
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "jin10"
