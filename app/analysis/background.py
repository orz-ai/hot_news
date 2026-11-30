"""Bounded background analysis with a shared MySQL lock per result."""
import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from app.db.news_repository import connect
from app.utils.logger import log

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='analysis-refresh')
_pending = set()
_guard = threading.Lock()
_MAX_PENDING = 20


def _key(date, kind, params):
    value = json.dumps([date, kind, params or {}], sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(value.encode()).hexdigest()


def run_exclusive(date, kind, params, task):
    """Skip a computation already running in any application process."""
    connection = connect()
    lock_name = 'analysis-job:' + _key(date, kind, params)[:48]
    acquired = False
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT GET_LOCK(%s, 0) AS acquired', (lock_name,))
            acquired = cursor.fetchone()['acquired'] == 1
        if not acquired:
            log.info('Analysis already running: %s %s', date, kind)
            return False
        task()
        return True
    finally:
        if acquired:
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT RELEASE_LOCK(%s)', (lock_name,))
            except Exception:
                log.exception('Failed to release analysis job lock')
        connection.close()


def submit_refresh(date, kind, params, task):
    """Schedule without blocking HTTP. Returns false for duplicate/full queue."""
    key = _key(date, kind, params)
    with _guard:
        if key in _pending or len(_pending) >= _MAX_PENDING:
            return False
        _pending.add(key)

    def work():
        try:
            run_exclusive(date, kind, params, task)
        except Exception:
            log.exception('Background analysis failed: %s %s', date, kind)
        finally:
            with _guard:
                _pending.discard(key)

    try:
        _executor.submit(work)
    except Exception:
        with _guard:
            _pending.discard(key)
        raise
    return True
