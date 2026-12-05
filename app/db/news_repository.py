"""MySQL-backed news storage and bounded Redis read cache."""
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

import pymysql
from pymysql.cursors import DictCursor

from app.core import cache
from app.core.config import get_db_config

PREFIX = 'news:v2:'


def connect():
    config = get_db_config()
    return pymysql.connect(host=config.host, port=config.port, user=config.user, password=config.password,
                           database=config.db, charset=config.charset, cursorclass=DictCursor,
                           autocommit=False, connect_timeout=5)


def init_schema():
    sql = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
    connection = connect()
    try:
        with connection.cursor() as cursor:
            for statement in sql.split(';'):
                if statement.strip():
                    cursor.execute(statement)
        connection.commit()
    finally:
        connection.close()


def identity(item):
    """Use explicit source ID, then a content URL, then normalized title.

    Search and root URLs are not article identities. Query parameters are retained
    except known tracking parameters because many sites encode the item ID there.
    """
    source_id = item.get('source_id') or item.get('external_id')
    if source_id:
        kind, value = 'platform_id', str(source_id).strip()
    else:
        url = str(item.get('url') or '').strip()
        parts = urlsplit(url)
        query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                 if not k.lower().startswith('utm_') and k.lower() not in ('spm', 'from', 'ref')]
        is_search = ('search' in parts.path.lower() or parts.netloc.lower().startswith('s.weibo.')
                     or (parts.netloc.lower() in ('www.cls.cn', 'cls.cn') and parts.path.rstrip('/') == '/telegraph')
                     or (parts.netloc.lower() == 'weread.qq.com' and parts.path.rstrip('/') == '/web/category/all')
                     or any(k.lower() in ('q', 'query', 'keyword', 'wd', 'word') for k, _ in query))
        if parts.netloc.lower().endswith('douyin.com') and re.fullmatch(r'/hot/\d+/?', parts.path):
            query = []
        if parts.scheme in ('http', 'https') and parts.netloc and parts.path.strip('/') and not is_search:
            kind, value = 'url', urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip('/'), urlencode(sorted(query)), ''))
        else:
            kind, value = 'title', re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', str(item.get('title') or '')).strip()).casefold()
    if not value:
        raise ValueError('news item has no usable identity')
    return kind, hashlib.sha256((kind + ':' + value).encode('utf-8')).digest()


def record_failure(platform, date_str, message):
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO crawl_run (platform,news_date,status,started_at,finished_at,error_message) VALUES (%s,%s,'failed',UTC_TIMESTAMP(6),UTC_TIMESTAMP(6),%s)",
                           (platform, date_str, str(message)[:4000]))
        connection.commit()
    finally:
        connection.close()


