import datetime
import json
import re
from urllib.parse import urljoin

import requests

from .crawler import Crawler


class SohuCrawler(Crawler):
    """搜狐新闻首页要闻"""

    URL = "https://www.sohu.com/"
    DATA_PATTERN = re.compile(r"window\.PcHomeClientData\s*=\s*")
    SECTIONS = ("Yule", "Sports", "IT")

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
            response.encoding = "utf-8"

            match = self.DATA_PATTERN.search(response.text)
            if not match:
                return []
            page_data, _ = json.JSONDecoder().raw_decode(response.text[match.end():])
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        seen_urls = set()
        for section in self.SECTIONS:
            section_data = page_data.get(section) or {}
            items = ((section_data.get("param") or {}).get("data1") or {}).get("list", [])
            if not isinstance(items, list):
                continue

            for item in items:
                if len(result) >= 30:
                    break
                try:
                    title = self.clean_text(item.get("title"), limit=255)
                    url = str(item.get("url") or "").strip()
                    if not title or not url:
                        continue
                    if url.startswith("//"):
                        url = "https:" + url
                    else:
                        url = urljoin(self.URL, url)
                    if url in seen_urls:
                        continue

                    seen_urls.add(url)
                    source_id = str(item.get("id") or url).strip()
                    result.append({
                        "title": title,
                        "url": url,
                        "content": self.clean_text(item.get("excerpt"), limit=500) or title,
                        "source": "sohu",
                        "source_id": f"sohu:{source_id}",
                        "source_published_at": None,
                        "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                        "score": 1000 - len(result),
                        "rank": len(result) + 1,
                    })
                except (TypeError, ValueError):
                    continue
            if len(result) >= 30:
                break

        return result

    def crawler_name(self):
        return "sohu"
