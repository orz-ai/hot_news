<div align="center">

<pre>
  _   _  ___ _____   _   _ _______        ______
 | | | |/ _ \_   _| | \ | | ____\ \      / / ___|
 | |_| | | | || |   |  \| |  _|  \ \ /\ / /\___ \
 |  _  | |_| || |   | |\  | |___  \ V  V /  ___) |
 |_| |_|\___/ |_|   |_| \_|_____|  \_/\_/  |____/
</pre>

**跨平台热点，一站聚合。**

[![Stars](https://img.shields.io/github/stars/orz-ai/hot_news?style=flat-square&label=stars&color=f97316)](https://github.com/orz-ai/hot_news/stargazers) [![Last commit](https://img.shields.io/github/last-commit/orz-ai/hot_news?style=flat-square&label=last%20commit&color=fb7185)](https://github.com/orz-ai/hot_news/commits/main) [![API](https://img.shields.io/badge/API-FastAPI-0f766e?style=flat-square)](https://news.orz.ai/api/v1/docs) [![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-7c3aed?style=flat-square)](https://news.orz.ai/mcp) [![Deploy](https://img.shields.io/badge/deploy-Docker-2563eb?style=flat-square)](#docker-部署)

[简体中文](README.md) / [English](README_EN.md)

[在线体验](https://news.orz.ai/) · [API 文档](https://news.orz.ai/api/v1/docs) · [前端项目](https://github.com/orz-ai/hot_news_front)

[快速体验](#快速体验) · [MCP 服务](#mcp-服务) · [Docker 部署](#docker-部署) · [支持平台](#支持平台)

</div>

---

Hot News 聚合新闻、社交、科技、财经和开发者社区的热点，提供 REST API 和只读 MCP 工具。默认爬取间隔为 30 分钟，具体数据更新取决于各平台的爬取情况。

## 功能一览

| | |
| --- | --- |
| **[01] 跨平台聚合**<br>集中获取 68 个已注册平台的热榜与新闻链接。 | **[02] REST API**<br>按平台、日期或关键词查询，也可批量获取。 |
| **[03] MCP 接入**<br>通过 Streamable HTTP 为兼容客户端提供热点工具。 | **[04] 数据分析**<br>查询已生成的跨平台分析与可选 AI 总结。 |

```text
  SOURCES  -->  CRAWLER  -->  MYSQL / REDIS
                                  |
                           REST API / MCP
                                  |
                        FRONTEND / CLIENTS
```

## 快速体验

查询百度热榜：

```sh
curl 'https://news.orz.ai/api/v1/dailynews/?platform=baidu'
```

添加 `date=YYYY-MM-DD` 可查询指定日期的榜单；不指定时使用 UTC 当天。也可以打开[交互式 API 文档](https://news.orz.ai/api/v1/docs)查看完整接口。

## MCP 服务

支持通过 **Streamable HTTP** 连接热点新闻 MCP 服务：

```text
https://news.orz.ai/mcp
```

在支持远程 MCP 的客户端中添加该地址，例如：

```json
{
  "mcpServers": {
    "orz-news": {
      "url": "https://news.orz.ai/mcp"
    }
  }
}
```

配置格式以所用客户端为准。服务提供以下只读工具：

| 工具 | 功能 |
| --- | --- |
| `list_platforms` | 列出支持的平台代码 |
| `get_hot_news` | 获取指定平台的热榜 |
| `search_hot_news` | 按关键词搜索热榜标题 |
| `get_cross_platform_topics` | 获取已生成的跨平台热点分析 |
| `get_hot_summary` | 获取已保存的 AI 热点总结 |

日期默认使用 UTC。历史热榜返回指定日期最后一次成功爬取的榜单，并非全天所有上榜新闻；分析或总结尚未生成时返回暂无结果，不会因为 MCP 查询而触发爬虫或模型调用。

例如，调用工具获取微博前 5 条热点：

```bash
curl -i 'https://news.orz.ai/mcp' \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2025-11-25' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_hot_news","arguments":{"platform":"weibo","limit":5}}}'
```

自行部署时，MCP 与后端共用端口，反向代理需要将 `/mcp` 转发到后端并保留请求路径和 `Host`。设置 `MCP_AUTH_TOKEN` 后，客户端需要携带 `Authorization: Bearer <令牌>` 请求头；未设置时允许匿名访问。公开部署建议通过网关配置 TLS、限流和并发限制。`MCP_ALLOWED_HOSTS` 和 `MCP_ALLOWED_ORIGINS` 可配置允许的 Host 和 Origin。

## Docker 部署

仓库已提供后端镜像和 Compose 编排，默认会同时启动后端、MySQL 与 Redis。镜像内包含 Chromium、ChromeDriver 和中文字体，可运行需要浏览器渲染的爬虫。

1. 创建环境变量文件并修改数据库密码：

   ```bash
   cp .env.example .env
   ```

2. 构建并启动：

   ```bash
   docker compose up -d --build
   ```

3. 检查服务：

   ```bash
   docker compose ps
   curl http://127.0.0.1:18080/health
   ```

API 文档位于 `http://127.0.0.1:18080/api/v1/docs`，MCP 地址为 `http://127.0.0.1:18080/mcp`。查看日志使用 `docker compose logs -f backend`，停止服务使用 `docker compose down`。

MySQL、Redis 数据和后端日志分别保存在 Docker 命名卷中。数据库与 Redis 地址、密码以及可选 LLM 凭据通过 `.env` 注入，不需要修改 `config/config.yaml`。主要变量包括：

| 变量 | 用途 |
| --- | --- |
| `HOTNEWS_API_PORT` | 后端映射到宿主机的端口，默认 `18080` |
| `HOTNEWS_DB_NAME` | MySQL 数据库名 |
| `HOTNEWS_DB_USER` / `HOTNEWS_DB_PASSWORD` | 应用使用的 MySQL 账号 |
| `HOTNEWS_MYSQL_ROOT_PASSWORD` | MySQL root 密码 |
| `HOTNEWS_REDIS_PASSWORD` | Redis 密码，留空表示不启用认证 |
| `HOTNEWS_MCP_AUTH_TOKEN` | `/mcp` 的 Bearer Token，留空表示允许匿名访问 |
| `HOTNEWS_LLM_*` | LLM 总结配置，Compose 默认关闭 |

API、定时爬虫和调度器运行在同一个后端进程中，生产环境请保持后端单副本运行。使用外部 MySQL 或 Redis 时，可以在 Compose 中移除对应服务，并将 `HOTNEWS_DB_HOST`、`HOTNEWS_REDIS_HOST` 等地址改为外部服务。

### 发布和使用后端镜像

维护者可以将后端镜像推送到 Docker Hub：

```bash
docker login
docker build \
  -t orzai/hotnews-backend:1.0.0 \
  -t orzai/hotnews-backend:latest \
  .
docker push orzai/hotnews-backend:1.0.0
docker push orzai/hotnews-backend:latest
```

使用者不需要克隆完整源码，只需要 `docker-compose.release.yml` 和 `.env`：

```bash
cp .env.example .env
# 修改 HOTNEWS_BACKEND_IMAGE、HOTNEWS_DB_PASSWORD
# 和 HOTNEWS_MYSQL_ROOT_PASSWORD
docker compose -f docker-compose.release.yml pull
docker compose -f docker-compose.release.yml up -d
```

`docker-compose.release.yml` 只拉取已发布的后端镜像，不会在本地构建源码。MySQL 和 Redis 仍由 Compose 从 Docker Hub 拉取。

## 支持平台

我们目前支持以下平台的热点内容获取：

<details>
<summary>展开查看全部平台及代码</summary>

| 序号 | 平台名称        | 平台代码      | 内容类型                  | 状态 |
| ---- | --------------- | ------------- | ------------------------  | --- |
| 1    | 百度热搜        | baidu         | 社会热点、娱乐、事件      | ✅ |
| 2    | 少数派          | shaoshupai    | 科技、数码、生活方式      | ✅ |
| 3    | 微博热搜        | weibo         | 社交媒体热点、娱乐、事件  | ✅ |
| 4    | 知乎热榜        | zhihu         | 问答、深度内容、社会热点  | ✅ |
| 5    | 36氪            | 36kr          | 科技创业、商业资讯        | ✅ |
| 6    | 吾爱破解        | 52pojie       | 技术、软件、安全          | ✅ |
| 7    | 哔哩哔哩        | bilibili      | 视频、动漫、游戏、生活    | ✅ |
| 8    | 豆瓣            | douban        | 书影音、文化、讨论        | ✅ |
| 9    | 虎扑            | hupu          | 体育、游戏、数码          | ✅ |
| 10   | 百度贴吧        | tieba         | 兴趣社区、话题讨论        | ✅ |
| 11   | 掘金            | juejin        | 编程、技术文章            | ✅ |
| 12   | 抖音            | douyin        | 短视频热点、娱乐          | ✅ |
| 13   | V2EX            | v2ex          | 技术、编程、创意          | ✅ |
| 14   | 今日头条        | jinritoutiao  | 新闻、热点事件            | ✅ |
| 15   | 腾讯网          | tenxunwang    | 综合新闻、娱乐、科技      | ✅ |
| 16   | Stack Overflow  | stackoverflow | 编程问答、技术讨论        | ✅ |
| 17   | GitHub Trending | github        | 开源项目、编程语言        | ✅ |
| 18   | Hacker News     | hackernews    | 科技新闻、创业、编程      | ✅ |
| 19   | 新浪财经        | sina_finance  | 财经新闻、股市资讯        | ✅ |
| 20   | 东方财富        | eastmoney     | 财经资讯、投资理财        | ✅ |
| 21   | 雪球            | xueqiu        | 股票投资、财经社区        | ✅ |
| 22   | 财联社          | cls           | 财经快讯、市场动态        | ✅ |
| 23   | DEV Community   | devto         | 技术文章、编程            | ✅ |
| 24   | Lobsters        | lobsters      | 技术新闻、开发者讨论      | ✅ |
| 25   | Mastodon Trends | mastodon      | 社交热点、网络讨论        | ✅ |
| 26   | 金色财经        | jinse         | 财经资讯、市场快讯        | ✅ |
| 27   | IT之家          | ithome        | 科技新闻、数码资讯        | ✅ |
| 28   | 澎湃新闻        | thepaper      | 新闻、社会热点            | ✅ |
| 29   | 金十数据        | jin10         | 财经快讯、市场动态        | ✅ |
| 30   | 华尔街见闻      | wallstreetcn  | 财经新闻、市场分析        | ✅ |
| 31   | Solidot         | solidot       | 科技新闻、开源资讯        | ✅ |
| 32   | LinuxDo         | linuxdo       | 技术讨论、编程            | ✅ |
| 33   | HelloGitHub     | hellogithub   | 开源项目、编程            | ✅ |
| 34   | 牛客            | nowcoder      | 编程问答、技术讨论        | ✅ |
| 35   | 新浪热榜        | sina          | 新闻、社会热点、事件      | ✅ |
| 36   | 网易新闻        | netease       | 新闻、热点事件、娱乐      | ✅ |
| 37   | 快手热榜        | kuaishou      | 短视频热点、娱乐          | ✅ |
| 38   | 果壳            | guokr         | 科技、科学、深度内容      | ✅ |
| 39   | 凤凰网          | ifeng         | 新闻、热点事件            | ✅ |
| 40   | 央视新闻        | cctv          | 新闻、热点事件            | ✅ |
| 41   | 搜狐新闻        | sohu          | 新闻、娱乐、体育          | ✅ |
| 42   | 人民网          | people        | 新闻、热点事件            | ✅ |
| 43   | 新华网          | xinhua        | 新闻、热点事件            | ✅ |
| 44   | 21财经          | 21jingji      | 财经新闻、市场动态        | ✅ |
| 45   | 中国新闻网      | chinanews     | 新闻、热点事件            | ✅ |
| 46   | 第一财经        | yicai         | 财经新闻、商业资讯        | ✅ |
| 47   | 虎嗅            | huxiu         | 商业、科技、深度内容      | ✅ |
| 48   | 爱范儿          | ifanr         | 科技、数码、生活方式      | ✅ |
| 49   | 界面新闻        | jiemian       | 商业新闻、热点事件        | ✅ |
| 50   | BBC 中文        | bbc_zh        | 国际新闻、热点事件        | ✅ |
| 51   | 什么值得买      | smzdm         | 优惠好价、生活方式、数码资讯  | ✅ |
| 52   | QQ 音乐热歌榜   | qqmusic       | 音乐、娱乐                | ✅ |
| 53   | Steam 热销榜    | steam         | 游戏                      | ✅ |
| 54   | TapTap 热门游戏 | taptap        | 游戏                      | ✅ |
| 55   | 爱奇艺热播榜    | iqiyi         | 视频、娱乐                | ✅ |
| 56   | Product Hunt    | producthunt   | 创业、科技                | ✅ |
| 57   | Hugging Face    | huggingface   | AI 模型、开源项目、科技资讯  | ✅ |
| 58   | 人人都是产品经理 | woshipm      | 产品管理、运营、商业深度内容  | ✅ |
| 59   | 汽车之家精选    | autohome      | 汽车论坛精选、购车与用车内容  | ✅ |
| 60   | 懂车帝文章排行  | dongchedi     | 汽车资讯、车型与行业热点  | ✅ |
| 61   | AIHOT           | aihot         | AI 模型、产品、行业、论文与观点  | ✅ |
| 62   | CSDN 博客热榜   | csdn          | 技术文章、开发者博客      | ✅ |
| 63   | 开源中国资讯    | oschina       | 开源技术、软件更新、开发者动态  | ✅ |
| 64   | 先知社区        | xianzhi       | 网络安全、漏洞分析、安全研究  | ✅ |
| 65   | 安全客          | anquanke      | 安全资讯、技术研究、行业动态  | ✅ |
| 66   | FreeBuf         | freebuf       | 网络安全、技术资讯、安全社区  | ✅ |
| 67   | 安全脉搏        | secpulse      | 安全研究、威胁情报、安全社区  | ✅ |
| 68   | 必应热点        | bing          | 热门资讯、趋势与综合新闻  | ✅ |

</details>

## 使用方法

- **方法**: `GET`
- **参数**:
  - `platform`: 指定平台。支持的平台有：
    - [x] baidu
    - [x] shaoshupai
    - [x] ......

- **请求示例**:
  ```shell
  GET https://news.orz.ai/api/v1/dailynews/?platform=baidu
  ```

- **响应示例**:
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

## 注意事项

- 此 API 仅供合法使用。`任何非法使用均不受支持`，且由用户自行负责。
- 本 API 提供的数据仅供参考，不应作为新闻的主要来源。

## 速率限制

目前此 API `没有明确的速率限制`，但请合理使用以避免服务器过载。

## 免责声明

本 API 提供的信息可能并非始终准确或最新。用户应在依赖这些信息之前从其他平台进行验证。


## 网站基础信息接口

[网站基础信息接口](https://news.orz.ai/api/v1/tools/website-meta/?url=https://v2ex.com/)

使用方法：`GET`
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