def save_run(platform, date_str, items):
    """Commit a platform's complete nonempty crawl as one transaction."""
    unique = {}
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict) or not str(item.get('title') or '').strip():
            continue
        kind, digest = identity(item)
        unique.setdefault(digest, (kind, item, index))
    if not unique:
        raise ValueError('crawl contained no usable news items')
    connection = connect()
    run_id = None
    lock_name = 'hotnews:' + platform
    locked = False
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT GET_LOCK(%s, 30) AS acquired', (lock_name,))
            if cursor.fetchone()['acquired'] != 1:
                raise TimeoutError('could not acquire platform crawl lock')
            locked = True
            cursor.execute("INSERT INTO crawl_run (platform, news_date, status, started_at) VALUES (%s,%s,'running',UTC_TIMESTAMP(6))", (platform, date_str))
            run_id = cursor.lastrowid
            connection.commit()
            for digest, (kind, item, index) in unique.items():
                title = str(item['title']).strip()
                rank_value = str(item.get('rank') or index).lstrip('#')
                rank = int(rank_value) if rank_value.isdigit() and 0 < int(rank_value) <= 4294967295 else index
                score = item.get('score', item.get('hot'))
                # Existing crawlers populate publish_time with crawl time. Only an
                # explicitly marked source publication timestamp is trusted.
                published = item.get('source_published_at')
                if published:
                    published = datetime.fromisoformat(str(published).replace('Z', '+00:00'))
                    if published.tzinfo is None:
                        raise ValueError('source_published_at must include a timezone')
                    published = published.astimezone(timezone.utc).replace(tzinfo=None)
                cursor.execute("""INSERT INTO news_item
                    (platform,identity_hash,identity_source,title,url,content,extra,published_at,first_seen_at,last_seen_at,created_at,updated_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,UTC_TIMESTAMP(6),UTC_TIMESTAMP(6),UTC_TIMESTAMP(6),UTC_TIMESTAMP(6))
                    ON DUPLICATE KEY UPDATE id=LAST_INSERT_ID(id), title=VALUES(title), url=VALUES(url),
                    content=VALUES(content), extra=VALUES(extra), published_at=COALESCE(VALUES(published_at),published_at),
                    last_seen_at=UTC_TIMESTAMP(6), updated_at=UTC_TIMESTAMP(6)""",
                    (platform, digest, kind, title, item.get('url'), item.get('content') or item.get('desc'),
                     json.dumps(item, ensure_ascii=False, default=str), published))
                news_id = cursor.lastrowid
                cursor.execute("""INSERT INTO news_daily
                    (news_id,platform,news_date,seen_count,first_seen_at,last_seen_at,latest_rank,best_rank,latest_score,last_run_id,updated_at)
                    VALUES (%s,%s,%s,1,UTC_TIMESTAMP(6),UTC_TIMESTAMP(6),%s,%s,%s,%s,UTC_TIMESTAMP(6))
                    ON DUPLICATE KEY UPDATE seen_count=seen_count+1, last_seen_at=UTC_TIMESTAMP(6),
                    latest_rank=VALUES(latest_rank), best_rank=LEAST(best_rank,VALUES(best_rank)),
                    latest_score=VALUES(latest_score), last_run_id=VALUES(last_run_id), updated_at=UTC_TIMESTAMP(6)""",
                    (news_id, platform, date_str, rank, rank, str(score)[:100] if score is not None else None, run_id))
            cursor.execute("UPDATE crawl_run SET status='success',item_count=%s,finished_at=UTC_TIMESTAMP(6) WHERE id=%s", (len(unique), run_id))
            connection.commit()
        cache.delete_cache(f'{PREFIX}{platform}:{date_str}')
        return len(unique)
    except Exception as exc:
        connection.rollback()
        if run_id is not None:
            try:
                with connection.cursor() as cursor:
                    cursor.execute("UPDATE crawl_run SET status='failed',finished_at=UTC_TIMESTAMP(6),error_message=%s WHERE id=%s", (str(exc)[:4000], run_id))
                connection.commit()
            except Exception:
                connection.rollback()
        raise
    finally:
        if locked:
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT RELEASE_LOCK(%s)', (lock_name,))
            except Exception:
                pass
        connection.close()


def get_platform_news(platform, date_str):
    key = f'{PREFIX}{platform}:{date_str}'
    cached = cache.get_cache(key)
    if isinstance(cached, list):
        return cached
    connection = connect()
    locked = False
    try:
        with connection.cursor() as cursor:
            # Serialize cache fills with commits and invalidations for this platform.
            cursor.execute('SELECT GET_LOCK(%s, 30) AS acquired', ('hotnews:' + platform,))
            if cursor.fetchone()['acquired'] != 1:
                raise TimeoutError('could not acquire platform cache lock')
            locked = True
            cached = cache.get_cache(key)
            if isinstance(cached, list):
                return cached
            cursor.execute("""SELECT n.extra, n.title, n.url, n.content, d.latest_rank, d.latest_score, d.last_seen_at
                FROM news_daily d JOIN news_item n ON n.id=d.news_id
                WHERE d.last_run_id=(SELECT id FROM crawl_run WHERE platform=%s AND news_date=%s AND status='success' ORDER BY id DESC LIMIT 1)
                ORDER BY d.latest_rank, d.news_id""", (platform, date_str))
            rows = cursor.fetchall()
        result = []
        for row in rows:
            item = json.loads(row['extra']) if isinstance(row['extra'], str) else (row['extra'] or {})
            item.update(title=row['title'], url=row['url'], content=row['content'], rank=row['latest_rank'],
                        publish_time=row['last_seen_at'].strftime('%Y-%m-%d %H:%M:%S'))
            if row['latest_score'] is not None:
                item['score'] = row['latest_score']
            result.append(item)
        # Cache both populated and empty results for 15 minutes; successful crawls invalidate the key.
        cache.set_cache(key, result, expire=900)
        return result
    finally:
        if locked:
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT RELEASE_LOCK(%s)', ('hotnews:' + platform,))
            except Exception:
                pass
        connection.close()
