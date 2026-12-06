import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class AutohomeCrawler(Crawler):
    """Autohome forum featured posts from the official page."""

    URL = "https://club.autohome.com.cn/jingxuan/"
    LIMIT = 30
    THREAD_ID_PATTERN = re.compile(r"/(\d+)-\d+\.html")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "referer": "https://www.autohome.com.cn/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.select("ul.content[data-author-profiles-url] li[tid]")
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_ids = set()
        for item in items:
            if len(result) >= self.LIMIT:
                break

            try:
                link = item.select_one("p a[title]")
                if not link:
                    continue

                title = self.clean_text(
                    link.get("title") or link.get_text(),
                    limit=255,
                )
                href = str(link.get("href") or "").strip()
                if not title or not href:
                    continue

                url = urljoin(self.URL, href)
                match = self.THREAD_ID_PATTERN.search(url)
                thread_id = self.clean_text(item.get("tid"))
                if not thread_id and match:
                    thread_id = match.group(1)
                if not thread_id or thread_id in seen_ids:
                    continue
                seen_ids.add(thread_id)

                category = self.clean_text(
                    item.select_one(".model-num").get_text()
                    if item.select_one(".model-num") else ""
                )
                author = self.clean_text(
                    item.select_one("dt.user span").get_text()
                    if item.select_one("dt.user span") else ""
                )
                content = " · ".join(part for part in (author, category) if part)

                result.append({
                    "title": title,
                    "url": url,
                    "content": content or title,
                    "source": "autohome",
                    "source_id": f"autohome:{thread_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "autohome"
