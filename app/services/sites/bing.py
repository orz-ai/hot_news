import datetime
import re

import requests

from .crawler import Crawler


class BingCrawler(Crawler):
    """Trending stories from the Bing homepage."""

    API_URL = "https://www.bing.com/hp/api/v1/msnpopularnow"
    LIMIT = 24
    ARTICLE_ID_PATTERN = re.compile(r"/ar-([A-Za-z0-9]+)")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.API_URL,
                params={
                    "format": "json",
                    "setlang": "zh-Hans",
                    "ecount": self.LIMIT,
                    "efirst": 0,
                },
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "accept-language": "zh-CN,zh;q=0.9",
                    "referer": "https://www.bing.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            groups = payload.get("data")
            if not isinstance(groups, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        items = []
        for group in groups:
            if not isinstance(group, dict) or group.get("typeName") != "TrendingNow":
                continue
            group_items = group.get("items")
            if isinstance(group_items, list):
                items.extend(group_items)

        result = []
        seen_urls = set()
        for item in items:
            if len(result) >= self.LIMIT:
                break
            if not isinstance(item, dict):
                continue

            title = self.clean_text(item.get("title"), limit=255)
            url = str(item.get("url") or "").strip()
            if not title or not url or url in seen_urls:
                continue
            seen_urls.add(url)

            match = self.ARTICLE_ID_PATTERN.search(url)
            identifier = match.group(1) if match else url
            summary = self.clean_text(item.get("tooltip"), limit=500)

            result.append({
                "title": title,
                "url": url,
                "content": summary or title,
                "source": "bing",
                "source_id": f"bing:{identifier}",
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": 1000 - len(result),
                "rank": len(result) + 1,
            })

        return result

    def crawler_name(self):
        return "bing"
