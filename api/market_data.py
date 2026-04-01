"""KIS Open API 시세 조회 (현재가, 일봉, 분봉)."""

import pandas as pd

from .base_client import BaseClient


class MarketDataAPI:
    """국내 주식 시세 조회 API."""

    def __init__(self, client: BaseClient):
        self._c = client

    def get_price(self, ticker: str) -> dict:
        """현재가 조회.

        Args:
            ticker: 종목코드 (예: "005930")

        Returns:
            현재가 정보 딕셔너리
        """
        tr_id = "FHKST01010100" if not self._c._tm.is_virtual else "FHKST01010100"
        data = self._c.get(
            "/uapi/domestic-stock/v1/quotations/inquire-price",
            tr_id=tr_id,
            params={"fid_cond_mrkt_div_code": "J", "fid_input_iscd": ticker},
        )
        return data.get("output", {})

    def get_daily_ohlcv(
        self,
        ticker: str,
        period: str = "D",
        adj_price: bool = True,
    ) -> pd.DataFrame:
        """일봉/주봉/월봉 OHLCV 조회.

        Args:
            ticker: 종목코드
            period: "D"=일봉, "W"=주봉, "M"=월봉
            adj_price: 수정주가 여부

        Returns:
            DataFrame (columns: Open, High, Low, Close, Volume, index: Date)
        """
        data = self._c.get(
            "/uapi/domestic-stock/v1/quotations/inquire-daily-price",
            tr_id="FHKST01010400",
            params={
                "fid_cond_mrkt_div_code": "J",
                "fid_input_iscd": ticker,
                "fid_org_adj_prc": "1" if adj_price else "0",
                "fid_period_div_code": period,
            },
        )
        rows = data.get("output2", [])
        return _parse_ohlcv(rows)

    def get_minute_ohlcv(self, ticker: str, minute: int = 1) -> pd.DataFrame:
        """분봉 데이터 조회.

        Args:
            ticker: 종목코드
            minute: 분봉 단위 (1, 3, 5, 10, 15, 30, 60)

        Returns:
            DataFrame (columns: Open, High, Low, Close, Volume, index: Datetime)
        """
        data = self._c.get(
            "/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice",
            tr_id="FHKST03010200",
            params={
                "fid_etc_cls_code": "",
                "fid_cond_mrkt_div_code": "J",
                "fid_input_iscd": ticker,
                "fid_input_hour_1": str(minute),
                "fid_pw_data_incu_yn": "Y",
            },
        )
        rows = data.get("output2", [])
        return _parse_minute_ohlcv(rows)


def _parse_ohlcv(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()

    records = []
    for r in rows:
        try:
            records.append({
                "Date": pd.to_datetime(r["stck_bsop_date"], format="%Y%m%d"),
                "Open": float(r["stck_oprc"]),
                "High": float(r["stck_hgpr"]),
                "Low": float(r["stck_lwpr"]),
                "Close": float(r["stck_clpr"]),
                "Volume": int(r["acml_vol"]),
            })
        except (KeyError, ValueError):
            continue

    df = pd.DataFrame(records).set_index("Date").sort_index()
    return df


def _parse_minute_ohlcv(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()

    records = []
    for r in rows:
        try:
            dt = pd.to_datetime(
                r["stck_bsop_date"] + r["stck_cntg_hour"], format="%Y%m%d%H%M%S"
            )
            records.append({
                "Datetime": dt,
                "Open": float(r["stck_oprc"]),
                "High": float(r["stck_hgpr"]),
                "Low": float(r["stck_lwpr"]),
                "Close": float(r["stck_prpr"]),
                "Volume": int(r["cntg_vol"]),
            })
        except (KeyError, ValueError):
            continue

    df = pd.DataFrame(records).set_index("Datetime").sort_index()
    return df
