import datetime
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class PeopleCrawler(Crawler):
    """人民网头条与要闻"""

    URL = "http://www.people.com.cn/"
    SELECTOR = "#rm_topline a, #rm_topread a, #aq_one a, #aq_two a"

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
                if not title or not url or url.startswith("javascript:"):
                    continue
                url = urljoin(self.URL, url)
                if url in seen_urls:
                    continue

                seen_urls.add(url)
                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "people",
                    "source_id": f"people:{url}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "people"
