import datetime
import warnings
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import requests
from urllib3.exceptions import InsecureRequestWarning

from .crawler import Crawler


class SecpulseCrawler(Crawler):
    """Security Pulse articles from the official RSS feed."""

    URL = "https://www.secpulse.com/feed"
    LIMIT = 30

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", InsecureRequestWarning)
                response = requests.get(
                    self.URL,
                    headers={
                        **self.header,
                        "accept": "application/rss+xml, application/xml, text/xml, */*",
                        "accept-language": "zh-CN,zh;q=0.9",
                    },
                    timeout=self.timeout,
                    verify=False,
                )
            if response.status_code != 200:
                return []

            items = ET.fromstring(response.content).findall(".//item")
        except (requests.RequestException, ET.ParseError, TypeError, ValueError):
            return []

        result = []
        seen_urls = set()
        for item in items:
            if len(result) >= self.LIMIT:
                break

            try:
                title = self.clean_text(item.findtext("title"), limit=255)
                url = str(item.findtext("link") or "").strip()
                if not title or not url:
                    continue

                url = urljoin(self.URL, url)
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                identifier = (
                    self.clean_text(item.findtext("guid"), limit=500)
                    or url
                )
                description = self.clean_text(
                    item.findtext("description"),
                    limit=500,
                )
                published_at = self._parse_rss_date(item.findtext("pubDate"))

                result.append({
                    "title": title,
                    "url": url,
                    "content": description or title,
                    "source": "secpulse",
                    "source_id": f"secpulse:{identifier}",
                    "source_published_at": (
                        published_at.isoformat() if published_at else None
                    ),
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    @staticmethod
    def _parse_rss_date(value):
        if not value:
            return None
        try:
            parsed = parsedate_to_datetime(str(value).strip())
        except (TypeError, ValueError, OverflowError):
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=datetime.timezone.utc)
        return parsed.astimezone(datetime.timezone.utc)

    def crawler_name(self):
        return "secpulse"
