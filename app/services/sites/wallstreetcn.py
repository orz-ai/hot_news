import datetime

import requests

from .crawler import Crawler


class WallStreetCNCrawler(Crawler):
    """华尔街见闻热文"""

    HOT_URL = "https://api-one-wscn.awtmt.com/apiv1/content/articles/hot"
    LIVE_URL = "https://api-one-wscn.awtmt.com/apiv1/content/lives"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)
        try:
            items = self._fetch_hot()
            if not items:
                items = self._fetch_live()
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        for index, item in enumerate(items[:30], 1):
            try:
                item_id = item.get("id")
                title = self.clean_text(
                    item.get("title") or item.get("content_short") or item.get("content_text"),
                    limit=255,
                )
                if not title or item_id is None:
                    continue

                url = str(item.get("uri") or "").strip()
                if url.startswith("/"):
                    url = "https://wallstreetcn.com" + url
                if not url:
                    url = "https://wallstreetcn.com/live/global"

                description = self.clean_text(
                    item.get("content_short") or item.get("content_text") or title,
                    limit=500,
                )
                published_at = self.parse_datetime(item.get("display_time"))

                result.append({
                    "title": title,
                    "url": url,
                    "content": description,
                    "source": "wallstreetcn",
                    "source_id": f"wallstreetcn:{item_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - index,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def _fetch_hot(self):
        response = requests.get(
            self.HOT_URL,
            params={"period": "all"},
            headers={
                **self.header,
                "accept": "application/json, text/plain, */*",
                "referer": "https://wallstreetcn.com/",
            },
            timeout=self.timeout,
        )
        if response.status_code != 200:
            return []
        payload = response.json()
        items = payload.get("data", {}).get("day_items", [])
        return items if isinstance(items, list) else []

    def _fetch_live(self):
        response = requests.get(
            self.LIVE_URL,
            params={"channel": "global-channel", "limit": 30},
            headers={
                **self.header,
                "accept": "application/json, text/plain, */*",
                "referer": "https://wallstreetcn.com/live/global",
            },
            timeout=self.timeout,
        )
        if response.status_code != 200:
            return []
        payload = response.json()
        items = payload.get("data", {}).get("items", [])
        return items if isinstance(items, list) else []

    def crawler_name(self):
        return "wallstreetcn"
