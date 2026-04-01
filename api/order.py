"""KIS Open API 주문 (매수/매도/정정/취소/미체결 조회)."""

import pandas as pd

from .base_client import BaseClient

# 주문 구분 코드
SIDE_BUY = "02"
SIDE_SELL = "01"

# 주문 유형 코드
ORDER_TYPE_LIMIT = "00"    # 지정가
ORDER_TYPE_MARKET = "01"   # 시장가


class OrderAPI:
    """국내 주식 주문 API."""

    def __init__(self, client: BaseClient):
        self._c = client

    def buy(
        self,
        ticker: str,
        quantity: int,
        price: int = 0,
        order_type: str = ORDER_TYPE_LIMIT,
    ) -> dict:
        """매수 주문.

        Args:
            ticker: 종목코드
            quantity: 주문 수량
            price: 주문 가격 (시장가는 0)
            order_type: "00"=지정가, "01"=시장가

        Returns:
            주문 응답 딕셔너리 (주문번호 등)
        """
        return self._order(SIDE_BUY, ticker, quantity, price, order_type)

    def sell(
        self,
        ticker: str,
        quantity: int,
        price: int = 0,
        order_type: str = ORDER_TYPE_LIMIT,
    ) -> dict:
        """매도 주문.

        Args:
            ticker: 종목코드
            quantity: 주문 수량
            price: 주문 가격 (시장가는 0)
            order_type: "00"=지정가, "01"=시장가

        Returns:
            주문 응답 딕셔너리 (주문번호 등)
        """
        return self._order(SIDE_SELL, ticker, quantity, price, order_type)

    def modify(
        self,
        order_no: str,
        ticker: str,
        quantity: int,
        price: int,
        branch_no: str = "06010",
    ) -> dict:
        """주문 정정.

        Args:
            order_no: 원주문번호
            ticker: 종목코드
            quantity: 정정 수량
            price: 정정 가격
            branch_no: 주문점 번호 (기본값: 06010)

        Returns:
            정정 응답 딕셔너리
        """
        tr_id = "VTTC0803U" if self._c._tm.is_virtual else "TTTC0803U"
        return self._c.post(
            "/uapi/domestic-stock/v1/trading/order-rvsecncl",
            tr_id=tr_id,
            payload={
                "CANO": self._c.account_no[:8],
                "ACNT_PRDT_CD": self._c.account_no[8:] if len(self._c.account_no) > 8 else "01",
                "KRX_FWDG_ORD_ORGNO": branch_no,
                "ORGN_ODNO": order_no,
                "ORD_DVSN": "00",
                "RVSE_CNCL_DVSN_CD": "01",  # 01=정정
                "ORD_QTY": str(quantity),
                "ORD_UNPR": str(price),
                "QTY_ALL_ORD_YN": "N",
                "PDNO": ticker,
            },
        )

    def cancel(
        self,
        order_no: str,
        ticker: str,
        quantity: int,
        branch_no: str = "06010",
    ) -> dict:
        """주문 취소.

        Args:
            order_no: 원주문번호
            ticker: 종목코드
            quantity: 취소 수량
            branch_no: 주문점 번호

        Returns:
            취소 응답 딕셔너리
        """
        tr_id = "VTTC0803U" if self._c._tm.is_virtual else "TTTC0803U"
        return self._c.post(
            "/uapi/domestic-stock/v1/trading/order-rvsecncl",
            tr_id=tr_id,
            payload={
                "CANO": self._c.account_no[:8],
                "ACNT_PRDT_CD": self._c.account_no[8:] if len(self._c.account_no) > 8 else "01",
                "KRX_FWDG_ORD_ORGNO": branch_no,
                "ORGN_ODNO": order_no,
                "ORD_DVSN": "00",
                "RVSE_CNCL_DVSN_CD": "02",  # 02=취소
                "ORD_QTY": str(quantity),
                "ORD_UNPR": "0",
                "QTY_ALL_ORD_YN": "Y",
                "PDNO": ticker,
            },
        )

    def get_pending_orders(self) -> pd.DataFrame:
        """미체결 주문 조회.

        Returns:
            DataFrame (미체결 주문 목록)
        """
        tr_id = "VTTC8036R" if self._c._tm.is_virtual else "TTTC8036R"
        data = self._c.get(
            "/uapi/domestic-stock/v1/trading/inquire-psbl-rvsecncl",
            tr_id=tr_id,
            params={
                "CANO": self._c.account_no[:8],
                "ACNT_PRDT_CD": self._c.account_no[8:] if len(self._c.account_no) > 8 else "01",
                "CTX_AREA_FK100": "",
                "CTX_AREA_NK100": "",
                "INQR_DVSN_1": "0",
                "INQR_DVSN_2": "0",
            },
        )
        return _parse_pending(data.get("output", []))

    def _order(
        self,
        side: str,
        ticker: str,
        quantity: int,
        price: int,
        order_type: str,
    ) -> dict:
        if side == SIDE_BUY:
            tr_id = "VTTC0802U" if self._c._tm.is_virtual else "TTTC0802U"
        else:
            tr_id = "VTTC0801U" if self._c._tm.is_virtual else "TTTC0801U"

        data = self._c.post(
            "/uapi/domestic-stock/v1/trading/order-cash",
            tr_id=tr_id,
            payload={
                "CANO": self._c.account_no[:8],
                "ACNT_PRDT_CD": self._c.account_no[8:] if len(self._c.account_no) > 8 else "01",
                "PDNO": ticker,
                "ORD_DVSN": order_type,
                "ORD_QTY": str(quantity),
                "ORD_UNPR": str(price),
            },
        )
        return data.get("output", {})


def _parse_pending(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()

    records = []
    for r in rows:
        try:
            records.append({
                "order_no": r.get("odno", ""),
                "order_time": r.get("ord_tmd", ""),
                "ticker": r.get("pdno", ""),
                "name": r.get("prdt_name", ""),
                "side": "매수" if r.get("sll_buy_dvsn_cd") == "02" else "매도",
                "order_qty": int(r.get("ord_qty", 0) or 0),
                "executed_qty": int(r.get("tot_ccld_qty", 0) or 0),
                "remaining_qty": int(r.get("rmn_qty", 0) or 0),
                "order_price": float(r.get("ord_unpr", 0) or 0),
            })
        except (KeyError, ValueError):
            continue

    return pd.DataFrame(records)
