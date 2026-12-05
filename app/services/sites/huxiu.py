import datetime

import requests

from .crawler import Crawler


class HuxiuCrawler(Crawler):
    """Huxiu article feed."""

    URL = "https://api-article.huxiu.com/web/article/articleList"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={
                    "platform": "www",
                    "page": 1,
                    "pageSize": 30,
                },
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://www.huxiu.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []
            payload = response.json()
            if payload.get("success") is False:
                return []
            data = payload.get("data")
            items = data.get("dataList", []) if isinstance(data, dict) else []
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError, AttributeError):
            return []

        result = []
        for item in items:
            if len(result) >= 30:
                break
            try:
                article_id = str(item.get("aid") or "").strip()
                title = self.clean_text(item.get("title"), limit=255)
                url = str(item.get("share_url") or "").strip()
                if not article_id or not title:
                    continue
                if not url:
                    url = f"https://www.huxiu.com/article/{article_id}.html"

                summary = self.clean_text(item.get("summary"), limit=1000)
                published_at = self.parse_datetime(item.get("dateline"))
                result.append({
                    "title": title,
                    "url": url,
                    "content": summary or title,
                    "source": "huxiu",
                    "source_id": f"huxiu:{article_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "huxiu"
