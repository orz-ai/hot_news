import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


CHINA_TZ = datetime.timezone(datetime.timedelta(hours=8))


class YicaiCrawler(Crawler):
    """Yicai news feed."""

    URL = "https://www.yicai.com/news/"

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
            response.encoding = "utf-8"
            soup = BeautifulSoup(response.text, "html.parser")
        except (requests.RequestException, TypeError, ValueError):
            return []

        result = []
        seen_urls = set()
        for link in soup.select("a[href]"):
            if len(result) >= 30:
                break
            try:
                href = str(link.get("href") or "").strip()
                if not href.startswith("/news/"):
                    continue

                title_node = link.select_one("h2")
                title = self.clean_text(
                    title_node.get_text(" ", strip=True) if title_node else link.get("title"),
                    limit=255,
                )
                url = urljoin(self.URL, href)
                if not title or url in seen_urls:
                    continue

                seen_urls.add(url)
                summary_node = link.select_one("p")
                time_node = link.select_one(".rightspan")
                content = self.clean_text(
                    summary_node.get_text(" ", strip=True) if summary_node else "",
                    limit=1000,
                )
                published_at = self._parse_time(
                    time_node.get_text(" ", strip=True) if time_node else ""
                )

                result.append({
                    "title": title,
                    "url": url,
                    "content": content or title,
                    "source": "yicai",
                    "source_id": f"yicai:{url}",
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
        for prefix, days_ago in (("今天", 0), ("昨天", 1)):
            if text.startswith(prefix):
                time_text = text[len(prefix):].strip()
                try:
                    parsed_time = datetime.datetime.strptime(time_text, "%H:%M").time()
                    parsed = datetime.datetime.combine(
                        (now - datetime.timedelta(days=days_ago)).date(),
                        parsed_time,
                        tzinfo=CHINA_TZ,
                    )
                    return parsed.astimezone(datetime.timezone.utc)
                except ValueError:
                    return None

        full_match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{2})", text)
        short_match = re.fullmatch(r"(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{2})", text)
        try:
            if full_match:
                year, month, day, hour, minute = map(int, full_match.groups())
            elif short_match:
                month, day, hour, minute = map(int, short_match.groups())
                year = now.year
            else:
                return None
            parsed = datetime.datetime(year, month, day, hour, minute, tzinfo=CHINA_TZ)
        except ValueError:
            return None
        return parsed.astimezone(datetime.timezone.utc)

    def crawler_name(self):
        return "yicai"
