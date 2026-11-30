-- 时间字段均使用 UTC，DATETIME 本身不保存时区信息。
-- IF NOT EXISTS 不会更新已有表的结构或注释。

-- 新闻主体：同一平台内同一标识只保存一条，内容为最近一次抓取的版本。
CREATE TABLE IF NOT EXISTS news_item (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT '新闻主键',
 platform VARCHAR(50) NOT NULL COMMENT '平台代码',
 identity_hash BINARY(32) NOT NULL COMMENT '新闻标识的 SHA-256 二进制摘要',
 identity_source VARCHAR(20) NOT NULL COMMENT '标识来源：platform_id、url 或 title',
 title TEXT NOT NULL COMMENT '最近一次抓取的标题',
 url TEXT COMMENT '最近一次抓取的原文链接',
 content MEDIUMTEXT COMMENT '最近一次抓取的内容或摘要',
 extra JSON COMMENT '最近一次抓取的原始新闻字段',
 published_at DATETIME(6) COMMENT '来源提供的真实发布时间，未知时为空，UTC',
 first_seen_at DATETIME(6) NOT NULL COMMENT '首次抓取到的时间，UTC',
 last_seen_at DATETIME(6) NOT NULL COMMENT '最近一次抓取到的时间，UTC',
 created_at DATETIME(6) NOT NULL COMMENT '记录创建时间，UTC',
 updated_at DATETIME(6) NOT NULL COMMENT '记录更新时间，UTC',
 -- 同一平台的新闻标识联合去重。
 UNIQUE KEY uk_platform_identity (platform, identity_hash),
 -- 按平台和最近抓取时间查询。
 KEY idx_platform_last_seen (platform, last_seen_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='新闻主体';

-- 相同日期、类型、版本和参数只保留最近一次成功的分析结果。
CREATE TABLE IF NOT EXISTS analysis_result (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT '分析结果主键',
 result_date DATE NOT NULL COMMENT '结果对应的 UTC 日期',
 result_type VARCHAR(80) NOT NULL COMMENT '结果类型，例如 prediction、cross_platform 或 llm_hot_summary',
 version VARCHAR(32) NOT NULL DEFAULT 'v1' COMMENT '结果格式或算法版本',
 params_hash BINARY(32) NOT NULL COMMENT '规范化参数 JSON 的 SHA-256 二进制摘要',
 params_json JSON NOT NULL COMMENT '生成结果时使用的规范化参数',
 result_json JSON NOT NULL COMMENT '最近一次成功生成的完整结果',
 generated_at DATETIME(6) NOT NULL COMMENT '结果写入时的生成时间，UTC',
 created_at DATETIME(6) NOT NULL COMMENT '记录首次创建时间，UTC',
 updated_at DATETIME(6) NOT NULL COMMENT '记录最近更新时间，UTC',
 -- 同日期、类型、版本和参数联合去重。
 UNIQUE KEY uk_result (result_date, result_type, version, params_hash),
 -- 按类型和版本查找最新生成的结果。
 KEY idx_type_generated (result_type, version, generated_at, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='分析、预测及 LLM 总结结果';

-- 平台爬取批次，用于区分成功、失败和运行中记录。
CREATE TABLE IF NOT EXISTS crawl_run (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT '爬取批次主键',
 platform VARCHAR(50) NOT NULL COMMENT '平台代码',
 news_date DATE NOT NULL COMMENT '该批次对应的 UTC 日期',
 status VARCHAR(20) NOT NULL COMMENT '批次状态：running、success 或 failed',
 item_count INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '成功写入的批次内去重新闻数量',
 started_at DATETIME(6) NOT NULL COMMENT '批次记录开始时间，UTC',
 finished_at DATETIME(6) COMMENT '批次记录结束时间，UTC',
 error_message TEXT COMMENT '失败原因，成功时通常为空',
 -- 查找平台指定日期最近一次成功批次。
 KEY idx_platform_date_status (platform, news_date, status, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='平台爬取批次';

-- 每日上榜：同一新闻每天一条，保存当天累计次数和最近一次排名。
CREATE TABLE IF NOT EXISTS news_daily (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY COMMENT '每日上榜记录主键',
 news_id BIGINT UNSIGNED NOT NULL COMMENT '关联 news_item.id',
 platform VARCHAR(50) NOT NULL COMMENT '平台代码，便于按平台查询',
 news_date DATE NOT NULL COMMENT '上榜记录所属的 UTC 日期',
 seen_count INT UNSIGNED NOT NULL DEFAULT 1 COMMENT '当天成功抓取到该新闻的次数，不代表阅读量',
 first_seen_at DATETIME(6) NOT NULL COMMENT '当天首次抓取到的时间，UTC',
 last_seen_at DATETIME(6) NOT NULL COMMENT '当天最近一次抓取到的时间，UTC',
 latest_rank INT UNSIGNED COMMENT '当天最近一次抓取的排名',
 best_rank INT UNSIGNED COMMENT '当天最好排名，数值越小排名越高',
 latest_score VARCHAR(100) COMMENT '当天最近一次抓取的热度原值',
 last_run_id BIGINT UNSIGNED NOT NULL COMMENT '当天最近一次出现的 crawl_run.id',
 updated_at DATETIME(6) NOT NULL COMMENT '每日上榜记录更新时间，UTC',
 -- 同一条新闻每天只保留一条上榜记录。
 UNIQUE KEY uk_news_date (news_id, news_date),
 -- 按日期、平台和排名查询。
 KEY idx_date_platform_rank (news_date, platform, latest_rank, news_id),
 -- 按爬取批次和排名查询当天最后一次成功榜单。
 KEY idx_run_rank (last_run_id, latest_rank, news_id),
 CONSTRAINT fk_daily_news FOREIGN KEY (news_id) REFERENCES news_item(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='新闻每日上榜记录';
