"""
日本株 半導体関連銘柄 ダッシュボード(試作品)

免責事項:
本アプリが表示する情報・シグナルは、過去の株価データに基づく
一般的なテクニカル指標の機械的な計算結果であり、将来の値動きを
保証するものではありません。投資助言ではなく、投資の最終判断は
必ずご自身の責任で行ってください。
"""

from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import RSI_OVERBOUGHT, RSI_OVERSOLD, SMA_LONG, SMA_SHORT, WATCHLIST
from data import add_indicators, build_summary_row, fetch_history

# ---- 配色(共通) ----------------------------------------------------------
COLOR_CLOSE = "#2a78d6"       # 終値(カテゴリカル slot1: blue)
COLOR_SMA_SHORT = "#eb6834"   # 短期MA(slot2: orange)
COLOR_SMA_LONG = "#1baf7a"    # 長期MA(slot3: aqua)
COLOR_GOOD = "#0ca30c"        # 買いシグナル(status: good)
COLOR_CRITICAL = "#d03b3b"    # 売りシグナル(status: critical)
COLOR_MUTED = "#898781"       # 様子見・軸など
COLOR_GRID = "#e1e0d9"

SIGNAL_COLOR = {
    "買い時に近い": COLOR_GOOD,
    "様子見": "#8a6100",
    "売り時に近い": COLOR_CRITICAL,
    "データ取得失敗": COLOR_MUTED,
}

# 判定バッジ用の配色(背景を薄く・文字は濃いめにして視認性を確保)
BADGE_STYLE = {
    "buy": {"bg": "#e6f7e6", "text": "#0a7d0a", "border": COLOR_GOOD},
    "watch": {"bg": "#fff6df", "text": "#8a6100", "border": "#fab219"},
    "sell": {"bg": "#fbe9e9", "text": "#a52a2a", "border": COLOR_CRITICAL},
    "error": {"bg": "#f0efec", "text": "#52514e", "border": COLOR_MUTED},
}
REASON_ICON = {"buy": "🟢", "sell": "🔴", "neutral": "⚪"}

st.set_page_config(
    page_title="半導体関連銘柄ダッシュボード(試作品)",
    layout="wide",
)

# ---- ヘッダー・免責事項(常に目立つ場所に表示) ------------------------------
st.title("日本株 半導体関連銘柄 ダッシュボード(試作品)")

st.error(
    "**ご注意(投資助言ではありません)**\n\n"
    "このアプリが表示する現在値・移動平均線・RSI・判定バッジ(買い時に近い/様子見/売り時に近い)等は、"
    "すべて過去の株価データを使った一般的なテクニカル指標の**機械的な計算結果**です。"
    "将来の株価を予測・保証するものではなく、特定銘柄の売買を推奨するものでもありません。"
    "**投資は必ずご自身の判断と責任において行ってください。**"
)

st.caption(
    f"データ取得元: Yahoo!ファイナンス(yfinance経由・無料) / "
    f"移動平均: 短期{SMA_SHORT}日・長期{SMA_LONG}日 / RSI: 14日"
    f"(売られすぎ目安 {RSI_OVERSOLD} 以下・買われすぎ目安 {RSI_OVERBOUGHT} 以上)"
)

