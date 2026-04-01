"""KIS Open API WebSocket 실시간 체결가/호가 수신."""

import asyncio
import json
import logging
from collections.abc import Callable
from typing import Any

import websockets

from auth.token_manager import TokenManager
from auth.websocket_key import WebSocketKeyManager

logger = logging.getLogger(__name__)

# 실시간 TR 코드
TR_STOCK_PRICE = "H0STCNT0"   # 실시간 체결
TR_STOCK_ORDERBOOK = "H0STASP0"  # 실시간 호가


class RealtimeAPI:
    """KIS WebSocket 실시간 데이터 수신 클라이언트.

    사용 예시:
        rt = RealtimeAPI(token_manager)

        @rt.on_price("005930")
        def handle(data):
            print(data)

        asyncio.run(rt.connect())
    """

    def __init__(self, token_manager: TokenManager):
        self._tm = token_manager
        self._ws_key_mgr = WebSocketKeyManager(token_manager)
        self._subscriptions: list[dict] = []
        self._handlers: dict[str, list[Callable]] = {}
        self._running = False

    @property
    def _ws_url(self) -> str:
        import yaml, os
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
        with open(config_path) as f:
            cfg = yaml.safe_load(f)
        return cfg["kis"]["virtual_ws_url"] if self._tm.is_virtual else cfg["kis"]["real_ws_url"]

    def subscribe_price(self, ticker: str, handler: Callable[[dict], Any]) -> None:
        """실시간 체결가 구독 등록."""
        self._add_subscription(TR_STOCK_PRICE, ticker, handler)

    def subscribe_orderbook(self, ticker: str, handler: Callable[[dict], Any]) -> None:
        """실시간 호가 구독 등록."""
        self._add_subscription(TR_STOCK_ORDERBOOK, ticker, handler)

    def on_price(self, ticker: str) -> Callable:
        """데코레이터 방식 체결가 구독."""
        def decorator(fn: Callable) -> Callable:
            self.subscribe_price(ticker, fn)
            return fn
        return decorator

    def on_orderbook(self, ticker: str) -> Callable:
        """데코레이터 방식 호가 구독."""
        def decorator(fn: Callable) -> Callable:
            self.subscribe_orderbook(ticker, fn)
            return fn
        return decorator

    async def connect(self) -> None:
        """WebSocket 연결 및 수신 루프 (자동 재접속 포함)."""
        self._running = True
        while self._running:
            try:
                await self._run_once()
            except (websockets.ConnectionClosed, OSError) as e:
                logger.warning("WebSocket 연결 끊김: %s — 5초 후 재접속", e)
                self._ws_key_mgr.invalidate()
                await asyncio.sleep(5)
            except Exception as e:
                logger.error("예상치 못한 오류: %s", e)
                await asyncio.sleep(5)

    def stop(self) -> None:
        """수신 루프 중단."""
        self._running = False

    async def _run_once(self) -> None:
        ws_key = self._ws_key_mgr.get_key()
        async with websockets.connect(self._ws_url) as ws:
            logger.info("WebSocket 연결됨: %s", self._ws_url)

            # 구독 요청 전송
            for sub in self._subscriptions:
                await ws.send(json.dumps(self._build_subscribe_msg(ws_key, sub)))

            async for raw in ws:
                self._dispatch(raw)

    def _build_subscribe_msg(self, ws_key: str, sub: dict) -> dict:
        return {
            "header": {
                "approval_key": ws_key,
                "custtype": "P",
                "tr_type": "1",
                "content-type": "utf-8",
            },
            "body": {
                "input": {
                    "tr_id": sub["tr_id"],
                    "tr_key": sub["ticker"],
                }
            },
        }

    def _dispatch(self, raw: str | bytes) -> None:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")

        # PINGPONG 메시지 무시
        if raw.startswith("0|") or raw.startswith("1|"):
            parts = raw.split("|")
            if len(parts) < 4:
                return
            tr_id = parts[1]
            data_str = parts[3]
            parsed = _parse_realtime(tr_id, data_str)
            key = f"{tr_id}:{parsed.get('ticker', '')}"
            for handler in self._handlers.get(key, []):
                try:
                    handler(parsed)
                except Exception as e:
                    logger.error("핸들러 오류 [%s]: %s", key, e)
        else:
            try:
                msg = json.loads(raw)
                logger.debug("시스템 메시지: %s", msg)
            except json.JSONDecodeError:
                pass

    def _add_subscription(self, tr_id: str, ticker: str, handler: Callable) -> None:
        self._subscriptions.append({"tr_id": tr_id, "ticker": ticker})
        key = f"{tr_id}:{ticker}"
        self._handlers.setdefault(key, []).append(handler)


def _parse_realtime(tr_id: str, data_str: str) -> dict:
    """실시간 데이터 파싱 (CSV 형태 → dict)."""
    fields = data_str.split("^")

    if tr_id == TR_STOCK_PRICE and len(fields) >= 10:
        return {
            "tr_id": tr_id,
            "ticker": fields[0],
            "time": fields[1],
            "price": float(fields[2]) if fields[2] else 0,
            "change": float(fields[4]) if fields[4] else 0,
            "change_pct": float(fields[5]) if fields[5] else 0,
            "volume": int(fields[9]) if fields[9] else 0,
        }

    if tr_id == TR_STOCK_ORDERBOOK and len(fields) >= 10:
        return {
            "tr_id": tr_id,
            "ticker": fields[0],
            "ask1": float(fields[3]) if fields[3] else 0,
            "bid1": float(fields[13]) if fields[13] else 0,
            "ask1_qty": int(fields[23]) if fields[23] else 0,
            "bid1_qty": int(fields[33]) if fields[33] else 0,
        }

    return {"tr_id": tr_id, "raw": data_str}
