"""백테스트 성과 리포트 (수익률, MDD, 샤프 비율)."""

import numpy as np
import pandas as pd


def generate_report(
    portfolio_df: pd.DataFrame,
    initial_capital: float = 10_000_000,
    risk_free_rate: float = 0.03,
) -> dict:
    """백테스트 성과 지표를 계산한다.

    Args:
        portfolio_df: 포트폴리오 가치 DataFrame (column: "portfolio_value")
        initial_capital: 초기 자본금
        risk_free_rate: 무위험 수익률 (연간, 기본값 3%)

    Returns:
        성과 지표 딕셔너리
    """
    pv = portfolio_df["portfolio_value"].dropna()

    total_return = (pv.iloc[-1] - initial_capital) / initial_capital * 100
    days = (pv.index[-1] - pv.index[0]).days or 1
    annual_return = ((pv.iloc[-1] / initial_capital) ** (365 / days) - 1) * 100

    daily_returns = pv.pct_change().dropna()
    volatility = daily_returns.std() * np.sqrt(252) * 100

    sharpe = (
        (daily_returns.mean() * 252 - risk_free_rate) / (daily_returns.std() * np.sqrt(252))
        if daily_returns.std() > 0
        else 0.0
    )

    cummax = pv.cummax()
    drawdown = (pv - cummax) / cummax * 100
    mdd = drawdown.min()

    report = {
        "총 수익률 (%)": round(total_return, 2),
        "연간 수익률 (%)": round(annual_return, 2),
        "연간 변동성 (%)": round(volatility, 2),
        "샤프 비율": round(sharpe, 3),
        "최대 낙폭 MDD (%)": round(mdd, 2),
        "최종 자산 (원)": int(pv.iloc[-1]),
        "초기 자본 (원)": int(initial_capital),
        "기간": f"{pv.index[0].date()} ~ {pv.index[-1].date()}",
    }

    return report


def print_report(report: dict) -> None:
    """성과 리포트를 콘솔에 출력한다."""
    print("\n" + "=" * 45)
    print("  백테스트 성과 리포트")
    print("=" * 45)
    for key, value in report.items():
        print(f"  {key:<20} {value:>20}")
    print("=" * 45 + "\n")
