import datetime
import re
import time
from urllib.parse import urljoin

import requests

from .crawler import Crawler


class JinseCrawler(Crawler):
    """金色财经热搜"""

    WEB_URL = "https://www.jinse.com.cn"
    HOT_URL = "https://newapi.jinse.com.cn/noah/v1/hot-search"
    LIVE_ID_PATTERN = re.compile(r"/lives/(\d+)")

    def fetch(self, date_str):
        payload = self._request_hot_search()
        if not isinstance(payload, dict) or payload.get("status_code") != 0:
            return []

        current_time = datetime.datetime.now(datetime.timezone.utc)
        result = []
        for item in payload.get("data", [])[:30]:
            if not isinstance(item, dict):
                continue

            title = self.clean_text(item.get("title"), limit=255)
            if not title:
                continue

            url = self._normalize_url(item.get("jump_url"))
            live_match = self.LIVE_ID_PATTERN.search(url)
            result.append({
                "title": title,
                "url": url,
                "content": title,
                "source": "jinse",
                "source_id": (
                    f"jinse:hot:{live_match.group(1)}"
                    if live_match
                    else f"jinse:hot:{len(result) + 1}"
                ),
                "source_published_at": None,
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": 1000 - len(result),
                "rank": len(result) + 1,
            })
        return result

    def _request_hot_search(self):
        headers = {
            **self.header,
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
            "cache-control": "no-cache",
            "pragma": "no-cache",
            "referer": f"{self.WEB_URL}/",
            "origin": self.WEB_URL,
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "user-agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/134.0.0.0 Safari/537.36"
            ),
        }
        params = {"_": int(time.time() * 1000)}

        for attempt in range(2):
            try:
                response = requests.get(
                    self.HOT_URL,
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                )
                if response.status_code == 429 and attempt == 0:
                    time.sleep(1.5)
                    continue
                if response.status_code != 200:
                    return None
                return response.json()
            except (requests.RequestException, ValueError):
                if attempt == 0:
                    time.sleep(0.8)
        return None

    @classmethod
    def _normalize_url(cls, value):
        url = str(value or "").strip()
        if not url:
            return f"{cls.WEB_URL}/"
        if url.startswith("//"):
            url = f"https:{url}"
        elif url.startswith("/"):
            url = urljoin(f"{cls.WEB_URL}/", url)
        return url.replace("//lives/", "/lives/")

    def crawler_name(self):
        return "jinse"
