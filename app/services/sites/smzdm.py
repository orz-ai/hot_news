import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class SmzdmCrawler(Crawler):
    """什么值得买排行榜"""

    URL = "https://www.smzdm.com/top/"
    ITEM_ID_PATTERN = re.compile(r"/p/([^/?#]+)")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "referer": "https://www.smzdm.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            links = soup.select(
                "a.feed-deal-card__title-link, "
                "a.feed-article-card__title-link"
            )
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_urls = set()
        for link in links:
            if len(result) >= 30:
                break
            try:
                title = self.clean_text(
                    link.get("title") or link.get_text(),
                    limit=255,
                )
                url = str(link.get("href") or "").strip()
                if not title or not url:
                    continue

                url = urljoin(self.URL, url)
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                match = self.ITEM_ID_PATTERN.search(url)
                item_id = match.group(1) if match else url
                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "smzdm",
                    "source_id": f"smzdm:{item_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "smzdm"
