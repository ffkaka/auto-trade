"""APScheduler 기반 자동매매 봇."""

import logging
from datetime import datetime

import pytz
from apscheduler.schedulers.blocking import BlockingScheduler

from api.base_client import BaseClient
from api.market_data import MarketDataAPI
from api.investor_trend import InvestorTrendAPI
from api.order import OrderAPI
from auth.token_manager import TokenManager
from strategy.base_strategy import BaseStrategy

logger = logging.getLogger(__name__)

KST = pytz.timezone("Asia/Seoul")
MARKET_OPEN = (9, 0)    # 09:00 KST
MARKET_CLOSE = (15, 30)  # 15:30 KST


def is_market_open() -> bool:
    """현재 장 운영 시간인지 확인한다."""
    now = datetime.now(KST)
    # 주말 제외
    if now.weekday() >= 5:
        return False
    t = (now.hour, now.minute)
    return MARKET_OPEN <= t < MARKET_CLOSE


class TradingBot:
    """자동매매 봇 — 지정된 종목에 대해 전략을 주기적으로 실행한다.

    사용 예시:
        bot = TradingBot(strategy, tickers=["005930", "000660"])
        bot.start(interval_minutes=1)
    """

    def __init__(self, strategy: BaseStrategy, tickers: list[str]):
        """
        Args:
            strategy: 사용할 전략 인스턴스
            tickers: 대상 종목 코드 목록
        """
        self._strategy = strategy
        self._tickers = tickers

        token_manager = TokenManager()
        self._client = BaseClient(token_manager)
        self._market_api = MarketDataAPI(self._client)
        self._investor_api = InvestorTrendAPI(self._client)
        self._order_api = OrderAPI(self._client)

        self._scheduler = BlockingScheduler(timezone=KST)

    def start(self, interval_minutes: int = 1) -> None:
        """봇을 시작한다.

        Args:
            interval_minutes: 전략 실행 주기 (분)
        """
        self._scheduler.add_job(
            self._run_cycle,
            "interval",
            minutes=interval_minutes,
            id="trading_cycle",
            max_instances=1,
            coalesce=True,
        )

        # 장 시작/종료 알림
        self._scheduler.add_job(
            lambda: logger.info("장 시작"),
            "cron",
            hour=MARKET_OPEN[0],
            minute=MARKET_OPEN[1],
            day_of_week="mon-fri",
        )
        self._scheduler.add_job(
            lambda: logger.info("장 종료"),
            "cron",
            hour=MARKET_CLOSE[0],
            minute=MARKET_CLOSE[1],
            day_of_week="mon-fri",
        )

        logger.info("자동매매 봇 시작 — 전략: %s, 종목: %s", self._strategy.name, self._tickers)
        logger.info("실행 주기: %d분", interval_minutes)
        self._scheduler.start()

    def stop(self) -> None:
        """봇을 중단한다."""
        self._scheduler.shutdown(wait=False)
        logger.info("자동매매 봇 중단")

    def _run_cycle(self) -> None:
        """전략 실행 사이클 — 장 외 시간에는 스킵."""
        if not is_market_open():
            logger.debug("장 외 시간 — 스킵")
            return

        for ticker in self._tickers:
            try:
                self._process_ticker(ticker)
            except Exception as e:
                logger.error("[%s] 처리 중 오류: %s", ticker, e)

    def _process_ticker(self, ticker: str) -> None:
        ohlcv_df = self._market_api.get_daily_ohlcv(ticker)
        investor_df = self._investor_api.get_investor_trend(ticker)

        if ohlcv_df.empty:
            logger.warning("[%s] OHLCV 데이터 없음", ticker)
            return

        signals = self._strategy.generate_signals(ohlcv_df, investor_df=investor_df)
        latest_signal = int(signals.iloc[-1]) if not signals.empty else 0

        logger.info("[%s] 신호: %s", ticker, {1: "매수", -1: "매도", 0: "홀드"}.get(latest_signal))

        result = self._strategy.execute(ticker, latest_signal)
        if result:
            logger.info("[%s] 주문 결과: %s", ticker, result)
