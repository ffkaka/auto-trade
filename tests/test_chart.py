"""차트 모듈 테스트."""

import pandas as pd
import pytest

from chart.candlestick import _validate_ohlcv


def _make_ohlcv(n: int = 30) -> pd.DataFrame:
    dates = pd.date_range("2024-01-01", periods=n, freq="B")
    return pd.DataFrame({
        "Open": [70000.0] * n,
        "High": [71000.0] * n,
        "Low": [69000.0] * n,
        "Close": [70500.0] * n,
        "Volume": [1_000_000] * n,
    }, index=dates)


def test_validate_ohlcv_valid():
    df = _make_ohlcv()
    _validate_ohlcv(df)  # 예외가 발생하지 않아야 함


def test_validate_ohlcv_missing_column():
    df = _make_ohlcv().drop(columns=["Volume"])
    with pytest.raises(ValueError, match="누락된 컬럼"):
        _validate_ohlcv(df)


def test_build_interactive_chart():
    """인터랙티브 차트가 Figure 객체를 반환한다."""
    import plotly.graph_objects as go
    from chart.dashboard import build_interactive_chart

    ohlcv_df = _make_ohlcv()
    fig = build_interactive_chart(ohlcv_df, ticker="005930")
    assert isinstance(fig, go.Figure)
