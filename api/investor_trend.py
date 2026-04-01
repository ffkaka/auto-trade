"""KIS Open API 투자자별 매매동향 조회."""

import pandas as pd

from .base_client import BaseClient


class InvestorTrendAPI:
    """투자자별(기관/외국인/개인) 순매수 동향 조회 API."""

    def __init__(self, client: BaseClient):
        self._c = client

    def get_investor_trend(self, ticker: str) -> pd.DataFrame:
        """특정 종목의 투자자별 일별 매매동향 조회.

        Args:
            ticker: 종목코드 (예: "005930")

        Returns:
            DataFrame with columns:
                Date, foreign_buy, foreign_sell, foreign_net,
                institution_buy, institution_sell, institution_net,
                individual_buy, individual_sell, individual_net
        """
        data = self._c.get(
            "/uapi/domestic-stock/v1/quotations/inquire-investor",
            tr_id="FHKST01010900",
            params={
                "fid_cond_mrkt_div_code": "J",
                "fid_input_iscd": ticker,
            },
        )
        rows = data.get("output", [])
        return _parse_investor(rows)

    def get_market_investor_trend(self, market: str = "0001") -> pd.DataFrame:
        """시장 전체 투자자별 매매동향 조회.

        Args:
            market: "0001"=코스피, "1001"=코스닥

        Returns:
            DataFrame with 투자자별 순매수 데이터
        """
        data = self._c.get(
            "/uapi/domestic-stock/v1/quotations/inquire-market-investor",
            tr_id="FHKUP03500100",
            params={
                "fid_cond_mrkt_div_code": "U",
                "fid_input_iscd": market,
            },
        )
        rows = data.get("output", [])
        return _parse_market_investor(rows)


def _parse_investor(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()

    records = []
    for r in rows:
        try:
            records.append({
                "Date": pd.to_datetime(r["stck_bsop_date"], format="%Y%m%d"),
                "foreign_buy": int(r.get("frgn_ntby_qty", 0) or 0),
                "foreign_sell": int(r.get("frgn_seln_qty", 0) or 0),
                "foreign_net": int(r.get("frgn_ntby_qty", 0) or 0),
                "institution_buy": int(r.get("orgn_ntby_qty", 0) or 0),
                "institution_sell": int(r.get("orgn_seln_qty", 0) or 0),
                "institution_net": int(r.get("orgn_ntby_qty", 0) or 0),
                "individual_buy": int(r.get("indv_ntby_qty", 0) or 0),
                "individual_sell": int(r.get("indv_seln_qty", 0) or 0),
                "individual_net": int(r.get("indv_ntby_qty", 0) or 0),
            })
        except (KeyError, ValueError):
            continue

    df = pd.DataFrame(records).set_index("Date").sort_index()
    return df


def _parse_market_investor(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()

    records = []
    for r in rows:
        try:
            records.append({
                "Date": pd.to_datetime(r.get("bsop_date", ""), format="%Y%m%d"),
                "foreign_net": float(r.get("frgn_ntby_tr_pbmn", 0) or 0),
                "institution_net": float(r.get("orgn_ntby_tr_pbmn", 0) or 0),
                "individual_net": float(r.get("indv_ntby_tr_pbmn", 0) or 0),
            })
        except (KeyError, ValueError):
            continue

    df = pd.DataFrame(records).set_index("Date").sort_index()
    return df
