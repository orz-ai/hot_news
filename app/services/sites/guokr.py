import datetime

import requests

from .crawler import Crawler


class GuokrCrawler(Crawler):
    """果壳科学文章"""

    URL = "https://www.guokr.com/beta/proxy/science_api/articles"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={"limit": 30},
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://www.guokr.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            items = response.json()
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        for index, item in enumerate(items[:30], 1):
            try:
                article_id = str(item.get("id") or "").strip()
                title = self.clean_text(item.get("title"), limit=255)
                if not article_id or not title:
                    continue

                author = self.clean_text((item.get("author") or {}).get("nickname"), limit=100)
                description = self.clean_text(item.get("summary"), limit=500) or author or title
                published_at = self.parse_datetime(item.get("date_published"))

                result.append({
                    "title": title,
                    "url": f"https://www.guokr.com/article/{article_id}",
                    "content": description,
                    "source": "guokr",
                    "source_id": f"guokr:{article_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - index,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "guokr"
