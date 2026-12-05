import datetime

import requests

from .crawler import Crawler


class DevToCrawler(Crawler):
    """DEV Community"""

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                "https://dev.to/api/articles",
                params={"top": 7, "per_page": 30},
                headers={
                    **self.header,
                    "accept": "application/json",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            articles = response.json()
            if not isinstance(articles, list):
                return []
        except (requests.RequestException, ValueError):
            return []

        result = []
        for index, item in enumerate(articles[:30], 1):
            try:
                title = self.clean_text(item.get("title"), limit=255)
                article_id = item.get("id")
                url = str(item.get("url") or "").strip()
                if not title or not url:
                    continue

                description = self.clean_text(item.get("description"), limit=500)
                tags = item.get("tag_list") or []
                if isinstance(tags, str):
                    tags = [tags]
                tag_text = ", ".join(str(tag) for tag in tags[:5])
                if tag_text:
                    description = f"{description} | Tags: {tag_text}".strip(" |")

                reactions = int(item.get("public_reactions_count") or 0)
                comments = int(item.get("comments_count") or 0)
                published_at = self.parse_datetime(item.get("published_timestamp"))
                result.append({
                    "title": title,
                    "url": url,
                    "content": description or title,
                    "source": "devto",
                    "source_id": f"devto:{article_id}" if article_id else None,
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": reactions + comments,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "devto"
