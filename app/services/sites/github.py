import datetime
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .crawler import Crawler


class GithubCrawler(Crawler):
    URL = "https://github.com/trending?since=daily"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                headers={
                    **self.header,
                    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "accept-language": "en-US,en;q=0.9",
                    "referer": "https://github.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            soup = BeautifulSoup(response.text, "html.parser")
            rows = soup.select("article.Box-row")
        except requests.RequestException:
            return []

        result = []
        for index, row in enumerate(rows, 1):
            repo_link = row.select_one("h2 a")
            if not repo_link:
                continue

            repository = self.clean_text(repo_link.get_text(" ", strip=True), limit=255)
            repository = re.sub(r"\s*/\s*", "/", repository)
            href = str(repo_link.get("href") or "").strip()
            if not repository or not href:
                continue

            description_node = row.select_one("p")
            language_node = row.select_one("[itemprop=programmingLanguage]")
            growth_node = row.select_one(".float-sm-right")
            stars_node = row.select_one('a[href$="/stargazers"]')

            description = self.clean_text(
                description_node.get_text(" ", strip=True) if description_node else "",
                limit=500,
            )
            language = self.clean_text(
                language_node.get_text(" ", strip=True) if language_node else ""
            )
            daily_growth = self.clean_text(
                growth_node.get_text(" ", strip=True) if growth_node else ""
            )
            total_stars = self.clean_text(
                stars_node.get_text(" ", strip=True) if stars_node else ""
            )

            growth_match = re.search(r"[\d,]+", daily_growth)
            growth = int(growth_match.group(0).replace(",", "")) if growth_match else 0
            details = [value for value in (description, f"语言: {language}" if language else "",
                                           f"今日新增: {daily_growth}" if daily_growth else "",
                                           f"总 Star: {total_stars}" if total_stars else "") if value]

            result.append({
                "title": repository,
                "url": urljoin("https://github.com/", href),
                "content": " | ".join(details) or repository,
                "source": self.crawler_name(),
                "source_id": f"github:{repository}",
                "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "score": growth,
                "rank": index,
            })

        return result

    def crawler_name(self):
        return "github"
