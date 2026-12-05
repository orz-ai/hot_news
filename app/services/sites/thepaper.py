import datetime

import requests

from .crawler import Crawler


class ThePaperCrawler(Crawler):
    """澎湃新闻热榜"""

    URL = "https://cache.thepaper.cn/contentapi/wwwIndex/rightSidebar"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://www.thepaper.cn/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            hot_news = payload.get("data", {}).get("hotNews", [])
            if not isinstance(hot_news, list):
                return []
        except (requests.RequestException, ValueError, AttributeError):
            return []

        result = []
        for index, item in enumerate(hot_news[:30], 1):
            try:
                cont_id = item.get("contId")
                title = self.clean_text(item.get("name"), limit=255)
                if not title or not cont_id:
                    continue

                published_at = self.parse_datetime(item.get("pubTimeLong"))
                praise = self.clean_text(item.get("praiseTimes"))
                score = int(praise) if praise.isdigit() else 0

                result.append({
                    "title": title,
                    "url": f"https://www.thepaper.cn/newsDetail_forward_{cont_id}",
                    "content": title,
                    "source": "thepaper",
                    "source_id": f"thepaper:{cont_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": score,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "thepaper"
