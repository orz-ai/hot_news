import datetime

import requests

from .crawler import Crawler


class QQMusicCrawler(Crawler):
    """QQ Music hot songs chart."""

    URL = (
        "https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg"
        "?topid=26&format=json&inCharset=utf8&outCharset=utf-8"
        "&notice=0&platform=yqq.json&needNewCode=0"
    )

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://y.qq.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            songs = response.json().get("songlist", [])
            if not isinstance(songs, list):
                return []
        except (requests.RequestException, ValueError, AttributeError):
            return []

        result = []
        seen_ids = set()
        for item in songs:
            try:
                data = item.get("data") or {}
                song_mid = str(data.get("songmid") or "").strip()
                title = self.clean_text(data.get("songname"), limit=255)
                if not title or not song_mid or song_mid in seen_ids:
                    continue
                seen_ids.add(song_mid)

                singers = data.get("singer") or []
                singer_names = [
                    self.clean_text(singer.get("name"), limit=100)
                    for singer in singers
                    if isinstance(singer, dict) and singer.get("name")
                ]
                singer_text = "、".join(name for name in singer_names if name)
                description = " | ".join(part for part in [
                    f"歌手: {singer_text}" if singer_text else "",
                    f"QQ音乐热歌榜第{len(result) + 1}名",
                ] if part)

                result.append({
                    "title": title,
                    "url": f"https://y.qq.com/n/ryqq/songDetail/{song_mid}",
                    "content": description or title,
                    "source": "qqmusic",
                    "source_id": f"qqmusic:{song_mid}",
                    "source_published_at": None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": max(1, 1000 - len(result)),
                    "rank": len(result) + 1,
                })
                if len(result) >= 30:
                    break
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "qqmusic"
