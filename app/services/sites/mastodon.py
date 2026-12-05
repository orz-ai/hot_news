import datetime

import requests

from .crawler import Crawler


class MastodonCrawler(Crawler):
    """Mastodon trending posts"""

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                "https://mastodon.social/api/v1/trends/statuses",
                params={"limit": 20},
                headers={
                    **self.header,
                    "accept": "application/json",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            statuses = response.json()
            if not isinstance(statuses, list):
                return []
        except (requests.RequestException, ValueError):
            return []

        result = []
        for index, item in enumerate(statuses[:20], 1):
            try:
                status = item.get("reblog") or item
                content = self.clean_text(status.get("content"), limit=500)
                spoiler = self.clean_text(status.get("spoiler_text"), limit=120)
                title = self.clean_text(f"{spoiler} {content}", limit=120)
                url = str(status.get("url") or item.get("url") or "").strip()
                if not title or not url:
                    continue

                account = status.get("account") or {}
                account_name = account.get("acct") or account.get("username") or ""
                if account_name:
                    content = f"{content} | @{account_name}".strip(" |")

                published_at = self.parse_datetime(status.get("created_at"))
                score = sum(int(status.get(key) or 0) for key in (
                    "replies_count", "reblogs_count", "favourites_count"
                ))
                status_id = item.get("id") or status.get("id")
                result.append({
                    "title": title,
                    "url": url,
                    "content": content or title,
                    "source": "mastodon",
                    "source_id": f"mastodon:{status_id}" if status_id else None,
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": score,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "mastodon"
