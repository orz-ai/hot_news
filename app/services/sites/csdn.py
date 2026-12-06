import datetime

import requests

from .crawler import Crawler


class CsdnCrawler(Crawler):
    """CSDN blog ranking from the official web API."""

    URL = "https://blog.csdn.net/phoenix/web/blog/hot-rank"
    LIMIT = 20

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={"page": 0, "pageSize": self.LIMIT},
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "accept-language": "zh-CN,zh;q=0.9",
                    "origin": "https://blog.csdn.net",
                    "referer": "https://blog.csdn.net/rank/list",
                    "user-agent": (
                        "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/122.0 Mobile Safari/537.36"
                    ),
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
        except (requests.RequestException, ValueError, TypeError):
            return []

        if not isinstance(payload, dict) or str(payload.get("code")) != "200":
            return []

        articles = payload.get("data")
        if not isinstance(articles, list):
            return []

        result = []
        seen_ids = set()
        for article in articles:
            if len(result) >= self.LIMIT:
                break
            if not isinstance(article, dict):
                continue

            article_id = str(article.get("productId") or "").strip()
            title = self.clean_text(article.get("articleTitle"), limit=255)
            url = str(article.get("articleDetailUrl") or "").strip()
            if not article_id or not title or not url or article_id in seen_ids:
                continue
            seen_ids.add(article_id)

            author = self.clean_text(article.get("nickName"), limit=100)
            view_count = self.clean_text(article.get("viewCount"), limit=30)
            favor_count = self.clean_text(article.get("favorCount"), limit=30)
            content = " | ".join(
                part for part in (
                    f"作者: {author}" if author else "",
                    f"浏览: {view_count}" if view_count else "",
                    f"点赞: {favor_count}" if favor_count else "",
                )
                if part
            )

            try:
                score = max(0, int(float(article.get("hotRankScore") or 0)))
            except (TypeError, ValueError):
                score = 0

            result.append({
                "title": title,
                "url": url,
                "content": content or title,
                "source": "csdn",
                "source_id": f"csdn:{article_id}",
                "source_published_at": None,
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": score,
                "rank": len(result) + 1,
            })

        return result

    def crawler_name(self):
        return "csdn"
