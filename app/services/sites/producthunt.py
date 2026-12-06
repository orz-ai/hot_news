import datetime
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import requests

from .crawler import Crawler


class ProductHuntCrawler(Crawler):
    """Product Hunt products from the official Atom feed."""

    URL = "https://www.producthunt.com/feed"
    ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "application/atom+xml, application/xml, text/xml, */*",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            entries = ET.fromstring(response.content).findall(
                "atom:entry",
                self.ATOM_NS,
            )
        except (requests.RequestException, ET.ParseError, TypeError, ValueError):
            return []

        products = []
        seen_urls = set()
        for entry in entries:
            try:
                title = self.clean_text(
                    entry.findtext("atom:title", default="", namespaces=self.ATOM_NS),
                    limit=255,
                )
                link_element = entry.find("atom:link", self.ATOM_NS)
                url = str(link_element.get("href") if link_element is not None else "").strip()
                if not title or not url or url in seen_urls:
                    continue

                path = urlsplit(url).path.strip("/")
                if not path.startswith("products/"):
                    continue
                seen_urls.add(url)

                description = self.clean_text(
                    entry.findtext("atom:content", default="", namespaces=self.ATOM_NS),
                    limit=500,
                )
                published_at = self.parse_datetime(
                    entry.findtext("atom:published", default="", namespaces=self.ATOM_NS)
                )

                products.append({
                    "title": title,
                    "url": url,
                    "content": description or title,
                    "source_id": f"producthunt:{path}",
                    "published_at": published_at,
                })
            except (TypeError, ValueError, AttributeError):
                continue

        no_date = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
        products.sort(
            key=lambda product: product["published_at"] or no_date,
            reverse=True,
        )

        result = []
        for product in products[:30]:
            published_at = product["published_at"]
            result.append({
                "title": product["title"],
                "url": product["url"],
                "content": product["content"],
                "source": "producthunt",
                "source_id": product["source_id"],
                "source_published_at": published_at.isoformat() if published_at else None,
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": max(1, 1000 - len(result)),
                "rank": len(result) + 1,
            })

        return result

    def crawler_name(self):
        return "producthunt"
