"""Plotly/Dash 인터랙티브 대시보드."""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_interactive_chart(
    ohlcv_df: pd.DataFrame,
    investor_df: pd.DataFrame | None = None,
    ticker: str = "",
    mav: tuple = (5, 20, 60),
) -> go.Figure:
    """Plotly 인터랙티브 캔들차트 + 투자자별 동향 + 거래량 피겨 생성.

    Args:
        ohlcv_df: OHLCV DataFrame
        investor_df: 투자자별 매매동향 DataFrame (optional)
        ticker: 종목코드
        mav: 이동평균선 기간

    Returns:
        plotly Figure 객체
    """
    rows = 3 if investor_df is not None else 2
    row_heights = [0.6, 0.2, 0.2] if rows == 3 else [0.7, 0.3]

    fig = make_subplots(
        rows=rows,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=row_heights,
        subplot_titles=(
            [f"{ticker} 주가", "투자자별 순매수", "거래량"]
            if rows == 3
            else [f"{ticker} 주가", "거래량"]
        ),
    )

    # 캔들차트
    fig.add_trace(
        go.Candlestick(
            x=ohlcv_df.index,
            open=ohlcv_df["Open"],
            high=ohlcv_df["High"],
            low=ohlcv_df["Low"],
            close=ohlcv_df["Close"],
            name="OHLC",
            increasing_line_color="#ef5350",
            decreasing_line_color="#1976d2",
        ),
        row=1, col=1,
    )

    # 이동평균선
    colors = ["orange", "purple", "green"]
    for i, period in enumerate(mav):
        if len(ohlcv_df) >= period:
            ma = ohlcv_df["Close"].rolling(period).mean()
            fig.add_trace(
                go.Scatter(
                    x=ohlcv_df.index,
                    y=ma,
                    name=f"MA{period}",
                    line={"color": colors[i % len(colors)], "width": 1},
                ),
                row=1, col=1,
            )

    # 투자자별 순매수
    if investor_df is not None:
        common_idx = ohlcv_df.index.intersection(investor_df.index)
        inv = investor_df.loc[common_idx]

        investor_cfg = [
            ("foreign_net", "외국인", "royalblue"),
            ("institution_net", "기관", "seagreen"),
            ("individual_net", "개인", "tomato"),
        ]
        for col, name, color in investor_cfg:
            if col in inv.columns:
                fig.add_trace(
                    go.Bar(
                        x=inv.index,
                        y=inv[col],
                        name=name,
                        marker_color=color,
                        opacity=0.7,
                    ),
                    row=2, col=1,
                )

    # 거래량
    vol_row = rows
    vol_colors = [
        "#ef5350" if c >= o else "#1976d2"
        for c, o in zip(ohlcv_df["Close"], ohlcv_df["Open"])
    ]
    fig.add_trace(
        go.Bar(
            x=ohlcv_df.index,
            y=ohlcv_df["Volume"],
            name="거래량",
            marker_color=vol_colors,
            opacity=0.8,
        ),
        row=vol_row, col=1,
    )

    fig.update_layout(
        title=f"{ticker} 주가 분석 대시보드" if ticker else "주가 분석 대시보드",
        xaxis_rangeslider_visible=False,
        height=800,
        showlegend=True,
        template="plotly_white",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02},
    )

    return fig


def run_dashboard(
    ohlcv_df: pd.DataFrame,
    investor_df: pd.DataFrame | None = None,
    ticker: str = "",
    port: int = 8050,
    debug: bool = False,
) -> None:
    """Dash 웹 대시보드를 실행한다.

    브라우저에서 http://localhost:{port} 로 접속.

    Args:
        ohlcv_df: OHLCV DataFrame
        investor_df: 투자자별 매매동향 DataFrame
        ticker: 종목코드
        port: 서버 포트 (기본값: 8050)
        debug: Dash 디버그 모드
    """
    import dash
    from dash import dcc, html

    app = dash.Dash(__name__)
    fig = build_interactive_chart(ohlcv_df, investor_df, ticker)

    app.layout = html.Div([
        html.H1(
            f"{ticker} 자동매매 대시보드",
            style={"textAlign": "center", "fontFamily": "sans-serif"},
        ),
        dcc.Graph(id="main-chart", figure=fig, style={"height": "85vh"}),
    ])

    print(f"대시보드 실행 중: http://localhost:{port}")
    app.run(debug=debug, port=port)
