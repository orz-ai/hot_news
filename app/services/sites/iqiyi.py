import datetime
import re

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class IQiyiCrawler(Crawler):
    """iQIYI popular video ranking."""

    URL = "https://www.iqiyi.com/ranks1/1/0"
    ITEM_ID_PATTERN = re.compile(r"/v_([^./?#]+)\.html")
    RANK_PATTERN = re.compile(r"^\s*(\d+)\s*")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "referer": "https://www.iqiyi.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            links = soup.select('a.rvi__box[href*="iqiyi.com/v_"]')
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_ids = set()
        for link in links:
            try:
                href = str(link.get("href") or "").strip()
                if href.startswith("//"):
                    href = f"https:{href}"
                if not href.startswith("http"):
                    continue

                match = self.ITEM_ID_PATTERN.search(href)
                if not match:
                    continue
                item_id = match.group(1)
                if item_id in seen_ids:
                    continue
                seen_ids.add(item_id)

                title_element = link.select_one(".rvi__tit1")
                raw_title = self.clean_text(
                    title_element.get_text() if title_element else "",
                    limit=255,
                )
                if not raw_title:
                    continue

                rank_match = self.RANK_PATTERN.match(raw_title)
                rank = int(rank_match.group(1)) if rank_match else len(result) + 1
                title = self.RANK_PATTERN.sub("", raw_title, count=1).strip()
                if not title:
                    title = raw_title

                type_element = link.select_one(".rvi__type1")
                info = self.clean_text(
                    type_element.get_text() if type_element else "",
                    limit=300,
                )
                description_element = link.select_one(".rvi__des2")
                description = self.clean_text(
                    description_element.get_text() if description_element else "",
                    limit=500,
                )
                index_element = link.select_one(".rvi__index")
                index_text = self.clean_text(
                    index_element.get_text() if index_element else "",
                    limit=100,
                )

                content_parts = []
                if info:
                    content_parts.append(info)
                if description:
                    content_parts.append(description)
                if index_text:
                    content_parts.append(f"热度 {index_text}")

                score_match = re.search(r"[\d,]+", index_text)
                score = int(score_match.group(0).replace(",", "")) if score_match else max(
                    1, 1000 - len(result)
                )

                result.append({
                    "title": title,
                    "url": href,
                    "content": " | ".join(content_parts) or title,
                    "source": "iqiyi",
                    "source_id": f"iqiyi:{item_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": score,
                    "rank": rank,
                })
                if len(result) >= 30:
                    break
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "iqiyi"
