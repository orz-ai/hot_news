"""Repository contract tests; no MySQL or Redis server required."""
import importlib.util
import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch


def load_repository():
    pymysql = types.ModuleType('pymysql')
    cursors = types.ModuleType('pymysql.cursors')
    cursors.DictCursor = object
    core = types.ModuleType('app.core')
    core.cache = MagicMock()
    config = types.ModuleType('app.core.config')
    config.get_db_config = MagicMock()
    spec = importlib.util.spec_from_file_location('repository_under_test', Path(__file__).parents[1] / 'app/db/news_repository.py')
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {'pymysql': pymysql, 'pymysql.cursors': cursors, 'app.core': core, 'app.core.config': config}):
        spec.loader.exec_module(module)
    return module


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.repo = load_repository()

    def test_identity_handles_shared_urls_and_tracking(self):
        identify = self.repo.identity
        self.assertNotEqual(identify({'title': 'A', 'url': 'https://www.cls.cn/telegraph'}),
                            identify({'title': 'B', 'url': 'https://www.cls.cn/telegraph'}))
        self.assertEqual(identify({'title': 'A', 'url': 'https://www.douyin.com/hot/123?hotValue=1'}),
                         identify({'title': 'A', 'url': 'https://www.douyin.com/hot/123?hotValue=2'}))
        self.assertEqual(identify({'title': 'Ａ  news'}), identify({'title': 'A news'}))

    def test_duplicate_items_increment_once_and_commit_before_invalidation(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = {'acquired': 1}
        cursor.lastrowid = 7
        self.repo.connect = MagicMock(return_value=connection)
        timeline = []
        connection.commit.side_effect = lambda: timeline.append('commit')
        self.repo.cache.delete_cache.side_effect = lambda key: timeline.append('invalidate')
        item = {'title': 'Same', 'url': 'https://example.com/article/1'}
        self.assertEqual(self.repo.save_run('test', '2026-11-28', [item, item]), 1)
        statements = [call.args[0] for call in cursor.execute.call_args_list]
        self.assertEqual(sum('INSERT INTO news_daily' in sql for sql in statements), 1)
        self.assertEqual(timeline, ['commit', 'commit', 'invalidate'])

    def test_failed_write_rolls_back_without_invalidating_cache(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = {'acquired': 1}
        cursor.lastrowid = 7
        def execute(sql, *args):
            if 'INSERT INTO news_daily' in sql:
                raise RuntimeError('write failed')
        cursor.execute.side_effect = execute
        self.repo.connect = MagicMock(return_value=connection)
        with self.assertRaisesRegex(RuntimeError, 'write failed'):
            self.repo.save_run('test', '2026-11-28', [{'title': 'A'}])
        connection.rollback.assert_called()
        self.repo.cache.delete_cache.assert_not_called()

    def test_cache_miss_reads_latest_run_and_populates_bounded_cache(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = {'acquired': 1}
        cursor.fetchall.return_value = [{'extra': '{"title":"old"}', 'title': 'new',
                                          'url': 'https://example.com/1', 'content': 'body',
                                          'latest_rank': 2, 'latest_score': '42',
                                          'last_seen_at': datetime(2026, 11, 28, 3, 0)}]
        self.repo.cache.get_cache.return_value = None
        self.repo.connect = MagicMock(return_value=connection)
        result = self.repo.get_platform_news('test', '2026-11-28')
        self.assertEqual(result[0]['title'], 'new')
        self.assertEqual(result[0]['publish_time'], '2026-11-28 03:00:00')
        self.assertEqual(result[0]['rank'], 2)
        self.repo.cache.set_cache.assert_called_once_with('news:v2:test:2026-11-28', result, expire=300)


if __name__ == '__main__':
    unittest.main()
