<div align="center">

<pre>
  _   _  ___ _____   _   _ _______        ______
 | | | |/ _ \_   _| | \ | | ____\ \      / / ___|
 | |_| | | | || |   |  \| |  _|  \ \ /\ / /\___ \
 |  _  | |_| || |   | |\  | |___  \ V  V /  ___) |
 |_| |_|\___/ |_|   |_| \_|_____|  \_/\_/  |____/
</pre>

**Trending stories from across the web, in one place.**

[![Stars](https://img.shields.io/github/stars/orz-ai/hot_news?style=flat-square&label=stars&color=f97316)](https://github.com/orz-ai/hot_news/stargazers) [![Last commit](https://img.shields.io/github/last-commit/orz-ai/hot_news?style=flat-square&label=last%20commit&color=fb7185)](https://github.com/orz-ai/hot_news/commits/main) [![API](https://img.shields.io/badge/API-FastAPI-0f766e?style=flat-square)](https://news.orz.ai/api/v1/docs) [![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-7c3aed?style=flat-square)](https://news.orz.ai/mcp) [![Deploy](https://img.shields.io/badge/deploy-Docker-2563eb?style=flat-square)](#docker-deployment)

[简体中文](README.md) / [English](README_EN.md)

[Live site](https://news.orz.ai/) · [API docs](https://news.orz.ai/api/v1/docs) · [Frontend](https://github.com/orz-ai/hot_news_front)

[Quick start](#quick-start) · [MCP server](#mcp-server) · [Docker deployment](#docker-deployment) · [Platforms](#supported-platforms)

</div>

---

Hot News brings together trending stories from news, social, technology, finance, and developer communities through a REST API and read-only MCP tools. The default crawler interval is 30 minutes; freshness depends on each source and crawl result.

## At a glance

| | |
| --- | --- |
| **[01] Multi-platform feeds**<br>Fetch headlines and links from 68 registered platforms. | **[02] REST API**<br>Query by platform, date, or keyword, including batch requests. |
| **[03] MCP integration**<br>Connect compatible clients over Streamable HTTP. | **[04] Analysis**<br>Access generated cross-platform analysis and optional AI summaries. |

```text
  SOURCES  -->  CRAWLER  -->  MYSQL / REDIS
                                  |
                           REST API / MCP
                                  |
                        FRONTEND / CLIENTS
```

## Quick start

Request the Baidu hot list:

```sh
curl 'https://news.orz.ai/api/v1/dailynews/?platform=baidu'
```

Add `date=YYYY-MM-DD` to request a date; without it the service uses the current UTC date. See the [interactive API docs](https://news.orz.ai/api/v1/docs) for the complete endpoint reference.

## MCP server

Connect an MCP client using Streamable HTTP:

```json
{
  "mcpServers": {
    "orz-news": { "url": "https://news.orz.ai/mcp" }
  }
}
```

Client configuration varies. The server exposes these read-only tools:

| Tool | Purpose |
| --- | --- |
| `list_platforms` | List supported platform codes |
| `get_hot_news` | Get a platform's hot list |
| `search_hot_news` | Search headlines by keyword |
| `get_cross_platform_topics` | Read generated cross-platform analysis |
| `get_hot_summary` | Read saved AI summaries |

Dates default to UTC. Historical results contain the last successful crawl for that date, not every item seen during the day. Missing analysis and summaries return no result; MCP queries do not trigger crawls or model calls.

For self-hosting, proxy `/mcp` to the backend while preserving the path and `Host`. Set `MCP_AUTH_TOKEN` to require a Bearer token; without it the endpoint allows anonymous access. Configure `MCP_ALLOWED_HOSTS` and `MCP_ALLOWED_ORIGINS` for your deployment. The Docker Compose variable is `HOTNEWS_MCP_AUTH_TOKEN`.

## Supported Platforms

We currently support trending content from the following platforms:

<details>
<summary>View all platforms and codes</summary>

| Serial No. | Platform Name    | Platform Code | Content Type                                 | Status |
| ---------- | ---------------- | ------------- | -------------------------------------------  | --- |
| 1          | Baidu Hot Search | baidu         | Social trends, entertainment, events         | ✅ |
| 2          | Sspai            | shaoshupai    | Tech, digital, lifestyle                     | ✅ |
| 3          | Weibo Hot Search | weibo         | Social media trends, entertainment, events   | ✅ |
| 4          | Zhihu Hot List   | zhihu         | Q&A, in-depth content, social topics         | ✅ |
| 5          | 36Kr             | 36kr          | Tech startups, business news                 | ✅ |
| 6          | 52Pojie Forum    | 52pojie       | Technology, software, security               | ✅ |
| 7          | Bilibili         | bilibili      | Videos, anime, gaming, lifestyle             | ✅ |
| 8          | Douban           | douban        | Books, movies, music, culture                | ✅ |
| 9          | Hupu             | hupu          | Sports, gaming, digital                      | ✅ |
| 10         | Baidu Tieba      | tieba         | Interest communities, topic discussions      | ✅ |
| 11         | Juejin           | juejin        | Programming, technical articles              | ✅ |
| 12         | Douyin           | douyin        | Short video trends, entertainment            | ✅ |
| 13         | V2EX             | v2ex          | Technology, programming, creativity          | ✅ |
| 14         | Toutiao          | jinritoutiao  | News, trending events                        | ✅ |
| 15         | Tencent News     | tenxunwang    | General news, entertainment, technology      | ✅ |
| 16         | Stack Overflow   | stackoverflow | Programming Q&A, technical discussions       | ✅ |
| 17         | GitHub Trending  | github        | Open source projects, programming languages  | ✅ |
| 18         | Hacker News      | hackernews    | Tech news, startups, programming             | ✅ |
| 19         | Sina Finance     | sina_finance  | Financial news, stock market information     | ✅ |
| 20         | East Money       | eastmoney     | Financial information, investment services   | ✅ |
| 21         | Xueqiu           | xueqiu        | Stock investment, financial community        | ✅ |
| 22         | Cailianpress     | cls           | Financial news, market updates               | ✅ |
| 23         | DEV Community    | devto         | Technical articles, programming              | ✅ |
| 24         | Lobsters         | lobsters      | Technology news, developer discussions       | ✅ |
| 25         | Mastodon Trends  | mastodon      | Social trends, fediverse discussions         | ✅ |
| 26         | Jinse Finance    | jinse         | Financial news, market updates               | ✅ |
| 27         | IT之家            | ithome        | Technology and digital news                  | ✅ |
| 28         | The Paper        | thepaper      | News and social trends                       | ✅ |
| 29         | Jin10            | jin10         | Financial flash news, market updates         | ✅ |
| 30         | WallstreetCN     | wallstreetcn  | Financial news, market analysis              | ✅ |
| 31         | Solidot          | solidot       | Technology news, open-source community       | ✅ |
| 32         | LinuxDo          | linuxdo       | Technology discussions, programming          | ✅ |
| 33         | HelloGitHub      | hellogithub   | Open-source projects, programming            | ✅ |
| 34         | NowCoder         | nowcoder      | Programming Q&A, technology discussions      | ✅ |
| 35         | Sina Hot List    | sina          | News, social trends, events                  | ✅ |
| 36         | NetEase News     | netease       | News, trending events, entertainment         | ✅ |
| 37         | Kuaishou         | kuaishou      | Short-video trends, entertainment            | ✅ |
| 38         | Guokr            | guokr         | Science, technology, in-depth content        | ✅ |
| 39         | ifeng News       | ifeng         | News and trending events                     | ✅ |
| 40         | CCTV News        | cctv          | News and trending events                     | ✅ |
| 41         | Sohu News        | sohu          | News, entertainment, sports                  | ✅ |
| 42         | People's Daily   | people        | News and trending events                     | ✅ |
| 43         | Xinhua News      | xinhua        | News and trending events                     | ✅ |
| 44         | 21st Century     | 21jingji      | Business news and market updates             | ✅ |
| 45         | China News       | chinanews     | News and trending events                     | ✅ |
| 46         | Yicai            | yicai         | Business and financial news                  | ✅ |
| 47         | Huxiu            | huxiu         | Business, technology and culture             | ✅ |
| 48         | ifanr            | ifanr         | Technology, digital products and lifestyle   | ✅ |
| 49         | Jiemian News     | jiemian       | Business and general news                    | ✅ |
| 50         | BBC Chinese      | bbc_zh        | International news and trending events       | ✅ |
| 51         | SMZDM            | smzdm         | Deals, lifestyle and digital product trends  | ✅ |
| 52         | QQ Music         | qqmusic       | Music and entertainment                      | ✅ |
| 53         | Steam            | steam         | Gaming                                       | ✅ |
| 54         | TapTap           | taptap        | Gaming                                       | ✅ |
| 55         | iQIYI            | iqiyi         | Video and entertainment                      | ✅ |
| 56         | Product Hunt     | producthunt   | Startups and technology                      | ✅ |
| 57         | Hugging Face     | huggingface   | AI models, open source and tech news         | ✅ |
| 58         | Woshipm          | woshipm       | Product management, operations and business  | ✅ |
| 59         | Autohome Featured | autohome     | Automotive forum posts, buying and ownership  | ✅ |
| 60         | Dongchedi Rankings | dongchedi   | Automotive news, models and industry trends  | ✅ |
| 61         | AIHOT            | aihot         | AI models, products, industry, papers and opinions  | ✅ |
| 62         | CSDN Blog Rankings | csdn        | Technical articles and developer blogs        | ✅ |
| 63         | OSChina News     | oschina      | Open-source news, software releases and developer updates  | ✅ |
| 64         | Xianzhi Community | xianzhi     | Cybersecurity research, vulnerability analysis and security insights  | ✅ |
| 65         | Anquanke          | anquanke    | Security news, research and industry updates  | ✅ |
| 66         | FreeBuf           | freebuf     | Cybersecurity news, research and community updates  | ✅ |
| 67         | Security Pulse    | secpulse    | Security research, threat intelligence and community insights  | ✅ |
| 68         | Bing Trending      | bing        | Stories, trends and general news from the Bing homepage  | ✅ |

</details>

## Usage

- **Method**: `GET`
- **Parameters**:
  - `platform`: Specify the platform. Supported platforms are:
	  - [x] baidu
	  - [x] shaoshupai
      - [x] ....


- **Example Request**:
  ```shell
  GET https://news.orz.ai/api/v1/dailynews/?platform=baidu
  ```

- **Example Response**:
  ```json
  {
    "status": "200",
    "data": [
      {
        "title": "32岁'母单'女孩：6年相亲百人",
        "url": "https://www.baidu.com/s?word=32%E5%B2%81%E2%80%9C%E6%AF%8D%E5%8D%95%E2%80%9D%E5%A5%B3%E5%AD%A9%EF%BC%9A6%E5%B9%B4%E7%9B%B8%E4%BA%B2%E7%99%BE%E4%BA%BA&sa=fyb_news",
        "score": "4955232",
        "desc": ""
      },
      {
        "title": "女高中生被父母退学：打工卖包子",
        "url": "https://www.baidu.com/s?word=%E5%A5%B3%E9%AB%98%E4%B8%AD%E7%94%9F%E8%A2%AB%E7%88%B6%E6%AF%8D%E9%80%80%E5%AD%A6%EF%BC%9A%E6%89%93%E5%B7%A5%E5%8D%96%E5%8C%85%E5%AD%90&sa=fyb_news",
        "score": "100000",
        "desc": "近日，一名高二女生被父母强制辍学去广东打工卖包子，引发热议。26日，当地教育局回应：已经妥善处理了，女生已复学。"
      }
    ],
    "msg": "success"
  }
  ```

## Notes

- This API is for legal use only. `Any illegal use is not supported` and is the responsibility of the user.
- The data provided by this API is for informational purposes only and should not be used as a primary platform of news.

## Rate Limiting

There is currently `no explicit rate limiting` on this API, but please use it responsibly to avoid overloading the server.

## Disclaimer

The information provided by this API may not always be accurate or up-to-date. Users should verify the information from other platforms before relying on it.

## Docker Deployment

The backend includes a production image and Docker Compose stack for the API, MySQL, and Redis. The image bundles Chromium, ChromeDriver, and Chinese fonts for browser-based crawlers.

```bash
cp .env.example .env
# Edit database passwords and optional credentials in .env.
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:18080/health
```

The API documentation is available at `http://127.0.0.1:18080/api/v1/docs`, and MCP is served at `http://127.0.0.1:18080/mcp`. MySQL data, Redis data, and backend logs use named Docker volumes.

The backend runs the API, crawler scheduler, and MCP server in one process, so keep it at one replica in production. To use external MySQL or Redis services, update the `HOTNEWS_DB_*` and `HOTNEWS_REDIS_*` values in `docker-compose.yml` or `.env`.

## Fetch Basic Information API

Method：`GET`
```shell
GET https://news.orz.ai/api/v1/tools/website-meta/?url=https://v2ex.com/

{
  "status": "200",
  "data": {
    "meta_info": {
      "title": "V2EX",
      "description": "创意工作者的社区。讨论编程、设计、硬件、游戏等令人激动的话题。",
      "keywords": "",
      "author": "",
      "og:title": "",
      "og:description": "",
      "og:image": "/static/icon-192.png",
      "og:url": "https://v2ex.com/",
      "twitter:card": "",
      "twitter:title": "",
      "twitter:description": "",
      "twitter:image": "/static/icon-192.png"
    },
    "favicon_url": "https://v2ex.com/static/icon-192.png"
  },
  "msg": "Success"
}
```
