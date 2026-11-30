"""Read persisted analyses. Explicit refreshes are scheduled in the background."""
from datetime import date as Date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.analysis.background import submit_refresh
from app.db.analysis_repository import get_result
from app.utils.logger import log

router = APIRouter()


def _date(value: Optional[str]) -> str:
    if value is None:
        return datetime.now(timezone.utc).date().isoformat()
    try:
        parsed = Date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError
        return value
    except ValueError:
        raise HTTPException(status_code=400, detail='date 必须为 YYYY-MM-DD') from None


def _execute(date, kind, params):
    # Imports and all calculations are deliberately confined to background workers.
    from app.analysis.predictor import TrendPredictor
    from app.analysis.trend_analyzer import TrendAnalyzer
    if kind == 'prediction':
        return TrendPredictor().get_prediction(date, refresh=True)
    analyzer = TrendAnalyzer()
    if kind == 'trend':
        return analyzer.get_analysis(date, analysis_type=params['type'], refresh=True)
    if kind == 'platform_comparison':
        return analyzer.get_platform_comparison(date, refresh=True)
    if kind == 'cross_platform':
        return analyzer.get_cross_platform_analysis(date, refresh=True)
    if kind == 'advanced_analysis':
        return analyzer.get_advanced_analysis(date, refresh=True)
    if kind == 'keyword_cloud':
        return analyzer.get_keyword_cloud(date, refresh=True, keyword_count=params['keyword_count'], platforms=params['platforms'])
    if kind == 'data_visualization':
        return analyzer.get_data_visualization(date, refresh=True, platforms=params['platforms'])
    if kind == 'trend_forecast':
        return analyzer.get_trend_forecast(date, refresh=True, time_range=params['time_range'])
    raise ValueError('unsupported analysis type')


def _read(date, kind, params=None, refresh=False):
    date = _date(date)
    params = params or {}
    try:
        if refresh:
            accepted = submit_refresh(date, kind, params, lambda: _execute(date, kind, params))
            return {'status': 'processing', 'date': date, 'message': '刷新任务已提交' if accepted else '任务已在队列中或队列已满，请稍后重试', 'refresh_queued': accepted}
        result = get_result(date, kind, params)
        return result if result is not None else {'status': 'processing', 'date': date, 'message': '分析结果尚未生成，请等待后台任务'}
    except Exception:
        log.exception('Failed to read or schedule analysis: %s', kind)
        return {'status': 'error', 'date': date, 'message': '分析服务暂时不可用，请稍后重试'}


@router.get('/trend')
def get_trend_analysis(date: Optional[str] = None, type: str = 'main'):
    return _read(date, 'trend', {'type': type})


@router.get('/platform-comparison')
def get_platform_comparison(date: Optional[str] = None):
    return _read(date, 'platform_comparison')


@router.get('/cross-platform')
def get_cross_platform_analysis(date: Optional[str] = None, refresh: bool = False):
    return _read(date, 'cross_platform', refresh=refresh)


@router.get('/advanced')
def get_advanced_analysis(date: Optional[str] = None, refresh: bool = False):
    return _read(date, 'advanced_analysis', refresh=refresh)


@router.get('/prediction')
def get_trend_prediction(date: Optional[str] = None):
    return _read(date, 'prediction')


@router.get('/keyword-cloud')
def get_keyword_cloud(date: Optional[str] = None, refresh: bool = False, platforms: Optional[str] = None,
                      category: Optional[str] = None, keyword_count: int = Query(200, ge=1, le=1000)):
    platform_list = sorted(set(p.strip() for p in platforms.split(',') if p.strip())) if platforms else []
    result = _read(date, 'keyword_cloud', {'keyword_count': keyword_count, 'platforms': platform_list}, refresh)
    # The scheduled job stores 200 keywords. Smaller unfiltered requests can
    # use that result without computing a separate variant during the request.
    if not refresh and not platform_list and keyword_count < 200 and result.get('status') == 'processing':
        base = _read(date, 'keyword_cloud', {'keyword_count': 200, 'platforms': []})
        if base.get('status') == 'success':
            result = {**base, 'keyword_clouds': {key: words[:keyword_count] for key, words in base.get('keyword_clouds', {}).items()}}
    if category and result.get('status') == 'success' and category in result.get('keyword_clouds', {}):
        result = {**result, 'keyword_clouds': {category: result['keyword_clouds'][category]}}
    return result


@router.get('/data-visualization')
def get_data_visualization(date: Optional[str] = None, refresh: bool = False, platforms: Optional[str] = None):
    platform_list = sorted(set(p.strip() for p in platforms.split(',') if p.strip())) if platforms else []
    return _read(date, 'data_visualization', {'platforms': platform_list}, refresh)


@router.get('/trend-forecast')
def get_trend_forecast(date: Optional[str] = None, refresh: bool = False, time_range: str = '24h'):
    if time_range not in ('24h', '7d', '30d'):
        time_range = '24h'
    return _read(date, 'trend_forecast', {'time_range': time_range}, refresh)
