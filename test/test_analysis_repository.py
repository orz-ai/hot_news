"""Persistence and cache contract tests without a running database."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


def load_repository():
    core = types.ModuleType('app.core')
    core.cache = MagicMock()
    news = types.ModuleType('app.db.news_repository')
    news.connect = MagicMock()
    spec = importlib.util.spec_from_file_location('analysis_repository_test', Path(__file__).parents[1] / 'app/db/analysis_repository.py')
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {'app.core': core, 'app.db.news_repository': news}):
        spec.loader.exec_module(module)
    return module


class AnalysisRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.repo = load_repository()
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value.__enter__.return_value
        self.repo.connect.return_value = self.connection

    def test_parameters_are_canonical_and_isolated(self):
        key = self.repo._key_parts
        self.assertEqual(key('2026-11-28', 'test', {'a': 1, 'b': 2}), key('2026-11-28', 'test', {'b': 2, 'a': 1}))
        self.assertNotEqual(key('2026-11-28', 'test', {'a': 1}), key('2026-11-28', 'test', {'a': 2}))

    def test_cache_miss_recovers_durable_result(self):
        self.repo.cache.get_cache.return_value = None
        self.cursor.fetchone.side_effect = [{'acquired': 1}, {'result_json': '{"status":"success","summary":"saved"}'}]
        result = self.repo.get_result('2026-11-28', 'llm_hot_summary')
        self.assertEqual(result['summary'], 'saved')
        self.repo.cache.set_cache.assert_called_once()

    def test_failed_result_does_not_replace_durable_success(self):
        self.assertFalse(self.repo.save_result('2026-11-28', 'prediction', {'status': 'processing'}))
        self.repo.connect.assert_not_called()

    def test_success_commits_before_cache_is_updated(self):
        self.cursor.fetchone.return_value = {'acquired': 1}
        events = []
        self.connection.commit.side_effect = lambda: events.append('commit')
        self.repo.cache.delete_cache.side_effect = lambda key: events.append('invalidate')
        self.repo.cache.set_cache.side_effect = lambda *args: events.append('cache')
        self.assertTrue(self.repo.save_result('2026-11-28', 'prediction', {'status': 'success'}))
        self.assertEqual(events, ['commit', 'invalidate', 'cache'])

    def test_failure_does_not_invalidate_old_cache(self):
        self.cursor.fetchone.return_value = {'acquired': 1}
        def execute(sql, *args):
            if 'INSERT INTO analysis_result' in sql:
                raise RuntimeError('database failure')
        self.cursor.execute.side_effect = execute
        with self.assertRaises(RuntimeError):
            self.repo.save_result('2026-11-28', 'prediction', {'status': 'success'})
        self.connection.rollback.assert_called_once()
        self.repo.cache.delete_cache.assert_not_called()


if __name__ == '__main__':
    unittest.main()
