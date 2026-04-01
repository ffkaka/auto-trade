"""KIS Open API 계좌 잔고 및 체결내역 조회."""

import pandas as pd

from .base_client import BaseClient


class AccountAPI:
    """계좌 잔고, 체결내역, 자산현황 조회 API."""

    def __init__(self, client: BaseClient):
        self._c = client

    def get_balance(self) -> dict:
        """주식 잔고 조회.

        Returns:
            {
                "holdings": DataFrame (보유 종목 목록),
                "summary": dict (계좌 요약: 총평가금액, 총매입금액, 손익 등)
            }
        """
        tr_id = "VTTC8434R" if self._c._tm.is_virtual else "TTTC8434R"
        data = self._c.get(
            "/uapi/domestic-stock/v1/trading/inquire-balance",
            tr_id=tr_id,
            params={
                "CANO": self._c.account_no[:8],
                "ACNT_PRDT_CD": self._c.account_no[8:] if len(self._c.account_no) > 8 else "01",
                "AFHR_FLPR_YN": "N",
                "OFL_YN": "",
                "INQR_DVSN": "02",
                "UNPR_DVSN": "01",
                "FUND_STTL_ICLD_YN": "N",
                "FNCG_AMT_AUTO_RDPT_YN": "N",
                "PRCS_DVSN": "01",
                "CTX_AREA_FK100": "",
                "CTX_AREA_NK100": "",
            },
        )
        holdings = _parse_holdings(data.get("output1", []))
        summary = _parse_summary(data.get("output2", [{}])[0] if data.get("output2") else {})
        return {"holdings": holdings, "summary": summary}

    def get_executions(self, start_date: str, end_date: str) -> pd.DataFrame:
        """일별 체결내역 조회.

        Args:
            start_date: 조회 시작일 (YYYYMMDD)
            end_date: 조회 종료일 (YYYYMMDD)

        Returns:
            DataFrame (체결 내역)
        """
        tr_id = "VTTC8001R" if self._c._tm.is_virtual else "TTTC8001R"
        data = self._c.get(
            "/uapi/domestic-stock/v1/trading/inquire-daily-ccld",
            tr_id=tr_id,
            params={
                "CANO": self._c.account_no[:8],
                "ACNT_PRDT_CD": self._c.account_no[8:] if len(self._c.account_no) > 8 else "01",
                "INQR_STRT_DT": start_date,
                "INQR_END_DT": end_date,
                "SLL_BUY_DVSN_CD": "00",
                "INQR_DVSN": "00",
                "PDNO": "",
                "CCLD_DVSN": "01",
                "ORD_GNO_BRNO": "",
                "ODNO": "",
                "INQR_DVSN_3": "00",
                "INQR_DVSN_1": "",
                "CTX_AREA_FK100": "",
                "CTX_AREA_NK100": "",
            },
        )
        return _parse_executions(data.get("output1", []))


def _parse_holdings(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()

    records = []
    for r in rows:
        try:
            records.append({
                "ticker": r.get("pdno", ""),
                "name": r.get("prdt_name", ""),
                "quantity": int(r.get("hldg_qty", 0) or 0),
                "avg_price": float(r.get("pchs_avg_pric", 0) or 0),
                "current_price": float(r.get("prpr", 0) or 0),
                "eval_amount": float(r.get("evlu_amt", 0) or 0),
                "profit_loss": float(r.get("evlu_pfls_amt", 0) or 0),
                "profit_loss_pct": float(r.get("evlu_erng_rt", 0) or 0),
            })
        except (KeyError, ValueError):
            continue

    return pd.DataFrame(records)


def _parse_summary(r: dict) -> dict:
    return {
        "total_eval_amount": float(r.get("tot_evlu_amt", 0) or 0),
        "total_purchase_amount": float(r.get("pchs_amt_smtl_amt", 0) or 0),
        "total_profit_loss": float(r.get("evlu_pfls_smtl_amt", 0) or 0),
        "deposit": float(r.get("dnca_tot_amt", 0) or 0),
    }


def _parse_executions(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()

    records = []
    for r in rows:
        try:
            records.append({
                "date": pd.to_datetime(r.get("ord_dt", ""), format="%Y%m%d"),
                "ticker": r.get("pdno", ""),
                "name": r.get("prdt_name", ""),
                "side": "매수" if r.get("sll_buy_dvsn_cd") == "02" else "매도",
                "quantity": int(r.get("tot_ccld_qty", 0) or 0),
                "price": float(r.get("avg_prvs", 0) or 0),
                "amount": float(r.get("tot_ccld_amt", 0) or 0),
            })
        except (KeyError, ValueError):
            continue

    return pd.DataFrame(records)
