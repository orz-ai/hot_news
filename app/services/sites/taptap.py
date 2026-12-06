import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class TapTapCrawler(Crawler):
    """TapTap popular game ranking."""

    URL = "https://www.taptap.cn/top/download"
    ITEM_ID_PATTERN = re.compile(r"/app/(\d+)")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "referer": "https://www.taptap.cn/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            links = soup.select('a.ranking-card[href*="/app/"]')
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_ids = set()
        for link in links:
            try:
                href = str(link.get("href") or "").strip()
                match = self.ITEM_ID_PATTERN.search(href)
                if not match:
                    continue

                item_id = match.group(1)
                if item_id in seen_ids:
                    continue
                seen_ids.add(item_id)

                title_element = link.select_one(".ranking-card__title")
                title = self.clean_text(
                    title_element.get_text() if title_element else "",
                    limit=255,
                )
                if not title:
                    continue

                rating_element = link.select_one(".ranking-card__rating")
                rating = self.clean_text(
                    rating_element.get_text() if rating_element else "",
                    limit=50,
                )
                platform_element = link.select_one(".ranking-card__platform-tag")
                platform = self.clean_text(
                    platform_element.get_text() if platform_element else "",
                    limit=100,
                )
                hint_element = link.select_one(".ranking-card__hint")
                hint = self.clean_text(
                    hint_element.get_text() if hint_element else "",
                    limit=100,
                )

                rank_element = link.select_one(".ranking-card__rank-number")
                rank_text = self.clean_text(
                    rank_element.get_text() if rank_element else "",
                    limit=20,
                )
                rank = int(rank_text) if rank_text.isdigit() else len(result) + 1

                details = []
                if rating:
                    details.append(f"评分 {rating}")
                if platform:
                    details.append(platform)
                if hint:
                    details.append(hint)

                result.append({
                    "title": title,
                    "url": urljoin(self.URL, href),
                    "content": " | ".join(details) or title,
                    "source": "taptap",
                    "source_id": f"taptap:{item_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": rating or max(1, 1000 - len(result)),
                    "rank": rank,
                })
                if len(result) >= 30:
                    break
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "taptap"
