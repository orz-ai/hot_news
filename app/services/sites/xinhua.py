import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class XinhuaCrawler(Crawler):
    """新华网头条与要闻"""

    URL = "http://www.news.cn/"
    SELECTOR = "#headline a, #focus a"
    ARTICLE_PATTERN = re.compile(r"/\d{8}/[0-9a-f]+/c\.html$")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []
            response.encoding = response.apparent_encoding or "utf-8"
            soup = BeautifulSoup(response.text, "html.parser")
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        seen_urls = set()
        for link in soup.select(self.SELECTOR):
            if len(result) >= 30:
                break
            try:
                title = self.clean_text(link.get("title") or link.get_text(), limit=255)
                url = str(link.get("href") or "").strip()
                if not title or not url:
                    continue
                url = urljoin(self.URL, url)
                if not self.ARTICLE_PATTERN.search(url) or url in seen_urls:
                    continue

                seen_urls.add(url)
                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "xinhua",
                    "source_id": f"xinhua:{url}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "xinhua"
