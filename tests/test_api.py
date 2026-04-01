"""API 모듈 테스트."""

import pandas as pd
import pytest


def test_parse_ohlcv_empty():
    """빈 데이터에 대해 빈 DataFrame을 반환한다."""
    from api.market_data import _parse_ohlcv
    result = _parse_ohlcv([])
    assert isinstance(result, pd.DataFrame)
    assert result.empty


def test_parse_ohlcv_valid():
    """정상 데이터 파싱이 올바르게 동작한다."""
    from api.market_data import _parse_ohlcv
    rows = [{
        "stck_bsop_date": "20240101",
        "stck_oprc": "70000",
        "stck_hgpr": "71000",
        "stck_lwpr": "69000",
        "stck_clpr": "70500",
        "acml_vol": "1000000",
    }]
    df = _parse_ohlcv(rows)
    assert len(df) == 1
    assert df.iloc[0]["Close"] == 70500.0
    assert df.iloc[0]["Volume"] == 1_000_000


def test_parse_investor_empty():
    """빈 데이터에 대해 빈 DataFrame을 반환한다."""
    from api.investor_trend import _parse_investor
    result = _parse_investor([])
    assert isinstance(result, pd.DataFrame)
    assert result.empty


def test_parse_pending_empty():
    """빈 미체결 데이터에 대해 빈 DataFrame을 반환한다."""
    from api.order import _parse_pending
    result = _parse_pending([])
    assert isinstance(result, pd.DataFrame)
    assert result.empty
