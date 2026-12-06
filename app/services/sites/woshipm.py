import datetime

import requests

from .crawler import Crawler


class WoshipmCrawler(Crawler):
    """Woshipm daily article ranking from the official web API."""

    URL = "https://www.woshipm.com/api2/app/article/popular/daily"
    LIMIT = 30

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://www.woshipm.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []
            payload = response.json()
        except (requests.RequestException, ValueError, TypeError):
            return []

        if not isinstance(payload, dict) or str(payload.get("CODE")) != "200":
            return []

        articles = payload.get("RESULT")
        if not isinstance(articles, list):
            return []

        result = []
        seen_ids = set()
        for article in articles:
            if len(result) >= self.LIMIT:
                break
            if not isinstance(article, dict):
                continue

            data = article.get("data")
            if not isinstance(data, dict):
                continue

            article_id = str(data.get("id") or "").strip()
            title = self.clean_text(data.get("articleTitle"), limit=255)
            if not article_id or not title or article_id in seen_ids:
                continue
            seen_ids.add(article_id)

            try:
                source_published_at = self.parse_datetime(data.get("publishTime"))
            except (TypeError, ValueError, OSError):
                source_published_at = None

            score_value = article.get("trueScores", article.get("scores", 0))
            try:
                score = max(0, int(float(score_value)))
            except (TypeError, ValueError):
                score = 0

            result.append({
                "title": title,
                "url": f"https://www.woshipm.com/?p={article_id}",
                "content": self.clean_text(data.get("articleSummary"), limit=500),
                "source": "woshipm",
                "source_id": f"woshipm:{article_id}",
                "source_published_at": (
                    source_published_at.isoformat() if source_published_at else None
                ),
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": score,
                "rank": len(result) + 1,
            })

        return result

    def crawler_name(self):
        return "woshipm"
