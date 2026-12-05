import datetime

import requests

from .crawler import Crawler


class NowCoderCrawler(Crawler):
    """牛客热榜"""

    URL = "https://gw-c.nowcoder.com/api/sparta/hot-search/top-hot-pc"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={
                    "size": 20,
                    "_": int(current_time.timestamp() * 1000),
                    "t": "",
                },
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://www.nowcoder.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            items = payload.get("data", {}).get("result", [])
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, AttributeError):
            return []

        result = []
        for index, item in enumerate(items[:20], 1):
            try:
                title = self.clean_text(item.get("title"), limit=255)
                item_type = item.get("type")
                if item_type == 74 and item.get("uuid"):
                    item_id = item.get("uuid")
                    url = f"https://www.nowcoder.com/feed/main/detail/{item_id}"
                elif item.get("id") is not None:
                    item_id = item.get("id")
                    url = f"https://www.nowcoder.com/discuss/{item_id}"
                else:
                    continue

                if not title:
                    continue

                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "nowcoder",
                    "source_id": f"nowcoder:{item_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - index,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "nowcoder"
