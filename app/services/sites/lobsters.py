import datetime

import requests

from .crawler import Crawler


class LobstersCrawler(Crawler):
    """Lobsters"""

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                "https://lobste.rs/hottest.json",
                headers={
                    **self.header,
                    "accept": "application/json",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            stories = response.json()
            if not isinstance(stories, list):
                return []
        except (requests.RequestException, ValueError):
            return []

        result = []
        for index, item in enumerate(stories[:30], 1):
            try:
                title = self.clean_text(item.get("title"), limit=255)
                short_id = item.get("short_id")
                url = str(item.get("url") or item.get("comments_url") or "").strip()
                if not url and short_id:
                    url = f"https://lobste.rs/s/{short_id}"
                if not title or not url:
                    continue
                if url.startswith("/"):
                    url = "https://lobste.rs" + url

                description = self.clean_text(item.get("description_plain"), limit=500)
                submitter = item.get("submitter_user") or ""
                if isinstance(submitter, dict):
                    submitter = submitter.get("username") or ""
                tags = item.get("tags") or []
                metadata = []
                if submitter:
                    metadata.append(f"by {submitter}")
                if tags:
                    metadata.append(", ".join(str(tag) for tag in tags[:5]))
                content = description
                if metadata:
                    content = f"{description} | {' | '.join(metadata)}".strip(" |")

                published_at = self.parse_datetime(item.get("created_at"))
                result.append({
                    "title": title,
                    "url": url,
                    "content": content or title,
                    "source": "lobsters",
                    "source_id": f"lobsters:{short_id}" if short_id else None,
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": int(item.get("score") or 0),
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "lobsters"
