"""백테스트 엔진."""

import pandas as pd

from strategy.base_strategy import BaseStrategy


class BacktestEngine:
    """전략 신호를 기반으로 과거 데이터에 대한 백테스트를 수행한다.

    사용 예시:
        engine = BacktestEngine(initial_capital=10_000_000)
        result = engine.run(strategy, ohlcv_df, investor_df=investor_df, ticker="005930")
    """

    def __init__(self, initial_capital: float = 10_000_000, commission: float = 0.00015):
        """
        Args:
            initial_capital: 초기 자본금 (원)
            commission: 거래 수수료 비율 (기본값: 0.015%)
        """
        self._capital = initial_capital
        self._commission = commission

    def run(
        self,
        strategy: BaseStrategy,
        ohlcv_df: pd.DataFrame,
        **kwargs,
    ) -> pd.DataFrame:
        """백테스트 실행.

        Args:
            strategy: 전략 인스턴스
            ohlcv_df: OHLCV DataFrame
            **kwargs: 전략에 전달할 추가 데이터 (예: investor_df)

        Returns:
            거래 내역 및 포트폴리오 가치 DataFrame
        """
        signals = strategy.generate_signals(ohlcv_df, **kwargs)

        capital = self._capital
        position = 0
        trades = []
        portfolio_values = []

        for date, row in ohlcv_df.iterrows():
            price = row["Close"]
            signal = signals.get(date, 0)

            if signal == 1 and position == 0 and capital > price:
                qty = int(capital * 0.99 / price)
                if qty > 0:
                    cost = qty * price * (1 + self._commission)
                    capital -= cost
                    position = qty
                    trades.append({
                        "date": date,
                        "side": "매수",
                        "price": price,
                        "quantity": qty,
                        "cost": cost,
                    })

            elif signal == -1 and position > 0:
                revenue = position * price * (1 - self._commission)
                capital += revenue
                trades.append({
                    "date": date,
                    "side": "매도",
                    "price": price,
                    "quantity": position,
                    "revenue": revenue,
                })
                position = 0

            portfolio_value = capital + position * price
            portfolio_values.append({"date": date, "portfolio_value": portfolio_value})

        result = pd.DataFrame(portfolio_values).set_index("date")
        result["trades"] = pd.DataFrame(trades).set_index("date")["side"] if trades else None
        return result

    def get_trades(
        self,
        strategy: BaseStrategy,
        ohlcv_df: pd.DataFrame,
        **kwargs,
    ) -> pd.DataFrame:
        """거래 내역만 반환."""
        signals = strategy.generate_signals(ohlcv_df, **kwargs)
        capital = self._capital
        position = 0
        trades = []

        for date, row in ohlcv_df.iterrows():
            price = row["Close"]
            signal = signals.get(date, 0)

            if signal == 1 and position == 0 and capital > price:
                qty = int(capital * 0.99 / price)
                if qty > 0:
                    cost = qty * price * (1 + self._commission)
                    capital -= cost
                    position = qty
                    trades.append({"date": date, "side": "매수", "price": price, "quantity": qty})

            elif signal == -1 and position > 0:
                revenue = position * price * (1 - self._commission)
                capital += revenue
                trades.append({"date": date, "side": "매도", "price": price, "quantity": position})
                position = 0

        return pd.DataFrame(trades).set_index("date") if trades else pd.DataFrame()
