"""외국인/기관 순매수 추종 전략."""

import pandas as pd

from api.order import OrderAPI
from .base_strategy import BaseStrategy


class InvestorFollowStrategy(BaseStrategy):
    """외국인 또는 기관의 순매수가 임계값을 초과할 때 추종 매매하는 전략.

    - 외국인 또는 기관 순매수가 buy_threshold 이상 → 매수 신호
    - 외국인 또는 기관 순매도가 sell_threshold 이하 → 매도 신호

    사용 예시:
        strategy = InvestorFollowStrategy(order_api, buy_threshold=50000, sell_threshold=-50000)
        signals = strategy.generate_signals(ohlcv_df, investor_df=investor_df)
    """

    def __init__(
        self,
        order_api: OrderAPI,
        buy_threshold: int = 50_000,
        sell_threshold: int = -50_000,
        follow: str = "foreign",
        order_quantity: int = 1,
    ):
        """
        Args:
            order_api: 주문 API 인스턴스
            buy_threshold: 매수 신호 임계값 (순매수 주수)
            sell_threshold: 매도 신호 임계값 (순매도 주수, 음수)
            follow: "foreign"=외국인, "institution"=기관, "both"=둘 다
            order_quantity: 1회 주문 수량
        """
        super().__init__(name="InvestorFollow")
        self._order_api = order_api
        self._buy_threshold = buy_threshold
        self._sell_threshold = sell_threshold
        self._follow = follow
        self._order_quantity = order_quantity

    def generate_signals(self, ohlcv_df: pd.DataFrame, **kwargs) -> pd.Series:
        """투자자별 매매동향으로부터 신호 생성.

        Args:
            ohlcv_df: OHLCV DataFrame
            investor_df: 투자자별 매매동향 DataFrame (kwargs)

        Returns:
            pd.Series (1=매수, -1=매도, 0=홀드)
        """
        investor_df: pd.DataFrame | None = kwargs.get("investor_df")
        if investor_df is None or investor_df.empty:
            return pd.Series(0, index=ohlcv_df.index)

        common_idx = ohlcv_df.index.intersection(investor_df.index)
        signals = pd.Series(0, index=ohlcv_df.index)

        net = self._compute_net(investor_df.loc[common_idx])
        signals.loc[common_idx] = net.apply(self._threshold_signal)
        return signals

    def execute(self, ticker: str, signal: int, **kwargs) -> dict | None:
        """신호에 따라 시장가 주문 실행."""
        if signal == 1:
            return self._order_api.buy(ticker, self._order_quantity, order_type="01")
        if signal == -1:
            return self._order_api.sell(ticker, self._order_quantity, order_type="01")
        return None

    def _compute_net(self, investor_df: pd.DataFrame) -> pd.Series:
        if self._follow == "foreign":
            return investor_df.get("foreign_net", pd.Series(0, index=investor_df.index))
        if self._follow == "institution":
            return investor_df.get("institution_net", pd.Series(0, index=investor_df.index))
        # both: 외국인 + 기관 합산
        foreign = investor_df.get("foreign_net", pd.Series(0, index=investor_df.index))
        institution = investor_df.get("institution_net", pd.Series(0, index=investor_df.index))
        return foreign + institution

    def _threshold_signal(self, net: float) -> int:
        if net >= self._buy_threshold:
            return 1
        if net <= self._sell_threshold:
            return -1
        return 0
