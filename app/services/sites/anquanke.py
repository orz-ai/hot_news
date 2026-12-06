import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class AnquankeCrawler(Crawler):
    """Anquanke security articles from the official news page."""

    URL = "https://www.anquanke.com/news"
    LIMIT = 30
    ARTICLE_ID_PATTERN = re.compile(r"/post/id/(\d+)")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)
        china_timezone = datetime.timezone(datetime.timedelta(hours=8))

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "referer": "https://www.anquanke.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.select(".article-item")
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_ids = set()
        for item in items:
            if len(result) >= self.LIMIT:
                break

            try:
                title_node = item.select_one(".title a[href^='/post/id/']")
                if not title_node:
                    continue

                href = str(title_node.get("href") or "").strip()
                match = self.ARTICLE_ID_PATTERN.search(href)
                title = self.clean_text(
                    title_node.get("title") or title_node.get_text(),
                    limit=255,
                )
                if not title or not match:
                    continue

                article_id = match.group(1)
                if article_id in seen_ids:
                    continue
                seen_ids.add(article_id)

                author_node = item.select_one(".user-name")
                date_node = item.select_one(".date")
                view_node = item.select_one(".pv .count")
                author = self.clean_text(
                    author_node.get_text() if author_node else "",
                    limit=100,
                )
                date_text = self.clean_text(
                    date_node.get_text() if date_node else "",
                    limit=100,
                )
                view_count = self.clean_text(
                    view_node.get_text() if view_node else "",
                    limit=30,
                )

                try:
                    published_at = self.parse_datetime(
                        date_text,
                        default_timezone=china_timezone,
                    )
                except (TypeError, ValueError):
                    published_at = None

                content = " | ".join(
                    part for part in (
                        f"作者: {author}" if author else "",
                        f"时间: {date_text}" if date_text else "",
                        f"阅读: {view_count}" if view_count else "",
                    )
                    if part
                )

                result.append({
                    "title": title,
                    "url": urljoin(self.URL, href),
                    "content": content or title,
                    "source": "anquanke",
                    "source_id": f"anquanke:{article_id}",
                    "source_published_at": (
                        published_at.isoformat() if published_at else None
                    ),
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (AttributeError, TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "anquanke"
