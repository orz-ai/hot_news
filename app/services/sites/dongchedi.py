import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class DongchediCrawler(Crawler):
    """Dongchedi article ranking, sourced from its public TopHub list."""

    URL = "https://tophub.today/n/RrvW7XDv5z"
    LIMIT = 30
    ARTICLE_ID_PATTERN = re.compile(r"/article/(\d+)")

    @staticmethod
    def parse_score(value):
        text = Crawler.clean_text(value).replace(",", "")
        if not text:
            return 0

        multiplier = 1
        if text.endswith("万"):
            multiplier = 10_000
        elif text.endswith("亿"):
            multiplier = 100_000_000

        match = re.search(r"\d+(?:\.\d+)?", text)
        if not match:
            return 0
        return max(0, int(float(match.group()) * multiplier))

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "referer": "https://tophub.today/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            rows = soup.select(".rank-all-item table.table tbody tr")
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_ids = set()
        for row in rows:
            if len(result) >= self.LIMIT:
                break

            try:
                link = row.select_one("td a[href*='/article/']")
                if not link:
                    continue

                title = self.clean_text(
                    link.get("title") or link.get_text(),
                    limit=255,
                )
                href = str(link.get("href") or "").strip()
                match = self.ARTICLE_ID_PATTERN.search(href)
                if not title or not match:
                    continue

                article_id = match.group(1)
                if article_id in seen_ids:
                    continue
                seen_ids.add(article_id)

                score_node = row.select_one("td.ws")
                score = self.parse_score(
                    score_node.get_text() if score_node else ""
                )

                result.append({
                    "title": title,
                    "url": urljoin(self.URL, href),
                    "content": title,
                    "source": "dongchedi",
                    "source_id": f"dongchedi:{article_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": score or 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "dongchedi"
