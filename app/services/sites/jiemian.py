import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


CHINA_TZ = datetime.timezone(datetime.timedelta(hours=8))


class JiemianCrawler(Crawler):
    """Jiemian News homepage articles."""

    URL = "https://www.jiemian.com/"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept-language": "zh-CN,zh;q=0.9",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []
            response.encoding = response.apparent_encoding or "utf-8"
            soup = BeautifulSoup(response.text, "html.parser")
            entries = soup.select(".news-view")
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_urls = set()
        for entry in entries:
            if len(result) >= 30:
                break
            try:
                title_node = entry.select_one(".news-header .title")
                image_node = entry.select_one("img[alt]")
                title = self.clean_text(
                    title_node.get_text(" ", strip=True)
                    if title_node
                    else image_node.get("alt") if image_node else "",
                    limit=255,
                )

                link_node = entry.select_one(".news-header a[href]") or entry.select_one("a[href]")
                url = str(link_node.get("href") or "").strip() if link_node else ""
                if not title or not url:
                    continue
                url = urljoin(self.URL, url)
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                time_node = entry.select_one(".news-footer .date")
                published_at = self._parse_time(
                    time_node.get_text(" ", strip=True) if time_node else ""
                )
                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "jiemian",
                    "source_id": f"jiemian:{url}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    @staticmethod
    def _parse_time(value):
        text = str(value or "").strip()
        if not text:
            return None

        now = datetime.datetime.now(CHINA_TZ)
        try:
            match = re.fullmatch(r"(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2})", text)
            if not match:
                return None
            month, day, hour, minute = map(int, match.groups())
            parsed = datetime.datetime(now.year, month, day, hour, minute, tzinfo=CHINA_TZ)
            if parsed > now + datetime.timedelta(days=1):
                parsed = parsed.replace(year=now.year - 1)
        except ValueError:
            return None
        return parsed.astimezone(datetime.timezone.utc)

    def crawler_name(self):
        return "jiemian"
