import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class IthomeCrawler(Crawler):
    """IT之家热榜"""

    URL = "https://m.ithome.com/rankm/"
    CHINA_TIMEZONE = datetime.timezone(datetime.timedelta(hours=8))

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "referer": "https://www.ithome.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.text, "html.parser")
            entries = soup.select(".rank-box .placeholder")
        except requests.RequestException:
            return []

        result = []
        for index, entry in enumerate(entries[:30], 1):
            try:
                anchor = entry.select_one("a")
                if not anchor:
                    continue

                href = str(anchor.get("href") or "").strip()
                match = re.search(r"/(?:html|live)/(\d+)\.htm", href)
                item_id = match.group(1) if match else None
                if item_id:
                    url = f"https://www.ithome.com/0/{item_id[:3]}/{item_id[3:]}.htm"
                else:
                    url = urljoin("https://www.ithome.com/", href)

                title = self.clean_text(entry.select_one(".plc-title").get_text(" ", strip=True), limit=255)
                if not title or not url:
                    continue

                time_text = self.clean_text(
                    entry.select_one(".post-time").get_text(" ", strip=True)
                    if entry.select_one(".post-time")
                    else ""
                )
                published_at = self._parse_time(time_text)

                score_text = self.clean_text(
                    entry.select_one(".review-num").get_text(" ", strip=True)
                    if entry.select_one(".review-num")
                    else ""
                )
                score_digits = re.sub(r"\D", "", score_text)
                score = int(score_digits) if score_digits else 0

                result.append({
                    "title": title,
                    "url": url,
                    "content": title,
                    "source": "ithome",
                    "source_id": f"ithome:{item_id or url}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": score,
                    "rank": index,
                })
            except (TypeError, ValueError):
                continue

        return result

    def _parse_time(self, value):
        if not value:
            return None

        normalized = value.replace("/", "-").strip()
        for pattern in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%m-%d %H:%M"):
            try:
                parsed = datetime.datetime.strptime(normalized, pattern)
                if pattern == "%m-%d %H:%M":
                    parsed = parsed.replace(year=datetime.datetime.now().year)
                return parsed.replace(tzinfo=self.CHINA_TIMEZONE).astimezone(datetime.timezone.utc)
            except ValueError:
                continue
        return None

    def crawler_name(self):
        return "ithome"
