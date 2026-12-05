import datetime
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import requests

from .crawler import Crawler


class SolidotCrawler(Crawler):
    """Solidot RSS"""

    URL = "https://www.solidot.org/index.rss"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            root = ET.fromstring(response.content)
            entries = [
                element for element in root.iter()
                if self._local_name(element.tag) in ("item", "entry")
            ]
        except (requests.RequestException, ET.ParseError):
            return []

        result = []
        for index, entry in enumerate(entries[:30], 1):
            try:
                title = self.clean_text(self._child_text(entry, "title"), limit=255)
                link = self._link(entry)
                if not title or not link:
                    continue

                description = self.clean_text(
                    self._child_text(entry, "description") or self._child_text(entry, "summary"),
                    limit=500,
                )
                identifier = (
                    self._child_text(entry, "guid")
                    or self._child_text(entry, "id")
                    or link
                )
                published_at = self._published_at(entry)

                result.append({
                    "title": title,
                    "url": link,
                    "content": description or title,
                    "source": "solidot",
                    "source_id": f"solidot:{identifier}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": 0,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    @staticmethod
    def _local_name(tag):
        return str(tag).rsplit("}", 1)[-1].lower()

    def _child_text(self, entry, name):
        for child in entry:
            if self._local_name(child.tag) == name:
                return "".join(child.itertext()).strip()
        return ""

    def _link(self, entry):
        for child in entry:
            if self._local_name(child.tag) != "link":
                continue
            value = child.get("href") or "".join(child.itertext()).strip()
            if value:
                return urljoin("https://www.solidot.org/", value)
        return ""

    def _published_at(self, entry):
        value = self._child_text(entry, "pubdate") or self._child_text(entry, "published")
        if not value:
            return None
        try:
            parsed = parsedate_to_datetime(value)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=datetime.timezone.utc)
            return parsed.astimezone(datetime.timezone.utc)
        except (TypeError, ValueError, OverflowError):
            return None

    def crawler_name(self):
        return "solidot"
