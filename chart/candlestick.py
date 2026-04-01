"""mplfinance 기반 캔들차트 (이동평균선, 볼린저밴드 포함)."""

from pathlib import Path

import mplfinance as mpf
import pandas as pd
import ta


def plot_candlestick(
    df: pd.DataFrame,
    ticker: str = "",
    title: str = "",
    mav: tuple = (5, 20, 60),
    bollinger: bool = True,
    save_path: str | None = None,
) -> None:
    """캔들차트를 그린다.

    Args:
        df: OHLCV DataFrame (index: Date, columns: Open/High/Low/Close/Volume)
        ticker: 종목코드 (제목 표시용)
        title: 차트 제목 (없으면 ticker 사용)
        mav: 이동평균선 기간 튜플
        bollinger: 볼린저밴드 표시 여부
        save_path: 저장 경로 (None이면 화면 출력)
    """
    df = df.copy()
    _validate_ohlcv(df)

    apds = []

    if bollinger and len(df) >= 20:
        bb = ta.volatility.BollingerBands(df["Close"], window=20, window_dev=2)
        apds += [
            mpf.make_addplot(bb.bollinger_hband(), color="gray", linestyle="--", width=0.8),
            mpf.make_addplot(bb.bollinger_lband(), color="gray", linestyle="--", width=0.8),
        ]

    chart_title = title or (f"{ticker} 주가 차트" if ticker else "주가 차트")

    kwargs = dict(
        type="candle",
        style="yahoo",
        title=chart_title,
        mav=mav,
        volume=True,
        figsize=(16, 8),
        addplot=apds if apds else None,
    )

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        kwargs["savefig"] = save_path
        mpf.plot(df, **{k: v for k, v in kwargs.items() if v is not None})
    else:
        mpf.plot(df, **{k: v for k, v in kwargs.items() if v is not None})


def _validate_ohlcv(df: pd.DataFrame) -> None:
    required = {"Open", "High", "Low", "Close", "Volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"OHLCV DataFrame에 누락된 컬럼: {missing}")
