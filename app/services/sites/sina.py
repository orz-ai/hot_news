import datetime

import requests

from .crawler import Crawler


class SinaCrawler(Crawler):
    """新浪热榜"""

    URL = "https://newsapp.sina.cn/api/hotlist"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={"newsId": "HB-1-snhs/top_news_list-all"},
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://news.sina.cn/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            items = payload.get("data", {}).get("hotList", [])
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        for index, item in enumerate(items[:30], 1):
            try:
                info = item.get("info") or {}
                base = (item.get("base") or {}).get("base") or {}
                title = self.clean_text(info.get("title"), limit=255)
                url = str(base.get("url") or "").strip()
                source_id = str(base.get("uniqueId") or url or title).strip()
                if not title or not url or not source_id:
                    continue

                hot_value = self.clean_text(info.get("hotValue"))
                score = int(hot_value.replace(",", "")) if hot_value.replace(",", "").isdigit() else hot_value

                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "sina",
                    "source_id": f"sina:{source_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": score,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "sina"
