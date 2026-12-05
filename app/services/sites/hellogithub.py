import datetime

import requests

from .crawler import Crawler


class HelloGitHubCrawler(Crawler):
    """HelloGitHub 热门仓库"""

    URL = "https://abroad.hellogithub.com/v1/"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={"sort_by": "featured", "tid": "", "page": 1},
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://hellogithub.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            items = payload.get("data", [])
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, AttributeError):
            return []

        result = []
        for index, item in enumerate(items[:30], 1):
            try:
                item_id = item.get("item_id")
                title = self.clean_text(item.get("title"), limit=255)
                if not title or not item_id:
                    continue

                author = self.clean_text(item.get("author"), limit=100)
                description = self.clean_text(item.get("summary"), limit=500)
                if author:
                    description = f"{description} | 作者: {author}".strip(" |")

                published_at = self.parse_datetime(item.get("updated_at"))
                result.append({
                    "title": title,
                    "url": f"https://hellogithub.com/repository/{item_id}",
                    "content": description or title,
                    "source": "hellogithub",
                    "source_id": f"hellogithub:{item_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": int(item.get("clicks_total") or 0),
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "hellogithub"
