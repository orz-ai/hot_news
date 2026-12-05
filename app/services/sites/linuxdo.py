import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class LinuxDoCrawler(Crawler):
    """LinuxDo 每日热帖"""

    URL = "https://linux.do/top/daily.json"
    MIRROR_URL = "https://linuxdo.club/"
    TOPIC_PATTERN = re.compile(r"/t/topic/(\d+)")
    ISSUE_PATTERN = re.compile(r"/issues/(\d{4}-\d{2}-\d{2})/?")

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)
        result = self._fetch_official(current_time)
        if result:
            return result
        return self._fetch_mirror(current_time)

    def _fetch_official(self, current_time):
        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "application/json",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            topics = payload.get("topic_list", {}).get("topics", [])
            if not isinstance(topics, list):
                return []
        except (requests.RequestException, ValueError, AttributeError):
            return []

        result = []
        for item in topics:
            if not isinstance(item, dict):
                continue
            if item.get("archived") or item.get("pinned") or item.get("visible") is False:
                continue

            try:
                topic_id = item.get("id")
                title = self.clean_text(item.get("title") or item.get("fancy_title"), limit=255)
                if not title or topic_id is None:
                    continue

                published_at = self.parse_datetime(item.get("created_at"))
                score = int(item.get("like_count") or 0) + int(item.get("posts_count") or 0)
                result.append({
                    "title": title,
                    "url": f"https://linux.do/t/topic/{topic_id}",
                    "content": self.clean_text(item.get("excerpt"), limit=500) or title,
                    "source": "linuxdo",
                    "source_id": f"linuxdo:{topic_id}",
                    "source_published_at": published_at.isoformat() if published_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": score,
                    "rank": len(result) + 1,
                })
                if len(result) >= 30:
                    break
            except (TypeError, ValueError):
                continue

        return result

    def _fetch_mirror(self, current_time):
        headers = {
            **self.header,
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        try:
            response = requests.get(self.MIRROR_URL, headers=headers, timeout=self.timeout)
            if response.status_code != 200:
                return []

            home_soup = BeautifulSoup(response.text, "html.parser")
            issue_link = next(
                (
                    anchor.get("href")
                    for anchor in home_soup.find_all("a", href=True)
                    if self.ISSUE_PATTERN.search(anchor["href"])
                ),
                None,
            )
            if not issue_link:
                return []

            issue_url = urljoin(self.MIRROR_URL, issue_link)
            issue_response = requests.get(issue_url, headers=headers, timeout=self.timeout)
            if issue_response.status_code != 200:
                return []

            issue_soup = BeautifulSoup(issue_response.text, "html.parser")
            entries = issue_soup.select("main section ul.entries > li")
        except requests.RequestException:
            return []

        result = []
        for item in entries:
            if len(result) >= 30:
                break

            anchor = item.select_one("a.title[href]")
            if not anchor:
                continue

            url = urljoin(issue_url, anchor["href"])
            topic_match = self.TOPIC_PATTERN.search(url)
            if not topic_match:
                continue

            title = self.clean_text(anchor.get_text(" ", strip=True), limit=255)
            title = title.removesuffix("↗").rstrip()
            if not title:
                continue

            description = item.select_one("p.desc")
            content = self.clean_text(
                description.get_text(" ", strip=True) if description else title,
                limit=500,
            )
            heat = item.select_one(".entry-meta .heat")
            heat_numbers = [
                int(value)
                for value in re.findall(r"\d+", heat.get_text(" ", strip=True) if heat else "")
            ]

            result.append({
                "title": title,
                "url": url,
                "content": content or title,
                "source": "linuxdo",
                "source_id": f"linuxdo:{topic_match.group(1)}",
                "source_published_at": None,
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": sum(heat_numbers[:2]),
                "rank": len(result) + 1,
            })

        return result

    def crawler_name(self):
        return "linuxdo"
