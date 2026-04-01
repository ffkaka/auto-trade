"""전략 추상 기반 클래스."""

from abc import ABC, abstractmethod

import pandas as pd


class BaseStrategy(ABC):
    """모든 트레이딩 전략의 기반 클래스."""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def generate_signals(self, ohlcv_df: pd.DataFrame, **kwargs) -> pd.Series:
        """매매 신호를 생성한다.

        Args:
            ohlcv_df: OHLCV DataFrame

        Returns:
            pd.Series (index: Date, values: 1=매수, -1=매도, 0=홀드)
        """

    @abstractmethod
    def execute(self, ticker: str, signal: int, **kwargs) -> dict | None:
        """신호에 따라 주문을 실행한다.

        Args:
            ticker: 종목코드
            signal: 1=매수, -1=매도, 0=홀드

        Returns:
            주문 결과 딕셔너리 또는 None (홀드)
        """

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"
