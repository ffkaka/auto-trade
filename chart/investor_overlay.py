"""캔들차트 + 투자자별 매매동향 서브플롯 결합 차트."""

from pathlib import Path

import mplfinance as mpf
import pandas as pd


def plot_with_investor_trend(
    ohlcv_df: pd.DataFrame,
    investor_df: pd.DataFrame,
    ticker: str = "",
    title: str = "",
    mav: tuple = (5, 20, 60),
    save_path: str | None = None,
) -> None:
    """캔들차트(70%) + 투자자별 순매수 Bar(15%) + 거래량(15%) 결합 차트.

    Args:
        ohlcv_df: OHLCV DataFrame (index: Date)
        investor_df: 투자자별 매매동향 DataFrame
                     (index: Date, columns: foreign_net, institution_net, individual_net)
        ticker: 종목코드
        title: 차트 제목
        mav: 이동평균선 기간
        save_path: 저장 경로 (None이면 화면 출력)
    """
    ohlcv_df = ohlcv_df.copy()
    investor_df = investor_df.copy()

    # 날짜 인덱스 정렬 및 공통 구간 추출
    common_idx = ohlcv_df.index.intersection(investor_df.index)
    if len(common_idx) == 0:
        raise ValueError("OHLCV와 투자자 데이터의 날짜 범위가 겹치지 않습니다.")

    ohlcv_df = ohlcv_df.loc[common_idx]
    investor_df = investor_df.loc[common_idx]

    foreign_net = investor_df.get("foreign_net", pd.Series(0, index=common_idx))
    institution_net = investor_df.get("institution_net", pd.Series(0, index=common_idx))
    individual_net = investor_df.get("individual_net", pd.Series(0, index=common_idx))

    apds = [
        # 패널 1: 투자자별 순매수 Bar
        mpf.make_addplot(
            foreign_net,
            type="bar",
            color="royalblue",
            alpha=0.7,
            panel=1,
            ylabel="순매수(주)",
        ),
        mpf.make_addplot(
            institution_net,
            type="bar",
            color="seagreen",
            alpha=0.7,
            panel=1,
        ),
        mpf.make_addplot(
            individual_net,
            type="bar",
            color="tomato",
            alpha=0.5,
            panel=1,
        ),
    ]

    chart_title = title or (f"{ticker} 주가 + 투자자별 매매동향" if ticker else "주가 + 투자자별 매매동향")

    kwargs = dict(
        type="candle",
        style="yahoo",
        title=chart_title,
        mav=mav,
        volume=True,
        panel_ratios=(7, 2, 1),
        addplot=apds,
        figsize=(16, 10),
        figscale=1.2,
    )

    # 범례 추가를 위한 패치
    fig, axes = mpf.plot(ohlcv_df, **kwargs, returnfig=True)

    # 투자자별 범례 추가
    if len(axes) > 1:
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor="royalblue", alpha=0.7, label="외국인"),
            Patch(facecolor="seagreen", alpha=0.7, label="기관"),
            Patch(facecolor="tomato", alpha=0.5, label="개인"),
        ]
        axes[2].legend(handles=legend_elements, loc="upper left", fontsize=8)

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"차트 저장됨: {save_path}")
    else:
        import matplotlib.pyplot as plt
        plt.show()
