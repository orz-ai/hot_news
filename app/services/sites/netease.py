import datetime

import requests

from .crawler import Crawler


CHINA_TZ = datetime.timezone(datetime.timedelta(hours=8))


class NeteaseCrawler(Crawler):
    """网易新闻热榜"""

    URL = "https://m.163.com/fe/api/hot/news/flow"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://m.163.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            items = payload.get("data", {}).get("list", [])
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        for index, item in enumerate(items[:30], 1):
            try:
                title = self.clean_text(item.get("title"), limit=255)
                doc_id = str(item.get("docid") or "").strip()
                if not title or not doc_id:
                    continue

                url = str(item.get("url") or "").strip()
                if not url:
                    url = f"https://www.163.com/dy/article/{doc_id}.html"
                published_at = self.parse_datetime(item.get("ptime"), default_timezone=CHINA_TZ)
                source_name = self.clean_text(item.get("source"), limit=100)

                result.append({
                    "title": title,
                    "url": url,
                    "content": source_name or title,
                    "source": "netease",
                    "source_id": f"netease:{doc_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - index,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "netease"
