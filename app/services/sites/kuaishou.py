import datetime
import json
import re
from urllib.parse import quote

import requests

from .crawler import Crawler


class KuaishouCrawler(Crawler):
    """快手热榜"""

    URL = "https://www.kuaishou.com/?isHome=1"
    APOLLO_MARKER = re.compile(r"window\.__APOLLO_STATE__\s*=\s*")
    APOLLO_END_MARKERS = (";(function(", "</script>")
    ROOT_KEYS = (
        '$ROOT_QUERY.visionHotRank({"page":"home"})',
        '$ROOT_QUERY.visionHotRank({"page":"home","platform":"web"})',
    )

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            session = requests.Session()
            session.headers.update({
                **self.header,
                "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                "user-agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
                ),
            })
            response = session.get(self.URL, timeout=self.timeout)
            if response.status_code != 200:
                return []

            default_client = self._parse_default_client(response.text)
            root = next(
                (default_client.get(key) for key in self.ROOT_KEYS
                 if isinstance(default_client.get(key), dict)),
                None,
            )
            if not root:
                return []
            items = root.get("items", [])
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, TypeError):
            return []

        result = []
        for item in items:
            if len(result) >= 30:
                break
            try:
                item_id = item.get("id") if isinstance(item, dict) else None
                detail = default_client.get(item_id) if item_id else None
                if not isinstance(detail, dict) or detail.get("tagType") == "置顶":
                    continue

                title = self.clean_text(detail.get("name"), limit=255)
                if not title:
                    continue

                photo_ids = detail.get("photoIds") or {}
                videos = photo_ids.get("json") if isinstance(photo_ids, dict) else []
                videos = videos if isinstance(videos, list) else []
                if videos:
                    url = f"https://www.kuaishou.com/short-video/{videos[0]}"
                    source_id = str(videos[0])
                else:
                    url = f"https://www.kuaishou.com/search/video?searchKey={quote(title)}"
                    source_id = str(detail.get("id") or title)

                hot_value = self.clean_text(detail.get("hotValue"))
                result.append({
                    "title": title,
                    "url": url,
                    "content": hot_value or title,
                    "source": "kuaishou",
                    "source_id": f"kuaishou:{source_id}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": hot_value or 1000 - len(result),
                    "rank": len(result) + 1,
                })
            except (TypeError, ValueError):
                continue

        return result

    def _parse_default_client(self, html):
        match = self.APOLLO_MARKER.search(html)
        if not match:
            return {}

        remainder = html[match.end():]
        end_positions = [
            position
            for marker in self.APOLLO_END_MARKERS
            if (position := remainder.find(marker)) >= 0
        ]
        if not end_positions:
            return {}

        raw_state = remainder[:min(end_positions)].strip().rstrip(";")
        try:
            apollo_state, _ = json.JSONDecoder().raw_decode(raw_state)
        except ValueError:
            last_brace = raw_state.rfind("}")
            if last_brace < 0:
                return {}
            apollo_state = json.loads(raw_state[:last_brace + 1])

        default_client = apollo_state.get("defaultClient") if isinstance(apollo_state, dict) else None
        return default_client if isinstance(default_client, dict) else {}

    def crawler_name(self):
        return "kuaishou"
