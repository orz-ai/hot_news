import datetime
import json

import requests

from .crawler import Crawler


CHINA_TZ = datetime.timezone(datetime.timedelta(hours=8))


class CctvCrawler(Crawler):
    """央视新闻要闻"""

    URL = "https://news.cctv.com/2019/07/gaiban/cmsdatainterface/page/news_1.jsonp"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={"cb": "news"},
                headers={
                    **self.header,
                    "accept": "text/javascript, application/javascript, */*;q=0.8",
                    "referer": "https://news.cctv.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []
            response.encoding = "utf-8"

            raw = response.text.strip()
            start = raw.find("(")
            end = raw.rfind(")")
            if start < 0 or end <= start:
                return []
            payload = json.loads(raw[start + 1:end])
            items = payload.get("data", {}).get("list", [])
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

                description = self.clean_text(item.get("brief"), limit=500) or title
                published_at = self.parse_datetime(
                    item.get("focus_date"),
                    default_timezone=CHINA_TZ,
                )
                source_id = str(item.get("id") or url).strip()
                result.append({
                    "title": title,
                    "url": url,
                    "content": description,
                    "source": "cctv",
                    "source_id": f"cctv:{source_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - index,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "cctv"
