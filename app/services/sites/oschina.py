import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class OschinaCrawler(Crawler):
    """OSChina news feed from the official public news page."""

    URL = "https://www.oschina.net/news"
    LIMIT = 30
    ARTICLE_ID_PATTERN = re.compile(r"/news/(\d+)")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "referer": "https://www.oschina.net/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.select("#newsList .news-item")
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_ids = set()
        for item in items:
            if len(result) >= self.LIMIT:
                break

            try:
                title_node = item.select_one(".title")
                if not title_node:
                    continue

                title = self.clean_text(
                    title_node.get("title") or title_node.get_text(),
                    limit=255,
                )
                href = str(item.get("data-url") or "").strip()
                match = self.ARTICLE_ID_PATTERN.search(href)
                if not title or not match:
                    continue

                article_id = match.group(1)
                if article_id in seen_ids:
                    continue
                seen_ids.add(article_id)

                summary_node = item.select_one(".description .line-clamp")
                summary = self.clean_text(
                    summary_node.get_text() if summary_node else "",
                    limit=500,
                )

                result.append({
                    "title": title,
                    "url": urljoin(self.URL, href),
                    "content": summary or title,
                    "source": "oschina",
                    "source_id": f"oschina:{article_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "oschina"
