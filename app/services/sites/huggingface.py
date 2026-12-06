import datetime

import requests

from .crawler import Crawler


class HuggingFaceCrawler(Crawler):
    """Hugging Face trending models."""

    URL = "https://huggingface.co/api/models"

    def fetch(self, date_str):
        current_time = datetime.datetime.now(datetime.timezone.utc)

        try:
            response = requests.get(
                self.URL,
                params={
                    "sort": "trendingScore",
                    "direction": "-1",
                    "limit": 30,
                },
                headers={
                    **self.header,
                    "accept": "application/json, text/plain, */*",
                },
                timeout=self.timeout,
            )
            if response.status_code != 200:
                return []

            models = response.json()
            if not isinstance(models, list):
                return []
        except (requests.RequestException, ValueError):
            return []

        result = []
        seen_ids = set()
        for item in models:
            try:
                model_id = self.clean_text(item.get("id"), limit=255)
                if not model_id or model_id in seen_ids:
                    continue
                seen_ids.add(model_id)

                details = []
                pipeline_tag = self.clean_text(item.get("pipeline_tag"), limit=100)
                if pipeline_tag:
                    details.append(f"任务: {pipeline_tag}")
                if item.get("trendingScore") is not None:
                    details.append(f"趋势分: {item['trendingScore']}")
                if item.get("downloads") is not None:
                    details.append(f"下载量: {item['downloads']}")
                if item.get("likes") is not None:
                    details.append(f"点赞: {item['likes']}")

                created_at = self.parse_datetime(item.get("createdAt"))
                trending_score = item.get("trendingScore") or 0
                result.append({
                    "title": model_id,
                    "url": f"https://huggingface.co/{model_id}",
                    "content": " | ".join(details) or model_id,
                    "source": "huggingface",
                    "source_id": f"huggingface:{model_id}",
                    "source_published_at": created_at.isoformat() if created_at else None,
                    "publish_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "score": int(float(trending_score)),
                    "rank": len(result) + 1,
                })
                if len(result) >= 30:
                    break
            except (TypeError, ValueError):
                continue

        return result

    def crawler_name(self):
        return "huggingface"