# ---- サイドバー -----------------------------------------------------------
with st.sidebar:
    st.header("設定")
    if st.button("最新データに更新", width="stretch"):
        st.cache_data.clear()
        st.rerun()

    st.caption(f"最終表示: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    st.divider()
    st.subheader("銘柄コードについての注記")
    notes = [item for item in WATCHLIST if item.get("note")]
    if notes:
        for item in notes:
            st.markdown(f"- **{item['input_name']}** → {item['name']}({item['code']})\n  \n  {item['note']}")
    else:
        st.caption("特になし")

with st.spinner("株価データを取得しています..."):
    rows = [build_summary_row(item) for item in WATCHLIST]

# ---- 判定バッジ(一目でわかる目安) -------------------------------------------
st.subheader("銘柄別 判定バッジ(一目でわかる目安)")

st.error(
    "**⚠️ このバッジは投資助言ではありません**\n\n"
    "「買い時に近い」「様子見」「売り時に近い」は、移動平均線・RSI・MACD・ボリンジャーバンド・"
    "出来高・ストキャスティクス・支持線/抵抗線・大きなトレンド・ローソク足の形という"
    "9つのテクニカル指標だけを機械的に組み合わせた**参考の目安**です。"
    "会社の業績・ニュース・市況などは一切考慮していません。"
    "**最終的な売買の判断は、必ずご自身で行ってください。**"
)

badge_cols = st.columns(4)
for i, row in enumerate(rows):
    ev = row["eval"]
    style = BADGE_STYLE[ev["level"]]
    col = badge_cols[i % 4]
    with col:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="
                    display:inline-block; padding:3px 10px; border-radius:999px;
                    background:{style['bg']}; color:{style['text']};
                    border:1px solid {style['border']}; font-weight:700; font-size:0.9em;
                ">{ev['icon']} {ev['label']}</div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown(f"**{row['会社名']}**({row['コード']})")
            price_text = f"{row['現在値']:,.1f} 円" if row["現在値"] is not None else "取得失敗"
            st.caption(f"現在値: {price_text} / RSI: {row['RSI'] if row['RSI'] is not None else '-'}")

            with st.popover("🔍 判定の根拠を見る", width="stretch"):
                st.markdown(f"**{row['会社名']}({row['コード']})の判定根拠**")
                if ev["level"] != "error":
                    st.caption(
                        f"{ev['total_indicators']}個の指標のうち、買いサイン {ev['buy_votes']}個 / "
                        f"売りサイン {ev['sell_votes']}個(残りは中立)を集計した結果です。"
                    )
                for reason in ev["reasons"]:
                    icon = REASON_ICON.get(reason["direction"], "⚪")
                    st.markdown(f"{icon} {reason['text']}")
                st.divider()
                st.warning(
                    "これは過去の株価データに基づくテクニカル指標だけの機械的な参考情報です。"
                    "投資助言ではありません。最終判断は必ずご自身で行ってください。"
                )

# ---- 一覧テーブル ----------------------------------------------------------
st.divider()
st.subheader("銘柄一覧")

summary_df = pd.DataFrame(rows)
display_df = summary_df.drop(columns=["入力名", "備考", "eval"])

def style_signal(val: str) -> str:
    color = SIGNAL_COLOR.get(val, COLOR_MUTED)
    return f"color: {color}; font-weight: 700;"

def style_change(val):
    if pd.isna(val):
        return ""
    color = COLOR_GOOD if val > 0 else (COLOR_CRITICAL if val < 0 else COLOR_MUTED)
    return f"color: {color};"

styled = (
    display_df.style
    .map(style_signal, subset=["サイン"])
    .map(style_change, subset=["前日比％"])
    .format(
        {
            "現在値": "{:,.1f}",
            "前日比％": "{:+.2f}%",
            "短期MA": "{:,.1f}",
            "長期MA": "{:,.1f}",
            "RSI": "{:,.1f}",
        },
        na_rep="-",
    )
)

st.dataframe(styled, width="stretch", hide_index=True)

st.caption(
    "サイン列は上の「判定バッジ」と同じロジックによる参考情報です。"
    "各銘柄の判定根拠は、上のバッジカードにある「🔍 判定の根拠を見る」からご確認いただけます。"
)

# ---- 個別銘柄チャート -------------------------------------------------------
st.divider()
st.subheader("個別銘柄チャート")

name_options = {f"{item['name']}({item['code']})": item for item in WATCHLIST}
selected_label = st.selectbox("銘柄を選択", list(name_options.keys()))
selected_item = name_options[selected_label]

raw = fetch_history(selected_item["code"])

if raw is None or raw.empty:
    st.warning("この銘柄のデータを取得できませんでした。証券コードが正しいかご確認ください。")
else:
    df = add_indicators(raw).dropna(subset=["Close"])
    last = df.iloc[-1]
    prev_close = df["Close"].iloc[-2] if len(df) >= 2 else None
    change = last["Close"] - prev_close if prev_close else None
    change_pct = (change / prev_close * 100) if prev_close else None

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "現在値(直近終値)",
        f"{last['Close']:,.1f} 円",
        f"{change:+.1f} 円 ({change_pct:+.2f}%)" if change is not None else None,
    )
    col2.metric(f"短期MA({SMA_SHORT}日)", f"{last['SMA_SHORT']:,.1f} 円" if pd.notna(last["SMA_SHORT"]) else "-")
    col3.metric(f"長期MA({SMA_LONG}日)", f"{last['SMA_LONG']:,.1f} 円" if pd.notna(last["SMA_LONG"]) else "-")
    col4.metric("RSI(14日)", f"{last['RSI']:,.1f}" if pd.notna(last["RSI"]) else "-")

    # --- 価格 + 移動平均線チャート ---
    price_fig = go.Figure()
    price_fig.add_trace(go.Scatter(
        x=df.index, y=df["Close"], name="終値",
        line=dict(color=COLOR_CLOSE, width=2),
    ))
    price_fig.add_trace(go.Scatter(
        x=df.index, y=df["SMA_SHORT"], name=f"短期MA({SMA_SHORT}日)",
        line=dict(color=COLOR_SMA_SHORT, width=2),
    ))
    price_fig.add_trace(go.Scatter(
        x=df.index, y=df["SMA_LONG"], name=f"長期MA({SMA_LONG}日)",
        line=dict(color=COLOR_SMA_LONG, width=2),
    ))
    price_fig.update_layout(
        title=f"{selected_item['name']} 株価と移動平均線",
        height=420,
        margin=dict(l=40, r=20, t=50, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        plot_bgcolor="#fcfcfb",
        paper_bgcolor="#fcfcfb",
        xaxis=dict(gridcolor=COLOR_GRID, showline=True, linecolor=COLOR_GRID),
        yaxis=dict(gridcolor=COLOR_GRID, showline=True, linecolor=COLOR_GRID, title="円"),
        hovermode="x unified",
    )
    st.plotly_chart(price_fig, width="stretch")

    # --- RSIチャート(別軸として分離。株価チャートとは軸を共有しない) ---
    rsi_fig = go.Figure()
    rsi_fig.add_hrect(y0=RSI_OVERBOUGHT, y1=100, fillcolor=COLOR_CRITICAL, opacity=0.08, line_width=0)
    rsi_fig.add_hrect(y0=0, y1=RSI_OVERSOLD, fillcolor=COLOR_GOOD, opacity=0.08, line_width=0)
    rsi_fig.add_hline(y=RSI_OVERBOUGHT, line_dash="dash", line_color=COLOR_MUTED, line_width=1)
    rsi_fig.add_hline(y=RSI_OVERSOLD, line_dash="dash", line_color=COLOR_MUTED, line_width=1)
    rsi_fig.add_trace(go.Scatter(
        x=df.index, y=df["RSI"], name="RSI(14日)",
        line=dict(color=COLOR_CLOSE, width=2),
    ))
    rsi_fig.update_layout(
        title="RSI(14日)",
        height=260,
        margin=dict(l=40, r=20, t=50, b=30),
        showlegend=False,
        plot_bgcolor="#fcfcfb",
        paper_bgcolor="#fcfcfb",
        xaxis=dict(gridcolor=COLOR_GRID, showline=True, linecolor=COLOR_GRID),
        yaxis=dict(gridcolor=COLOR_GRID, showline=True, linecolor=COLOR_GRID, range=[0, 100]),
        hovermode="x unified",
    )
    st.plotly_chart(rsi_fig, width="stretch")

st.divider()
st.caption(
    "本アプリは個人利用の試作品です。株価データは無料APIから取得しているため、"
    "実際の取引時刻の値と多少のズレやタイムラグが生じる場合があります。"
    "重要な投資判断の際は、証券会社の公式アプリ・サイト等で最新情報をご確認ください。"
)
