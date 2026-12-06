import datetime

import requests

from .crawler import Crawler


class SteamCrawler(Crawler):
    """Steam top sellers."""

    URL = "https://store.steampowered.com/api/featuredcategories"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={"cc": "cn", "l": "schinese"},
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                    "referer": "https://store.steampowered.com/",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            payload = response.json()
            items = (payload.get("top_sellers") or {}).get("items", [])
            if not isinstance(items, list):
                return []
        except (requests.RequestException, ValueError, AttributeError):
            return []

        result = []
        seen_ids = set()
        for item in items:
            try:
                app_id = str(item.get("id") or "").strip()
                title = self.clean_text(item.get("name"), limit=255)
                if not title or not app_id or app_id in seen_ids:
                    continue
                seen_ids.add(app_id)

                details = []
                final_price = item.get("final_price")
                if item.get("discounted") and item.get("original_price") is not None:
                    details.append(f"原价 {self._format_price(item.get('original_price'))}")
                if item.get("discount_percent"):
                    details.append(f"折扣 {int(item['discount_percent'])}%")
                if final_price is not None:
                    details.append(f"现价 {self._format_price(final_price)}")

                result.append({
                    "title": title,
                    "url": f"https://store.steampowered.com/app/{app_id}/",
                    "content": " | ".join(details) or title,
                    "source": "steam",
                    "source_id": f"steam:{app_id}",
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

    @staticmethod
    def _format_price(value):
        try:
            price = float(value)
        except (TypeError, ValueError):
            return "未知"
        if price <= 0:
            return "免费"
        return f"¥{price / 100:.2f}"

    def crawler_name(self):
        return "steam"
