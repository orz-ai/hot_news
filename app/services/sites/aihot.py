import datetime

import requests

from .crawler import Crawler


class AihotCrawler(Crawler):
    """AIHOT curated AI news from the official public API."""

    URL = "https://aihot.news/api/v1/items"
    LIMIT = 30

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={
                    "mode": "all",
                    "window": "24h",
                    "by": "timeline",
                    "limit": self.LIMIT,
                },
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "accept-encoding": "gzip",
                    "user-agent": "OrzNews/1.0",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            items = payload.get("items")
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        seen_ids = set()
        for item in items:
            if len(result) >= self.LIMIT:
                break
            if not isinstance(item, dict):
                continue

            item_id = self.clean_text(item.get("id"), limit=255)
            title = self.clean_text(item.get("title"), limit=255)
            if not item_id or not title or item_id in seen_ids:
                continue
            seen_ids.add(item_id)

            links = item.get("links")
            if not isinstance(links, dict):
                links = {}
            url = str(links.get("aihot") or links.get("original") or "").strip()
            if not url:
                continue

            source = item.get("source")
            if not isinstance(source, dict):
                source = {}
            source_name = self.clean_text(source.get("name"), limit=100)
            summary = self.clean_text(item.get("summary"), limit=500)
            content = " | ".join(
                part for part in (f"来源: {source_name}" if source_name else "", summary)
                if part
            )

            try:
                source_published_at = self.parse_datetime(item.get("publishedAt"))
            except (TypeError, ValueError, OSError):
                source_published_at = None

            try:
                score = max(0, int(float(item.get("score") or 0)))
            except (TypeError, ValueError):
                score = 0

            result.append({
                "title": title,
                "url": url,
                "content": content or title,
                "source": "aihot",
                "source_id": f"aihot:{item_id}",
                "source_published_at": (
                    source_published_at.isoformat() if source_published_at else None
                ),
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": score or 1000 - len(result),
                "rank": len(result) + 1,
            })

        return result

    def crawler_name(self):
        return "aihot"
