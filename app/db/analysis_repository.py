"""Durable analysis results, with Redis used only as an optional read cache."""
import hashlib
import json
from contextlib import contextmanager

from app.core import cache
from app.db.news_repository import connect

VERSION = 'v1'
CACHE_SECONDS = 3600


def _key_parts(date, kind, params=None):
    params_json = json.dumps(params or {}, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    digest = hashlib.sha256(params_json.encode('utf-8')).digest()
    key = f'result:v1:{kind}:{date}:{digest.hex()}'
    return params_json, digest, key


def _decode(value):
    if isinstance(value, (str, bytes, bytearray)):
        return json.loads(value)
    return value


@contextmanager
def result_lock(date, kind, params=None):
    """Coordinate cache fills and refreshes across workers for one result."""
    _, _, key = _key_parts(date, kind, params)
    lock_name = 'result:' + hashlib.sha256(key.encode()).hexdigest()[:48]
    connection = connect()
    acquired = False
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT GET_LOCK(%s, 30) AS acquired', (lock_name,))
            if cursor.fetchone()['acquired'] != 1:
                raise TimeoutError('Could not acquire result lock')
            acquired = True
        yield
    finally:
        if acquired:
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT RELEASE_LOCK(%s)', (lock_name,))
            except Exception:
                pass
        connection.close()


def get_result(date, kind, params=None):
    _, digest, key = _key_parts(date, kind, params)
    value = cache.get_cache(key)
    if isinstance(value, dict):
        return value
    with result_lock(date, kind, params):
        value = cache.get_cache(key)
        if isinstance(value, dict):
            return value
        connection = connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT result_json FROM analysis_result WHERE result_date=%s AND result_type=%s AND version=%s AND params_hash=%s',
                               (date, kind, VERSION, digest))
                row = cursor.fetchone()
        finally:
            connection.close()
        if row:
            value = _decode(row['result_json'])
            cache.set_cache(key, value, CACHE_SECONDS)
            return value
    return None


def save_result(date, kind, value, params=None):
    if not isinstance(value, dict) or value.get('status') != 'success':
        return False
    params_json, digest, key = _key_parts(date, kind, params)
    serialized = json.dumps(value, ensure_ascii=False, default=str)
    with result_lock(date, kind, params):
        connection = connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute('''INSERT INTO analysis_result
                    (result_date,result_type,version,params_hash,params_json,result_json,generated_at,created_at,updated_at)
                    VALUES (%s,%s,%s,%s,%s,%s,UTC_TIMESTAMP(6),UTC_TIMESTAMP(6),UTC_TIMESTAMP(6))
                    ON DUPLICATE KEY UPDATE result_json=VALUES(result_json), generated_at=VALUES(generated_at), updated_at=VALUES(updated_at)''',
                    (date, kind, VERSION, digest, params_json, serialized))
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        cache.delete_cache(key)
        cache.set_cache(key, value, CACHE_SECONDS)
    return True


def latest_result(kind, through_date=None):
    """Read the latest persisted default-parameter result, optionally by date."""
    _, digest, _ = _key_parts('', kind)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            sql = 'SELECT result_json FROM analysis_result WHERE result_type=%s AND version=%s AND params_hash=%s'
            args = [kind, VERSION, digest]
            if through_date:
                sql += ' AND result_date<=%s'
                args.append(through_date)
                sql += ' ORDER BY result_date DESC, generated_at DESC, id DESC LIMIT 1'
            else:
                sql += ' ORDER BY generated_at DESC, id DESC LIMIT 1'
            cursor.execute(sql, args)
            row = cursor.fetchone()
            return _decode(row['result_json']) if row else None
    finally:
        connection.close()
