[English](README_EN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/orz-ai/hot_news/actions)
[![Web Scraping](https://img.shields.io/badge/Web%20Scraping-enabled-green.svg)](https://github.com/orz-ai/hot_news/)
[![REST API](https://img.shields.io/badge/REST%20API-available-orange.svg)](https://news.orz.ai/api/v1/docs)

# 每日热点新闻 API

- 线上地址：[热点速览](https://news.orz.ai/)
- 前端项目戳这里：[热点速览 - 前端项目](https://github.com/orz-ai/hot_news_front)

## 概述

每日热点新闻 API 提供来自多个平台的实时热点新闻数据。数据大约每半小时自动刷新一次。此 API 可用于检索热点新闻标题及其 URL 和评分。

- **基础 URL**: `https://news.orz.ai/api/v1/dailynews`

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

## 支持平台

我们目前支持以下平台的热点内容获取：

| 序号 | 平台名称        | 平台代码      | 内容类型                 | 状态 |
| ---- | --------------- | ------------- | ------------------------ | ---- |
| 1    | 百度热搜        | baidu         | 社会热点、娱乐、事件     | ✅    |
| 2    | 少数派          | sspai         | 科技、数码、生活方式     | ✅    |
| 3    | 微博热搜        | weibo         | 社交媒体热点、娱乐、事件 | ✅    |
| 4    | 知乎热榜        | zhihu         | 问答、深度内容、社会热点 | ✅    |
| 5    | 36氪            | tskr          | 科技创业、商业资讯       | ✅    |
| 6    | 吾爱破解        | ftpojie       | 技术、软件、安全         | ✅    |
| 7    | 哔哩哔哩        | bilibili      | 视频、动漫、游戏、生活   | ✅    |
| 8    | 豆瓣            | douban        | 书影音、文化、讨论       | ✅    |
| 9    | 虎扑            | hupu          | 体育、游戏、数码         | ✅    |
| 10   | 百度贴吧        | tieba         | 兴趣社区、话题讨论       | ✅    |
| 11   | 掘金            | juejin        | 编程、技术文章           | ✅    |
| 12   | 抖音            | douyin        | 短视频热点、娱乐         | ✅    |
| 13   | V2EX            | vtex          | 技术、编程、创意         | ✅    |
| 14   | 今日头条        | jinritoutiao  | 新闻、热点事件           | ✅    |
| 15   | Stack Overflow  | stackoverflow | 编程问答、技术讨论       | ✅    |
| 16   | GitHub Trending | github        | 开源项目、编程语言       | ✅    |
| 17   | Hacker News     | hackernews    | 科技新闻、创业、编程     | ✅    |
| 18   | 新浪财经        | sina_finance  | 财经新闻、股市资讯       | ✅    |
| 19   | 东方财富        | eastmoney     | 财经资讯、投资理财       | ✅    |
| 20   | 雪球            | xueqiu        | 股票投资、财经社区       | ✅    |
| 21   | 财联社          | cls           | 财经快讯、市场动态       | ✅    |
| 22   | 腾讯网          | tenxunwang    | 综合新闻、娱乐、科技     | ✅    |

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

[https://news.orz.ai/api/v1/tools/website-meta/?url=https://v2ex.com/](https://orz.ai/api/v1/tools/website-meta/?url=https://v2ex.com/)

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
