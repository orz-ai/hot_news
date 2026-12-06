import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class XianzhiCrawler(Crawler):
    """Xianzhi Community articles from the official news page."""

    URL = "https://xz.aliyun.com/news"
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
                    "referer": "https://xz.aliyun.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            article_links = soup.select('a[href^="/news/"]')
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_ids = set()
        for link in article_links:
            if len(result) >= self.LIMIT:
                break

            try:
                href = str(link.get("href") or "").strip()
                match = self.ARTICLE_ID_PATTERN.search(href)
                if not match:
                    continue

                article_id = match.group(1)
                if article_id in seen_ids:
                    continue
                seen_ids.add(article_id)

                title_node = link.select_one("h3") or link
                title = self.clean_text(
                    title_node.get_text(" ", strip=True),
                    limit=255,
                )
                if not title:
                    continue

                summary_node = link.find_next("p")
                summary = self.clean_text(
                    summary_node.get_text(" ", strip=True) if summary_node else "",
                    limit=500,
                )

                result.append({
                    "title": title,
                    "url": urljoin(self.URL, href),
                    "content": summary or title,
                    "source": "xianzhi",
                    "source_id": f"xianzhi:{article_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (AttributeError, TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "xianzhi"
